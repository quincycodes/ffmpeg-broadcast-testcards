"""Write broadcast test files and verify their decoded signal."""
import argparse
import array
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def write_file(graph, rate, hdr, work, output, duration):
    rate = Fraction(rate)
    frames = max(1, round(duration * rate))
    seconds = float(frames / rate)
    primaries, transfer, matrix = (("bt2020", "arib-std-b67", "bt2020nc") if hdr
                                    else ("bt709", "bt709", "bt709"))
    if output.suffix.lower() == ".mov":
        codec = ["-c:v", "prores_ks", "-profile:v", "2", "-movflags", "+write_colr"]
    else:
        codec = ["-c:v", "libx264", "-g", "1", "-preset", "fast", "-crf", "10",
                 "-x264-params", f"colorprim={primaries}:transfer={transfer}:colormatrix={matrix}"]
    with tempfile.TemporaryDirectory(dir=output.parent) as stage:
        partial = Path(stage) / output.name
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", graph,
                        "-map", "0:v:0", "-map", "0:a:0", "-t", f"{seconds:.9f}",
                        *codec, "-threads:v", "4", "-pix_fmt", "yuv422p10le",
                        "-color_range", "tv", "-color_primaries", primaries, "-color_trc", transfer,
                        "-colorspace", matrix, "-c:a", "pcm_s24le", str(partial)], cwd=work, check=True)
        # Linking the completed file is atomic and never replaces an existing destination.
        os.link(partial, output)
    print(f"Exported {output} ({frames} frames at {rate} fps).")


