"""Measure relative presentation timing of the project's repeating sync flash and tone."""
import argparse
import array
from fractions import Fraction
import math
from pathlib import Path
from statistics import median
import subprocess
import sys

from media_files import probe


def frames(path, stream):
    return probe(path, "-select_streams", stream, "-read_intervals", "%+5", "-show_frames",
                 "-show_entries", "frame=best_effort_timestamp_time,nb_samples").get("frames", [])


def decode(path, stream, count, options):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                                    "-map", f"0:{stream}:0", f"-frames:{stream}", str(count),
                                    *options, "pipe:1"])


def flash_times(path):
    info = frames(path, "v:0")
    pixels = decode(path, "v", len(info), ["-vf", "scale=8:8:flags=area,format=gray",
                    "-fps_mode", "passthrough", "-f", "rawvideo"])
    if len(pixels) != 64 * len(info):
        raise ValueError("Incomplete decoded video.")
    flashes = []
    previous_white = False
    for i, frame in enumerate(info):
        tile = pixels[i*64:(i+1)*64]
        white = min(tile) >= 210
        if (not white and max(tile) > 35) or (white and previous_white):
            raise ValueError("Expected one-frame full-field flashes on black.")
        if white:
            flashes.append(float(frame["best_effort_timestamp_time"]))
        previous_white = white
    return flashes


def tone_times(samples, start, rate):
    # A 48-sample block spans one full 1 kHz cycle. Its quadrature amplitude
    # is independent of phase, including when a capture starts mid-cycle.
    sine = [math.sin(i*math.tau/48) for i in range(48)]
    cosine = [math.cos(i*math.tau/48) for i in range(48)]
    events = []
    onset = None
    for pos in range(0, len(samples)-47, 48):
        block = samples[pos:pos+48]
        active = False
        if max(map(abs, block)) >= 0.035:
            power = sum(x*x for x in block)
            fundamental = (sum(x*y for x,y in zip(block,sine))**2 +
                           sum(x*y for x,y in zip(block,cosine))**2) / 24
            active = fundamental >= 0.7 * power
        if active and onset is None:
            onset = pos
        elif not active and onset is not None:
            if abs((pos-onset)/48000 - 1/rate) <= 0.003:
                events.append(start + onset/48000)
            onset = None
    return events


def measure(path):
    streams = probe(path, "-show_streams")["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), {})
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    if not video or audio.get("sample_rate") != "48000" or audio.get("channels") != 2:
        raise ValueError("Expected video and 48 kHz stereo audio.")
    rate = float(Fraction(video["r_frame_rate"]))
    if rate <= 0:
        raise ValueError("Unknown frame rate.")
    period = round(rate)/rate
    flashes = flash_times(path)
    if len(flashes) < 2 or any(abs(b-a-period) > 0.003 for a,b in zip(flashes,flashes[1:])):
        raise ValueError("Too few regularly spaced sync flashes.")
    info = frames(path, "a:0")
    if not info:
        raise ValueError("No audio frames.")
    start = float(info[0]["best_effort_timestamp_time"])
    count = 0
    for frame in info:
        if abs(float(frame["best_effort_timestamp_time"]) - start - count/48000) > 0.002:
            raise ValueError("Discontinuous audio timestamps.")
        count += frame["nb_samples"]
    pcm = array.array("f", decode(path, "a", len(info), ["-c:a", "pcm_f32le", "-f", "f32le"]))
    if sys.byteorder != "little":
        pcm.byteswap()
    if len(pcm) != 2*count:
        raise ValueError("Incomplete decoded audio.")
    offsets = []
    for channel in (0,1):
        tones = tone_times(pcm[channel::2], start, rate)
        if any(abs(b-a-period) > 0.003 for a,b in zip(tones,tones[1:])):
            raise ValueError("Irregular tone cadence.")
        matches = []
        for tone in tones:
            delta = tone - min(flashes, key=lambda t: abs(t-tone))
            if abs(delta) < period/2 - 0.003:
                matches.append(delta)
        if len(matches) < 2:
            raise ValueError("Not enough unambiguous flash/tone pairs on both channels.")
        offsets.extend(matches)
    if max(offsets)-min(offsets) > 0.004:
        raise ValueError("Offset is inconsistent across events or stereo channels.")
    return median(offsets), rate


def offset_command(argv):
    parser = argparse.ArgumentParser(prog="testcard.py av-offset", description=__doc__)
    parser.add_argument("file", type=Path)
    try:
        delta, rate = measure(parser.parse_args(argv).file.resolve())
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        print(f"FAIL av-offset: {error}", file=sys.stderr)
        return 1
    ms = round(delta*1000)
    if abs(delta) <= 0.002:
        print(f"Audio and video aligned within 2 ms (measured {ms:+d} ms).")
    else:
        direction = "lags" if delta > 0 else "leads"
        print(f"Audio {direction} video by {abs(ms)} ms ({abs(delta)*rate:.2f} frames at {rate:g} fps).")
    return 0
