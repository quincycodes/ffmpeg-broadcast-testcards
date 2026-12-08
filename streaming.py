"""Network output and local end-to-end flash/tone checks."""
import argparse
import array
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

PROTOCOLS = ("srt", "udp", "rtmp")


def encoder_command(graph, rate, hdr, url, duration, youtube=False):
    protocol = urlsplit(url).scheme
    primaries, transfer, matrix = (("bt2020", "arib-std-b67", "bt2020nc") if hdr else
                                    ("bt709", "bt709", "bt709"))
    if youtube:
        video = ["-preset", "veryfast", "-profile:v", "high", "-b:v", "6800k",
                 "-minrate", "6800k", "-maxrate", "6800k", "-bufsize", "6800k",
                 "-x264-params", "nal-hrd=cbr", "-g", "60", "-bf", "2", "-refs", "1"]
    else:
        video = ["-preset", "ultrafast", "-tune", "zerolatency", "-crf", "18",
                 "-g", str(round(Fraction(rate))), "-bf", "0"]
    options = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-re",
               "-f", "lavfi", "-i", graph, "-map", "0:v", "-map", "0:a",
               "-c:v", "libx264", "-threads:v", "4", *video,
               "-pix_fmt", "yuv420p10le" if hdr else "yuv420p", "-sc_threshold", "0",
               "-color_range", "tv", "-color_primaries", primaries, "-color_trc", transfer,
               "-colorspace", matrix, "-c:a", "aac", "-b:a", "128k" if youtube else "192k", "-ar", "48000"]
    if duration is not None:
        options += ["-t", str(duration)]
    if protocol == "rtmps":
        options += ["-tls_verify", "1"]
    if protocol in ("rtmp", "rtmps"):
        options += ["-f", "flv", "-flvflags", "no_duration_filesize"]
    else:
        options += ["-f", "mpegts", "-muxdelay", "0"]
    return options + [url]


def transmit(graph, rate, hdr, work, url, duration, youtube=False):
    protocol = urlsplit(url).scheme
    result = subprocess.run(encoder_command(graph, rate, hdr, url, duration, youtube), cwd=work)
    if result.returncode:
        raise RuntimeError(f"FFmpeg {protocol.upper()} transmitter exited with status {result.returncode}.")