def probe(path, *options):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", *options, "-of", "json", str(path)]))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sample_bars(path, width, height, hdr):
    """Sample the first frame in the 10-bit code domain used by the file checks."""
    strip = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
        "-map", "0:v:0", "-an", "-vf", f"crop=iw:2:0:{height//4}",
        "-frames:v", "1", "-pix_fmt", "yuv422p10le", "-f", "rawvideo", "pipe:1"])
    require(len(strip) == 8 * width, "Incomplete decoded bar strip.")
    words = array.array("H", strip)
    if sys.byteorder != "little":
        words.byteswap()
    expected = ([(721,512,512),(682,176,539),(548,606,176),(509,270,203),
                 (276,754,821),(237,418,848),(103,848,485)] if hdr else
                [tuple(v*4 for v in bar) for bar in [(180,128,128),(168,44,136),(145,147,44),
                 (133,63,52),(63,193,204),(51,109,212),(28,212,120)]])
    for i, bar in enumerate(expected):
        x = width//8 + (2*i+1)*(3*width//4)//14
        yield x, (words[x], words[2*width+x//2], words[3*width+x//2]), bar


def verify_file(path, mode, level, rates):
    streams = probe(path, "-show_streams")["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    audios = [s for s in streams if s["codec_type"] == "audio"]
    require(len(videos) == len(audios) == 1, "Expected one video and one stereo audio stream.")
    video, audio = videos[0], audios[0]
    width, height = video["width"], video["height"]
    rate = Fraction(video["avg_frame_rate"])
    require((width, height) in ((1920,1080),(3840,2160)) and rate in map(Fraction,rates.values()),
            "Unexpected raster or frame rate.")
    require(video.get("sample_aspect_ratio") == "1:1" and video.get("display_aspect_ratio") == "16:9"
            and video.get("field_order") == "progressive", "Expected square-pixel, progressive 16:9 video.")
    color = tuple(video.get(k) for k in ("color_primaries", "color_transfer", "color_space"))
    hdr = color == ("bt2020", "arib-std-b67", "bt2020nc")
    require((color == ("bt709",)*3 or (hdr and width == 3840)) and (video.get("color_range") == "tv" or (video["codec_name"] == "prores" and video.get("color_range") is None)),
            f"Unexpected color metadata: {color}, range={video.get('color_range')}.")
    require(video["pix_fmt"] == "yuv422p10le" and audio["codec_name"] == "pcm_s24le"
            and audio["channels"] == 2 and audio["sample_rate"] == "48000", "Unexpected pixel or PCM format.")
    def decode(options):
        return subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(path), *options,"pipe:1"])

    nominal = round(rate)
    limit = 3 * nominal
    # Inspect presentation timestamps as well as payloads so shifted tracks fail.
    timing = probe(path, "-select_streams", "v:0", "-read_intervals", "%+3.1",
                   "-show_frames", "-show_entries", "frame=best_effort_timestamp")["frames"][:limit]
    count = len(timing)
    require(count > 0, "Empty video stream.")
    vt = Fraction(video["time_base"])
    for n, frame in enumerate(timing):
        require(abs(int(frame["best_effort_timestamp"])*vt - Fraction(n,rate)) <= vt/2,
                f"Unexpected presentation timestamp at frame {n}.")
    require(abs(Fraction(audio["start_time"])) <= Fraction(1,48000), "Audio starts away from frame zero.")
    print(f"PASS format and timestamps: {width}x{height}, {rate} fps, {color}, stereo PCM.")

    if mode == "sync":
        raw = decode(["-map","0:v","-an","-vf","crop=2:2:0:0,extractplanes=y","-frames:v",str(count),
                      "-pix_fmt","gray10le","-f","rawvideo"])
        pixels = array.array("H",raw)
        if sys.byteorder != "little":
            pixels.byteswap()
        require(len(pixels) == count*4, "Incomplete flash samples.")
        for n in range(count):
            expected = 940 if n % nominal == 0 else 64
            require(all(abs(v-expected)<=4 for v in pixels[4*n:4*n+4]), f"Flash mismatch at frame {n}.")
    else:
        for i, (_, measured, bar) in enumerate(sample_bars(path, width, height, hdr)):
            require(all(abs(a-b)<=4 for a,b in zip(measured,bar)), f"Bar {i+1}: {measured}, expected {bar}.")
    total = round(Fraction(count*48000,rate))
    samples = array.array("f",decode(["-map","0:a","-vn","-af",f"atrim=end_sample={total}",
                                      "-c:a","pcm_f32le","-f","f32le"]))
    if sys.byteorder != "little":
        samples.byteswap()
    require(abs(len(samples)//2-total)<=1, "Incomplete PCM interval.")
    period = round(48000 * nominal / rate)
    pulse = round(48000/rate)
    amplitude = 10**(-level/20)
    if level == 18:
        # Older project exports used nominal -18.00 dBFS. Validate one waveform
        # throughout; do not silently treat a legacy file as exact R 068 PCM.
        if samples and max(map(abs, samples)) <= 0.125001:
            amplitude = 1/8
            require(min(samples) == -1048576 / 8388608 and max(samples) == 1048575 / 8388608,
                    "Unexpected EBU R 068 24-bit PCM peak codes.")
        else:
            print("Checking legacy nominal -18.00 dBFS waveform (not exact R 068 codes).")
    for i in range(len(samples)//2):
        tone = amplitude*math.sin(2*math.pi*1000*i/48000)
        phase = i % period
        for channel in (0,1):
            active = (mode == "bars" or (mode == "sync" and phase < pulse) or
                      (mode == "live" and phase < 5760 and channel == 1-(i//period)%2))
            require(abs(samples[2*i+channel]-(tone if active else 0))<1e-6,
                    f"PCM mismatch at sample {i}, channel {channel+1}.")
    print(f"PASS {mode}: picture levels and stereo waveform across {count} frames at -{level} dBFS.")


def file_command(argv, profiles, rates, run_rate):
    exporting = argv[0] == "export"
    parser = argparse.ArgumentParser(prog=f"testcard.py {argv[0]}")
    if exporting:
        parser.add_argument("profile", choices=profiles)
    parser.add_argument("mode", choices=("live","sync","bars"))
    parser.add_argument("file", type=Path)
    if exporting:
        parser.add_argument("--fps", choices=rates, default="25")
        parser.add_argument("--duration", type=Fraction, default=Fraction(10), help="Duration in seconds")
    parser.add_argument("--level", choices=("ebu","20"), default="ebu")
    args = parser.parse_args(argv[1:])
    level = 18 if args.level == "ebu" else 20
    try:
        if exporting:
            output = args.file.resolve()
            require(output.suffix.lower() in (".mov",".mxf"), "Choose a .mov or .mxf file.")
            require(args.duration > 0 and not output.exists(), "Use a positive duration and a new filename.")
            with tempfile.TemporaryDirectory() as work:
                run_rate(args.profile,args.mode,args.fps,level,False,Path(work),(output,args.duration))
        else:
            verify_file(args.file,args.mode,level,rates)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print(f"FAIL: {error}",file=sys.stderr)
        return 1
    return 0
