"""Generate and measure progressive stereo broadcast test cards with FFmpeg."""
import argparse
from datetime import datetime
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Event, Thread
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
RATES = {"24": "24", "25": "25", "29.97": "30000/1001", "30": "30",
         "50": "50", "59.94": "60000/1001", "60": "60"}
PROFILES = ("fhd", "uhd", "uhd-hlg")


def live_graph(profile, values, retina):
    def template(name):
        source = (ROOT / "graphs" / f"{profile}-{name}.txt").read_text().strip()
        return re.sub(r"\$\{(\w+)\}", lambda m: str(values[m[1]]), source)

    rate = values["rate"]
    repeat = f"loop=loop=-1:size=1:start=0,settb=expr=1/({rate}),setpts=N"
    ring = (f"movie=ring.pgm:format_opts=framerate={rate},format=yuv420p,{repeat},"
            "rotate=angle='PI*t/2':fillcolor=0x101010")
    if profile == "fhd":
        ring += ",scale=154:154:flags=lanczos"
    values.update(ring=ring, repeat_frame=repeat)
    for name in ("video", "meter", "panel"):
        values[name] = template(name)
    start, width = (600, 900) if profile == "fhd" else (1200, 1800)
    for db in (-20, -12, -6, -3, 0):
        values.update(db=db, tick=start + int(width * 10 ** (db / 20) + 0.5))
        values["panel"] += template("ticks")
    if profile == "uhd-hlg":
        for name in ("graphics", "lamp_tile"):
            values[name] = template(name)
        for size in (1200,124,1328,1672,1766,1800,1904,208,2160,2400,260,308,
                     32,3840,608,640,66,720,762,904,920,922):
            values[f"px_{size}"] = 2 * ((2 * size + 3) // 6) if retina else size
    return template("mix")


def update_clock(work, zone):
    now = datetime.now(zone)
    for name, value in (("clock", now.strftime("%H:%M:%S")),
                        ("zone", "LOCAL TIME  /  " + now.tzname())):
        staging = work / (name + ".tmp")
        staging.write_text(value, encoding="ascii")
        try:
            staging.replace(work / (name + ".txt"))
        except PermissionError:
            # Windows may briefly lock a file while drawtext reads it.
            if not (work / (name + ".txt")).exists():
                raise


def clock_loop(work, zone, stop):
    while not stop.wait(0.25):
        update_clock(work, zone)


def run_rate(profile, mode, fps, level, retina, work, export=None, stream=None):
    rate = RATES[fps]
    nominal = round(float(fps))
    period = 48048 if "/" in rate else 48000
    pulse = (period + nominal // 2) // nominal
    amplitude = 1/8 if level == 18 else 10 ** (-level / 20)
    tone = f"{amplitude}*sin(2*PI*1000*t)"
    if level == 18:
        # R 068 Table 1: the positive 24-bit peak is one code below +1/8.
        tone = f"min({tone},1048575/8388608)"
    hdr = profile == "uhd-hlg"
    width, height = (1920, 1080) if profile == "fhd" else (3840, 2160)
    raster = f"{width}x{height}"
    tags = "setparams=field_mode=prog:range=limited:" + (
        "color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc" if hdr else
        "color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    bars = f"smptehdbars=s={raster}:r={rate},setsar=1"
    if hdr and mode != "sync":
        subprocess.run([sys.executable, ROOT / "hlg_pattern.py", "pattern.y4m", rate, mode],
                       cwd=work, check=True)
        bars = ("movie=pattern.y4m,format=yuv420p10le,loop=loop=-1:size=1:start=0,"
                f"settb=expr=1/({rate}),setpts=N,setsar=1")
    bars_graph = f"{bars},{tags}"
    video = bars_graph
    left = right = tone
    if mode in ("sync", "check"):
        video = (f"color=c=black:s={raster}:r={rate},setsar=1,"
                 f"drawbox=w=iw:h=ih:color=white:t=fill:enable='eq(mod(n,{nominal}),0)'")
        if hdr:
            video += ",format=yuv420p10le,lutyuv=y='if(gt(val,502),940,64)':u=512:v=512"
        video += "," + tags
        left = right = f"{tone}*lt(mod(n,{period}),{pulse})"
    elif mode == "live":
        left = f"{tone}*between(mod(n,2*{period}),{period},{period}+5759)"
        right = f"{tone}*lt(mod(n,2*{period}),5760)"
    audio = f"aevalsrc=exprs='{left}|{right}':s=48000:c=stereo"
    if mode == "check":
        checker = "check_hlg.py" if hdr else "check_sdr.py"
        subprocess.run([sys.executable, ROOT / checker, video, audio, str(amplitude),
                        str(nominal), str(period), bars_graph, rate if hdr else str(width)],
                       cwd=work, check=True)
        return
    graph = f"{video}[out0];{audio}[out1]"
    stop = Event()
    clock = None
    if mode == "live":
        shutil.copyfile(ROOT / "assets/fonts/IBMPlexMono-Regular.ttf", work / "font.ttf")
        shutil.copyfile(ROOT / "assets/ring.pgm", work / "ring.pgm")
        with (ROOT / "assets/Rome.tzif").open("rb") as source:
            zone = ZoneInfo.from_file(source)
        update_clock(work, zone)
        graph = live_graph(profile, dict(rate=rate, fps=fps, level=level, nominal=nominal,
                           live_frames=math.ceil(5760*nominal/period), audio=audio,
                           bars_graph=bars_graph, bars=bars, tags=tags), retina)
        if export:
            start = datetime.now(zone)
            offset = start.hour * 3600 + start.minute * 60 + start.second
            graph = graph.replace("textfile=clock.txt:reload=1",
                                  rf"text='%{{pts\:gmtime\:{offset}\:%T}}'")
        else:
            clock = Thread(target=clock_loop, args=(work, zone, stop), daemon=True)
            clock.start()
    if export:
        from media_files import write_file
        write_file(graph, rate, hdr, work, *export)
        return
    if stream:
        try:
            stream(graph, rate, hdr, work)
        finally:
            stop.set()
            if clock:
                clock.join()
        return
    display = ["-fs"] if retina else ["-x", "960", "-y", "540"]
    if hdr:
        display += ["-vf", "format=yuv420p10le," + tags]
    elif retina:
        display += ["-vf", "scale=2560:1440:flags=lanczos"]
    try:
        subprocess.run(["ffplay", "-hide_banner", "-loglevel", "warning", "-window_title",
                        f"Test card | {profile.upper()} | {mode} | {height}p{fps} | -{level} dBFS",
                        *display, "-volume", "30", "-sync", "audio", "-f", "lavfi", "-i", graph],
                       cwd=work, check=True)
    finally:
        stop.set()
        if clock:
            clock.join()


def main():
    if sys.argv[1:2] in (["report-sync"], ["report-bars"]):
        from signal_report import report_command
        return report_command(sys.argv[2:], PROFILES, RATES, sys.argv[1])
    if sys.argv[1:2] == ["av-offset"]:
        from av_offset import offset_command
        return offset_command(sys.argv[2:])
    if sys.argv[1:2] == ["scopes"]:
        from scopes import scopes_command
        return scopes_command(sys.argv[2:])
    if sys.argv[1:2] in (["stream"], ["loopback"]):
        from streaming import stream_command
        return stream_command(sys.argv[1:], PROFILES, RATES, run_rate)
    if sys.argv[1:2] in (["export"], ["check-file"]):
        from media_files import file_command
        return file_command(sys.argv[1:], PROFILES, RATES, run_rate)
    parser = argparse.ArgumentParser(description=__doc__, epilog="See report-sync, report-bars, av-offset, scopes, export, check-file, stream or loopback --help for additional commands.", usage=
        "%(prog)s {fhd,uhd,uhd-hlg} {live [retina],bars,sync,check} [FPS|all] [ebu|20]")
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("mode", choices=("live", "bars", "sync", "check"))
    parser.add_argument("options", nargs="*")
    args = parser.parse_args()
    options = args.options
    retina = args.mode == "live" and options[:1] == ["retina"]
    if retina:
        options = options[1:]
    fps = options[0] if options else "25"
    level = options[1] if len(options) > 1 else ("20" if args.mode == "live" else "ebu")
    if len(options) > 2 or level not in ("20", "ebu"):
        parser.error("Use an optional frame rate followed by ebu or 20.")
    all_rates = args.mode == "check" and fps == "all"
    if not all_rates and fps not in RATES:
        parser.error("Supported frame rates: " + ", ".join(RATES))
    results = {}
    for rate in RATES if all_rates else [fps]:
        if all_rates:
            print(f"\nChecking {rate} fps", flush=True)
        try:
            with tempfile.TemporaryDirectory(prefix="testcard-") as directory:
                run_rate(args.profile, args.mode, rate, 18 if level == "ebu" else 20,
                         retina, Path(directory))
            results[rate] = True
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"FAIL {rate} fps: {error}", file=sys.stderr)
            results[rate] = False
    if all_rates:
        print("\nFrame rate   Result")
        for rate, passed in results.items():
            print(f"{rate:>5} fps    {'PASS' if passed else 'FAIL'}")
        passed = sum(results.values())
        print(f"Summary: {passed} passed, {len(results)-passed} failed.")
    return int(not all(results.values()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
