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

# Read one generated frame, with its native output pixel format required.
# A prefixed "+" tells FFmpeg to fail if an implicit pixel conversion is needed.
import json
from fractions import Fraction
bars_graph = sys.argv[6]
rate = Fraction(sys.argv[7])
metadata = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-f", "lavfi", "-i", bars_graph,
    "-show_streams", "-of", "json"]))["streams"][0]
if (metadata["width"], metadata["height"], metadata["pix_fmt"],
        Fraction(metadata["r_frame_rate"])) != (3840,2160,"yuv420p10le",rate):
    raise SystemExit("FAIL format: unexpected UHD raster, frame rate or pixel format.")
# Check colorimetry on the actual filter output before the lavfi device boundary.
details = subprocess.run(["ffmpeg","-hide_banner","-loglevel","info","-f","lavfi",
    "-i",bars_graph+",showinfo","-frames:v","1","-f","null","-"],
    capture_output=True, text=True, check=True).stderr
for field in ("color_range:tv","color_space:bt2020nc","color_primaries:bt2020","color_trc:arib-std-b67"):
    if field not in details:
        raise SystemExit("FAIL color metadata: " + field)
print("PASS format: UHD progressive source, 10-bit HLG / BT.2020 NCL, narrow range.")

def words(data):
    result = array.array("H")
    result.frombytes(data)
    if sys.byteorder != "little":
        result.byteswap()
    return result

frame = words(render(bars_graph, ["-frames:v","1","-pix_fmt","+yuv420p10le",
                                  "-f","rawvideo","pipe:1"]))
size = 3840 * 2160
if len(frame) != size * 3 // 2:
    raise SystemExit("FAIL bars: incomplete frame.")
def sample(x,y):
    c = (y//2)*1920 + x//2
    return (frame[y*3840+x], frame[size+c], frame[size+size//4+c])
def verify(x,y,expected):
    actual = sample(x,y)
    if actual != expected:
        raise SystemExit(f"FAIL bars at ({x},{y}): measured {actual}, expected {expected}.")
    return actual
print("Band    Color       Y   Cb   Cr")
for y, label, values in ((90,"100%",[(940,512,512),(888,64,548),(710,637,64),(658,189,100),(346,835,924),(294,387,960),(116,960,476)]),(720,"75%",[(721,512,512),(682,176,539),(548,606,176),(509,270,203),(276,754,821),(237,418,848),(103,848,485)])):
    for x,name,value in zip((240,686,1098,1510,1920,2330,2742,3154,3600),
            ("Gray","White","Yellow","Cyan","Green","Magenta","Red","Blue","Gray"),
            [(414,512,512)]+values+[(414,512,512)]):
        a,b,c = verify(x,y,value)
        print(f"{label:5}   {name:8} {a:4} {b:4} {c:4}")
for x,level in zip((240,686,995,1201,1407,1613,1818,2022,2227,2433,2639,2845,3051,3257,3600),
                   (721,4,64,152,239,327,414,502,590,677,765,852,940,1019,721)):
    verify(x,1350,(level,512,512))
for x in range(3840):
    level = 64 if x<480 else 4 if x<1598 else min(1019,5+(x-1598)//2)
    verify(x,1530,(level,512,512))
for x,level in ((600,64),(810,48),(950,64),(1080,80),(1200,64),(1360,99),(1550,64),(2200,721),(3000,64)):
    verify(x,1900,(level,512,512))
for x,value in zip((80,240,400,3440,3600,3760),[(694,307,526),(665,541,424),(631,330,430),(407,674,681),(360,405,706),(201,784,530)]):
    verify(x,1900,value)
print("PASS bars: both color rows, grayscale steps, full ramp, PLUGE and BT.709 patches.")

# Each frame is uniform. Sample the top-left four luma values.
frames = words(render(video, ["-vf", "crop=2:2:0:0,extractplanes=y", "-frames:v", str(3 * nominal),
                        "-pix_fmt", "gray10le", "-f", "rawvideo", "pipe:1"]))
expected_frames = array.array("H", (940 if n % nominal == 0 else 64 for n in range(3 * nominal) for _ in range(4)))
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
print(f"PASS video: white at frames 0, {nominal} and {2*nominal}. Luma: white 940, black 64.")
print(f"PASS audio: 1 kHz on both channels, peak {peak:.2f} dBFS.")
print(f"PASS timing: one frame and {pulse} samples per channel per pulse.")
print("PASS silence: both channels are silent between pulses.")
