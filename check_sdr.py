import array
import math
import subprocess
import sys

video, audio, amplitude = sys.argv[1:4]
nominal, period = map(int, sys.argv[4:6])
pulse = (period + nominal // 2) // nominal
def render(source, options):
    return subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", source] + options
    )

# Reference: FFmpeg libavfilter/vsrc_testsrc.c, rainbowhd and gray40.
# Sample a two-line strip halfway down the main bar band, before display scaling.
width = int(sys.argv[7])
strip = render(sys.argv[6], ["-vf", f"crop=iw:2:0:{width * 3 // 16}", "-frames:v", "1",
                             "-pix_fmt", "yuv420p", "-f", "rawvideo", "pipe:1"])
if len(strip) != 3 * width:
    raise SystemExit("FAIL bars: unexpected SDR strip size.")
main_bars = [
    ("White", (180, 128, 128)), ("Yellow", (168, 44, 136)),
    ("Cyan", (145, 147, 44)), ("Green", (133, 63, 52)),
    ("Magenta", (63, 193, 204)), ("Red", (51, 109, 212)),
    ("Blue", (28, 212, 120)),
]
regions = [("Left gray", width // 16, (104, 128, 128))]
for i, (name, expected) in enumerate(main_bars):
    x = width // 8 + (2*i + 1) * (3*width//4) // 14
    regions.append((name, x, expected))
regions.append(("Right gray", 15*width//16, (104, 128, 128)))
errors = 0
print("Bar           Y   Cb   Cr")
for name, x, expected in regions:
    actual = (strip[x], strip[2*width + x//2], strip[2*width + width//2 + x//2])
    print(f"{name:<12} {actual[0]:3}  {actual[1]:3}  {actual[2]:3}")
    if actual != expected:
        errors += 1
        print(f"  FAIL {name}: expected Y/Cb/Cr {expected}, measured {actual}.")
if errors:
    raise SystemExit(f"FAIL bars: {errors} regions differ from reference.")
print("PASS bars: all nine Y/Cb/Cr triplets match exactly.")

# Each frame is uniform. Sample the top-left four luma values.
frames = render(video, ["-vf", "crop=2:2:0:0,extractplanes=y", "-frames:v", str(3 * nominal),
                        "-pix_fmt", "gray", "-f", "rawvideo", "pipe:1"])
expected_frames = b"".join(bytes([235 if n % nominal == 0 else 16]) * 4 for n in range(3 * nominal))
if frames != expected_frames:
    raise SystemExit("FAIL video: unexpected flash sequence or luma levels.")

samples = array.array("f")
samples.frombytes(render(audio, ["-t", "3", "-c:a", "pcm_f32le", "-f", "f32le", "pipe:1"]))
if sys.byteorder != "little":
    samples.byteswap()
if len(samples) != 2 * 144000:
    raise SystemExit("FAIL audio: unexpected sample count.")
for index in range(144000):
    phase = index % period
    expected = float(amplitude) * math.sin(2 * math.pi * 1000 * index / 48000) if phase < pulse else 0
    for channel, name in enumerate(("L", "R")):
        if not math.isclose(samples[2*index+channel], expected, rel_tol=0, abs_tol=1e-6):
            raise SystemExit(f"FAIL audio: channel {name}, sample {index}.")
peak = 20 * math.log10(max(abs(x) for x in samples))
print(f"PASS video: white at frames 0, {nominal} and {2*nominal}. Luma: white 235, black 16.")
print(f"PASS audio: 1 kHz on both channels, peak {peak:.2f} dBFS.")
print(f"PASS timing: one frame and {pulse} samples per channel per pulse.")
print("PASS silence: both channels are silent between pulses.")
