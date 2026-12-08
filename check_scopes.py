"""Check rendered trace coordinates against independent 75% SDR and HLG bar references."""
from pathlib import Path
import subprocess
import sys
import tempfile

from media_files import probe
from scopes import scope_filter

profile = sys.argv[1] if len(sys.argv) > 1 else "fhd"
hdr = profile == "uhd-hlg"
levels = 1024 if hdr else 256
width = 4 * levels

with tempfile.TemporaryDirectory() as work:
    bars = Path(work) / "bars.mov"
    subprocess.run([sys.executable, "testcard.py", "export", profile, "bars", str(bars),
                    "--duration", "0.12"], check=True)
    subprocess.run([sys.executable, "testcard.py", "check-file", "bars", str(bars)], check=True)
    video = probe(bars, "-select_streams", "v:0", "-show_streams")["streams"][0]
    pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(bars), "-vf",
                                      scope_filter(video) + ",format=yuv444p,extractplanes=y", "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"])

if len(pixels) != width * levels:
    raise SystemExit("FAIL: unexpected scope layout")


def trace(x, y):
    # Allow one pixel for source quantization; dim graticule marks must not pass.
    return max(pixels[row * width + col] for row in range(y-1, y+2)
               for col in range(x-1, x+2)) >= 220


bars = ((180,128,128), (168,44,136), (145,147,44), (133,63,52),
        (63,193,204), (51,109,212), (28,212,120))
if hdr:
    bars = ((721,512,512), (682,176,539), (548,606,176), (509,270,203),
            (276,754,821), (237,418,848), (103,848,485))
for i, (luma, cb, cr) in enumerate(bars):
    x = 3*levels//8 + (2*i+1)*9*levels//56
    if not trace(x, levels-1-luma):
        raise SystemExit(f"FAIL waveform: bar {i+1}, expected Y={luma}")
    if not trace(3*levels+cb, levels-1-cr):
        raise SystemExit(f"FAIL vectorscope: bar {i+1}, expected Cb/Cr={cb}/{cr}")
print(f"PASS {profile}: seven waveform levels and seven chroma positions")
