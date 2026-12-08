"""Verify CBR on static bars from a real local RTMP receiver, without a stream key."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

with tempfile.TemporaryDirectory() as work:
    capture = Path(work) / "received.mkv"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"rtmp://127.0.0.1:{sock.getsockname()[1]}/live/test"
    receiver = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-listen", "1",
                                 "-i", url, "-c", "copy", str(capture)])
    try:
        time.sleep(1)
        subprocess.run([sys.executable, "testcard.py", "stream", "fhd", "bars", url,
                        "--fps", "30", "--youtube", "--duration", "125"], check=True, timeout=160)
        receiver.wait(timeout=15)
    finally:
        if receiver.poll() is None:
            receiver.kill()
            receiver.wait()

    packets = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets",
        "-show_entries", "packet=pts_time,size,flags", "-of", "json", str(capture)]))["packets"]

keys = [float(p["pts_time"]) for p in packets if "K" in p["flags"]]
if len(keys) < 62 or any(abs(b-a-2) > 0.002 for a,b in zip(keys, keys[1:])):
    raise SystemExit("FAIL: expected a keyframe every two seconds.")

# Ignore encoder startup, then measure twelve non-overlapping ten-second windows.
rates = []
for start in range(5, 116, 10):
    size = sum(int(p["size"]) for p in packets if start <= float(p["pts_time"]) < start+10)
    rates.append(8 * size / 10000)
if any(abs(rate-6800) > 136 for rate in rates):
    raise SystemExit(f"FAIL: video payload outside 6800 kb/s ±2%: {rates}")
print(f"PASS: {min(rates):.1f}–{max(rates):.1f} kb/s over 120 seconds; two-second GOP.")
