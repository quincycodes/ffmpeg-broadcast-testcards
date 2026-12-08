"""Check rendered trace coordinates against independent 75% BT.709 bar references."""
from pathlib import Path
import subprocess
import sys
import tempfile

from scopes import SCOPE_FILTER

with tempfile.TemporaryDirectory() as work:
    bars = Path(work) / "bars.mov"
    subprocess.run([sys.executable, "testcard.py", "export", "fhd", "bars", str(bars),
                    "--duration", "0.12"], check=True)
    subprocess.run([sys.executable, "testcard.py", "check-file", "bars", str(bars)], check=True)
    pixels = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(bars), "-vf",
                                      SCOPE_FILTER + ",extractplanes=y", "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"])

if len(pixels) != 1024 * 256:
    raise SystemExit("FAIL: unexpected scope layout")


def trace(x, y):
    # Allow one pixel for source quantization; dim graticule marks must not pass.
    return max(pixels[row * 1024 + col] for row in range(y-1, y+2)
               for col in range(x-1, x+2)) >= 220


for i, (luma, cb, cr) in enumerate(((180,128,128), (168,44,136), (145,147,44),
                                    (133,63,52), (63,193,204), (51,109,212), (28,212,120))):
    if not trace(96 + (2*i+1)*576//14, 255-luma):
        raise SystemExit(f"FAIL waveform: bar {i+1}, expected Y={luma}")
    if not trace(768+cb, 255-cr):
        raise SystemExit(f"FAIL vectorscope: bar {i+1}, expected Cb/Cr={cb}/{cr}")
print("PASS: seven waveform levels and seven chroma positions")