def inspect_capture(path, profile, rate):
    def probe(*options):
        return json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", *options, "-of", "json", str(path)]))

    def decode(*options):
        return subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                                       *options, "pipe:1"])

    streams = probe("-show_streams")["streams"]
    video, audio = (next(s for s in streams if s["codec_type"] == kind) for kind in ("video", "audio"))
    raster = (1920, 1080) if profile == "fhd" else (3840, 2160)
    hdr = profile == "uhd-hlg"
    expected_color = ("bt2020", "arib-std-b67", "bt2020nc") if hdr else ("bt709",)*3
    if ((video["width"], video["height"]) != raster or abs(Fraction(video["r_frame_rate"])-rate) > Fraction(1,100)
            or video["codec_name"] != "h264" or video["pix_fmt"] != ("yuv420p10le" if hdr else "yuv420p")
            or tuple(video.get(k) for k in ("color_primaries","color_transfer","color_space")) != expected_color
            or (audio["codec_name"], audio["channels"], audio["sample_rate"]) != ("aac", 2, "48000")):
        raise ValueError(f"Unexpected format: {video.get('r_frame_rate')} fps, {video.get('pix_fmt')}, {audio.get('codec_name')}.")
    times = [float(f["best_effort_timestamp_time"]) for f in probe("-select_streams", "v:0",
             "-show_frames", "-show_entries", "frame=best_effort_timestamp_time")["frames"]]
    pixels = decode("-map", "0:v:0", "-vf", "crop=2:2:0:0,extractplanes=y,format=gray",
                    "-fps_mode", "passthrough", "-f", "rawvideo")[::4]
    if len(pixels) != len(times) or any(min(abs(y-16),abs(y-235)) > 5 for y in pixels):
        raise ValueError("Received frame count or black/white levels are incorrect.")
    # Matroska stores millisecond timestamps and may approximate the nominal rate.
    if any(abs(t-times[0]-i/float(rate)) > 0.002 for i,t in enumerate(times)):
        raise ValueError("Received frame cadence differs from the requested rate.")
    if any(abs(b-a-1/float(rate)) > 0.002 for a,b in zip(times,times[1:])):
        raise ValueError("Received video timestamps are discontinuous.")
    flashes = [i for i,y in enumerate(pixels) if y > 200]
    if len(flashes) < 3 or any(b-a != round(rate) for a,b in zip(flashes,flashes[1:])):
        raise ValueError("Expected at least three single-frame flashes at the selected cadence.")
    pcm = array.array("f", decode("-map","0:a:0","-c:a","pcm_f32le","-f","f32le"))
    if sys.byteorder != "little":
        pcm.byteswap()
    start = float(audio["start_time"])
    length = round(48000/rate)
    tested = 0
    for frame in flashes:
        onset = round((times[frame]-start)*48000)
        if onset < 4800 or onset + length + 4800 >= len(pcm)//2:
            continue
        for channel in (0,1):
            # Analyze the center of the burst and quiet windows on either side.
            first = onset + length//4
            count = max(48, (length//2)//48*48)
            block = pcm[2*first+channel:2*(first+count)+channel:2]
            sine = sum(x*math.sin(2*math.pi*i/48) for i,x in enumerate(block))
            cosine = sum(x*math.cos(2*math.pi*i/48) for i,x in enumerate(block))
            peak = 2*math.hypot(sine,cosine)/count
            if not 10**(-20/20) <= peak <= 10**(-16/20):
                raise ValueError(f"Missing or misaligned -18 dBFS 1 kHz tone at frame {frame}, channel {channel+1}.")
            for offset in (-3600, length+2400):
                i = onset+offset
                if max(map(abs, pcm[2*i+channel:2*(i+480)+channel:2])) > 0.003:
                    raise ValueError("Unexpected audio between pulses.")
        tested += 1
    if tested < 2:
        raise ValueError("Too few complete flash/tone events in the received recording.")
    print(f"PASS: {raster[0]}x{raster[1]} at {rate} fps, {len(flashes)} flashes; "
          f"{tested} aligned stereo 1 kHz pulses with quiet intervals.")


def finish(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def local_test(protocol, profile, fps, rate, work, output, run_rate):
    kind = socket.SOCK_STREAM if protocol == "rtmp" else socket.SOCK_DGRAM
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"{protocol}://127.0.0.1:{port}"
    listen, send = {
        "srt": (base+"?mode=listener",base+"?mode=caller&pkt_size=1316"),
        "udp": (base,base+"?pkt_size=1316"),
        "rtmp": (base+"/live/test",base+"/live/test"),
    }[protocol]
    capture = work/"received.mkv"
    rx = ["ffmpeg","-nostdin","-v","error","-analyzeduration","500000","-probesize","1000000"]
    if protocol == "rtmp":
        rx += ["-listen","1"]
    rx += ["-i",listen,"-map","0:v:0","-map","0:a:0","-t","3.6","-c","copy",str(capture)]
    with (work/"receiver.log").open("w+") as rxlog, (work/"sender.log").open("w+") as txlog:
        receiver = subprocess.Popen(rx,stderr=rxlog)
        sender = None
        try:
            time.sleep(0.7)
            def start_sender(graph, source_rate, hdr, directory):
                nonlocal sender
                sender = subprocess.Popen(encoder_command(graph, source_rate, hdr, send, 8),
                                          cwd=directory, stderr=txlog)
            run_rate(profile, "sync", fps, 18, False, work, stream=start_sender)
            deadline = time.monotonic()+60
            while receiver.poll() is None and time.monotonic()<deadline:
                if sender.poll() not in (0,None):
                    # Closing a completed receiver can raise EPIPE in the transmitter
                    # while the receiver is still finalizing the Matroska trailer.
                    try:
                        receiver.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        pass
                    break
                time.sleep(0.1)
            if receiver.poll() != 0:
                rxlog.seek(0)
                txlog.seek(0)
                raise RuntimeError(f"{protocol.upper()} loopback failed: {rxlog.read()} {txlog.read()}")
        finally:
            finish(receiver)
            if sender is not None:
                # Windows package managers may launch FFmpeg through a shim.
                # Let the bounded sender finish so its child closes the log too.
                try:
                    sender.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(sender.pid), "/T", "/F"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    finish(sender)
    inspect_capture(capture, profile, rate)
    if output:
        os.link(capture, output)
        print(f"Received recording: {output}")


def stream_command(argv, profiles, rates, run_rate):
    local = argv[0] == "loopback"
    parser = argparse.ArgumentParser(prog=f"testcard.py {argv[0]}")
    if local:
        parser.add_argument("protocol", choices=(*PROTOCOLS,"all"))
        parser.add_argument("--profile",choices=profiles,default="fhd")
        parser.add_argument("--save",type=Path,help="New directory for received MKV recordings")
    else:
        parser.add_argument("profile",choices=profiles)
        parser.add_argument("mode",choices=("sync","live","bars"))
        parser.add_argument("url")
        parser.add_argument("--youtube", action="store_true",
                            help="1080p30 SDR RTMP(S): 6800 kb/s CBR and two-second GOP")
        parser.add_argument("--level",choices=("ebu","20"),default="ebu")
        parser.add_argument("--duration",type=float,help="Seconds; omit to stream until interrupted")
    parser.add_argument("--fps",choices=rates,default="25")
    args = parser.parse_args(argv[1:])
    try:
        protocols = PROTOCOLS if local and args.protocol=="all" else (
            (args.protocol,) if local else (urlsplit(args.url).scheme,))
        if any(p not in (*PROTOCOLS, "rtmps") for p in protocols) or (not local and not urlsplit(args.url).hostname):
            parser.error("Use an srt://, udp://, rtmp:// or rtmps:// destination with a hostname.")
        if not local and args.youtube and (args.profile != "fhd" or args.fps != "30"
                                          or protocols[0] not in ("rtmp", "rtmps")):
            parser.error("--youtube requires fhd, --fps 30 and an RTMP or RTMPS destination.")
        if args.profile == "uhd-hlg" and any(p in ("rtmp", "rtmps") for p in protocols):
            parser.error("The RTMP profile supports SDR. Use SRT or UDP for HLG.")
        if not local and args.duration is not None and not (math.isfinite(args.duration) and args.duration>0):
            parser.error("Duration must be a positive finite number.")
        directory = args.save.resolve() if local and args.save else None
        if directory:
            directory.mkdir()
        failures = 0
        for protocol in protocols:
            print(f"{protocol.upper()} {args.profile} {args.fps} fps",flush=True)
            with tempfile.TemporaryDirectory(dir=directory) as tmp:
                work = Path(tmp)
                if local:
                    try:
                        local_test(protocol,args.profile,args.fps,Fraction(rates[args.fps]),work,
                                   directory/f"{protocol}.mkv" if directory else None, run_rate)
                    except (ValueError,RuntimeError,subprocess.CalledProcessError) as error:
                        print(f"FAIL: {error}",file=sys.stderr)
                        failures += 1
                else:
                    run_rate(args.profile,args.mode,args.fps,18 if args.level=="ebu" else 20,
                             False,work,stream=lambda g,r,h,w: transmit(g,r,h,w,args.url,args.duration,args.youtube))
        return int(bool(failures))
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}",file=sys.stderr)
        return 1
