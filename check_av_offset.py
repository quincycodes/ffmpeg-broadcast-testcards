"""Exercise both signs and zero through the public CLI with known sync delays."""
from pathlib import Path
import subprocess
import sys
import tempfile

cli = [sys.executable, "testcard.py"]
with tempfile.TemporaryDirectory() as work:
    source = Path(work) / "sync.mov"
    subprocess.run(cli + ["export", "fhd", "sync", source, "--duration", "3.2"], check=True)
    for delay, stream, text in ((0, "a", "aligned within 2 ms"), (0.040, "a", "lags video by 40 ms"),
                                (0.080, "v", "leads video by 80 ms")):
        capture = Path(work) / f"{delay}.mkv"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", source,
                        "-itsoffset", str(delay), "-i", source,
                        "-map", "1:v" if stream == "v" else "0:v",
                        "-map", "1:a" if stream == "a" else "0:a",
                        "-c", "copy", capture], check=True)
        result = subprocess.check_output(cli + ["av-offset", capture], text=True)
        if text not in result:
            raise SystemExit(f"Expected {text}; got {result.strip()}")
        print(result.strip())
    shifted = Path(work) / "shifted.mkv"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", source,
                    "-af", "adelay=120|120", "-c:v", "copy", "-c:a", "pcm_s24le", shifted], check=True)
    result = subprocess.check_output(cli + ["av-offset", shifted], text=True)
    if "lags video by 120 ms" not in result:
        raise SystemExit(f"Failed to detect delayed samples: {result.strip()}")
    print(result.strip())
