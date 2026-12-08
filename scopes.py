"""Display waveform and chroma traces from the decoded video stream."""
import argparse
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

from media_files import probe


def scope_filter(video):
    raster = video.get("width"), video.get("height")
    color = tuple(video.get(k) for k in ("color_space", "color_transfer", "color_primaries"))
    hdr = color == ("bt2020nc", "arib-std-b67", "bt2020")
    limited = video.get("color_range") == "tv" or (
        video.get("codec_name") == "prores" and not video.get("color_range"))
    if not limited or raster not in ((1920, 1080), (3840, 2160)):
        raise ValueError("Expected limited-range FHD or UHD video.")
    if hdr:
        if raster != (3840, 2160) or video.get("pix_fmt") not in (
                "yuv420p10le", "yuv422p10le", "yuv444p10le"):
            raise ValueError("Expected UHD 10-bit HLG video.")
    elif color != ("bt709",) * 3:
        raise ValueError("Expected BT.709 SDR or BT.2020 NCL HLG video.")
    return plot_filter(hdr)


def plot_filter(hdr):
    if hdr:
        fmt, levels = "yuv444p10le", 1024
        # FFmpeg has no BT.2020 target graticule. Plot raw Cb/Cr instead.
        grid = "graticule=none"
    else:
        fmt, levels = "yuv444p", 256
        grid = "graticule=green:colorspace=709"
    return (
        f"format={fmt},split[wy][uv];"
        "[wy]extractplanes=y,waveform=input=all:components=1:mirror=1:intensity=1:graticule=green,"
        f"format={fmt},scale={3*levels}:{levels}:flags=neighbor,setsar=1[w];"
        f"[uv]vectorscope=x=1:y=2:intensity=1:{grid},setsar=1[v];[w][v]hstack"
    )


def scopes_command(argv):
    parser = argparse.ArgumentParser(prog="testcard.py scopes",
                                     description="Display SDR or UHD HLG waveform and vectorscope.")
    parser.add_argument("source", help="Local video file or udp://, srt:// or rtmp:// URL")
    parser.add_argument("--profile", choices=("fhd", "uhd", "uhd-hlg"),
                        help="Expected live source profile; files use their own metadata")
    parser.add_argument("--listen", action="store_true", help="Accept an incoming RTMP publisher")
    args = parser.parse_args(argv)
    source = args.source
    options = []
    try:
        protocol = urlsplit(source).scheme.lower() if "://" in source else ""
        if protocol:
            if protocol not in ("udp", "srt", "rtmp") or not args.profile:
                raise ValueError("Live scopes require UDP, SRT or RTMP and --profile.")
            if args.listen and protocol != "rtmp":
                raise ValueError("--listen is for RTMP; use mode=listener in SRT URLs.")
            if protocol == "rtmp" and args.profile == "uhd-hlg":
                raise ValueError("The project RTMP profile supports SDR only.")
            options = ["-analyzeduration", "500000", "-probesize", "1000000"]
            if args.listen:
                options += ["-listen", "1"]
            filters = plot_filter(args.profile == "uhd-hlg")
        else:
            if args.listen or args.profile:
                raise ValueError("--profile and --listen are only for live inputs.")
            path = Path(source).resolve()
            if not path.is_file():
                raise ValueError(f"File not found: {path}")
            streams = probe(path, "-select_streams", "v:0", "-show_streams")["streams"]
            filters = scope_filter(streams[0] if streams else {})
            source = str(path)
        subprocess.run(["ffplay", "-v", "error", "-autoexit", "-an", "-sn", "-vst", "v:0",
                        "-window_title", "Waveform Y'  |  Vectorscope Cb/Cr", "-vf",
                        filters, "-x", "1024", "-y", "256", *options, "-i", source], check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"FAIL scopes: {error}", file=sys.stderr)
        return 1
    return 0
