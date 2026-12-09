"""Report metadata and measured A/V offset for a recorded project test signal."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess

from av_offset import measure
from media_files import probe, sample_bars


def report_command(argv, profiles, rates, command="report-sync"):
    parser = argparse.ArgumentParser(prog=f"testcard.py {command}", description=__doc__)
    parser.add_argument("profile", choices=profiles, help="Expected source profile")
    parser.add_argument("file", type=Path)
    parser.add_argument("--fps", choices=rates, default="25", help="Expected rate (default: 25)")
    args = parser.parse_args(argv)
    path = args.file.resolve()
    checks = []
    provenance = {"analyzer": command, "analyzer_version": "1.1.0"}
    evidence = {}

    def record(name, measured, expected, tolerance, passed):
        checks.append(dict(name=name, measured=measured, expected=expected,
                           tolerance=tolerance, result="PASS" if passed else "FAIL"))

    try:
        version = subprocess.check_output(["ffmpeg", "-version"], text=True)
        provenance["ffmpeg"] = version.splitlines()[0]
        streams = probe(path, "-show_streams")["streams"]
        video = next((s for s in streams if s["codec_type"] == "video"), {})
        audio = next((s for s in streams if s["codec_type"] == "audio"), {})
        provenance["video_stream_index"] = video.get("index")
        provenance["audio_stream_index"] = audio.get("index")
        raster = [1920, 1080] if args.profile == "fhd" else [3840, 2160]
        color = ["bt2020", "arib-std-b67", "bt2020nc"] if args.profile == "uhd-hlg" else ["bt709"] * 3
        for name, measured, expected in (
                ("raster", [video.get("width"), video.get("height")], raster),
                ("sample_aspect_ratio", video.get("sample_aspect_ratio"), "1:1"),
                ("display_aspect_ratio", video.get("display_aspect_ratio"), "16:9"),
                ("field_order", video.get("field_order"), "progressive"),
                ("color_range", video.get("color_range"), "tv"),
                ("color_primaries_transfer_matrix", [video.get(k) for k in
                 ("color_primaries", "color_transfer", "color_space")], color),
                ("audio_sample_rate_hz", audio.get("sample_rate"), "48000"),
                ("audio_channels", audio.get("channels"), 2)):
            record(name, measured, expected, "exact", measured == expected)
        if args.profile == "uhd-hlg":
            fmt = video.get("pix_fmt")
            depth_ok = fmt in ("yuv420p10le", "yuv422p10le", "yuv444p10le")
            record("decoded_pixel_format", fmt, ["yuv420p10le", "yuv422p10le", "yuv444p10le"],
                   "one of", depth_ok)
        rate = video.get("r_frame_rate")
        try:
            rate_ok = abs(Fraction(rate or "0") - Fraction(rates[args.fps])) <= Fraction(1,100)
        except (ValueError, ZeroDivisionError):
            rate_ok = False
        record("nominal_frame_rate_fps", rate, rates[args.fps], 0.01, rate_ok)
        if command == "report-bars":
            if not video:
                raise ValueError("No video stream for bar measurements.")
            width, height = video["width"], video["height"]
            evidence.update(frame_index=0, sample_row=2*(height//8), code_bits=10, sample_columns=[])
            evidence["bar_reference"] = ("ITU-R BT.2111-3 HLG narrow, 75%" if args.profile == "uhd-hlg"
                                         else "FFmpeg smptehdbars 8-bit x4, not native RP 219 10-bit")
            names = ("white", "yellow", "cyan", "green", "magenta", "red", "blue")
            for name, (x, values, reference) in zip(names, sample_bars(path, width, height, args.profile == "uhd-hlg")):
                evidence["sample_columns"].append(x)
                for component, actual, target in zip(("Y", "Cb", "Cr"), values, reference):
                    record(f"{name}_{component}", actual, target, 4, abs(actual-target) <= 4)
        else:
            offset, _ = measure(path, streams, evidence)
            evidence["median_offset_ms"] = offset * 1000
            worst = evidence["worst_signed_offset_ms"]
            record("audio_minus_video_ms", worst, 0, 0, worst == 0)
        result = "PASS" if all(c["result"] == "PASS" for c in checks) else "FAIL"
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        checks.append(dict(name="analysis", result="ERROR", detail=str(error)))
        result = "ERROR"
    print(json.dumps(dict(profile=args.profile, source=args.file.name, checks=checks,
                          result=result, provenance=provenance, evidence=evidence), indent=2))
    return {"PASS": 0, "FAIL": 1, "ERROR": 2}[result]
