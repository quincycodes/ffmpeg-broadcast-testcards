"""Verify clean bar reports and a chroma error invisible to metadata checks."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

cli = [sys.executable, "testcard.py"]
profile = sys.argv[1] if len(sys.argv) > 1 else "fhd"


def report(path, expected_code):
    proc = subprocess.run(cli + ["report-bars", profile, path], capture_output=True, text=True)
    data = json.loads(proc.stdout)
    assert proc.returncode == expected_code, data
    return data


with tempfile.TemporaryDirectory() as work:
    source = Path(work) / "bars.mov"
    subprocess.run(cli + ["export", profile, "bars", source, "--duration", "0.12"], check=True)
    good = report(source, 0)
    assert good["result"] == "PASS"
    assert len(good["evidence"]["sample_columns"]) == 7
    expected_y = 682 if profile == "uhd-hlg" else 672
    yellow = next(c for c in good["checks"] if c["name"] == "yellow_Y")
    assert abs(yellow["measured"] - expected_y) <= 4
    if profile == "fhd":
        wrong_geometry = Path(work) / "wrong-dar.mov"
        subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-map", "0", "-c", "copy",
                        "-aspect", "4:3", wrong_geometry], check=True)
        wrong = report(wrong_geometry, 1)
        assert {c["name"] for c in wrong["checks"] if c["result"] != "PASS"} == {
            "sample_aspect_ratio", "display_aspect_ratio"}, wrong

        # Inspect actual signed PCM codes, independently of generator arithmetic.
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", source, "-map", "0:a:0",
                                       "-c:a", "copy", "-f", "s24le", "pipe:1"])
        for channel in (0, 1):
            values = [int.from_bytes(raw[i:i+3], "little", signed=True)
                      for i in range(3*channel, len(raw), 6)]
            assert (min(values), max(values)) == (-1048576, 1048575)
        damaged = Path(work) / "wrong-chroma.mkv"
        subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-frames:v", "1",
                        "-vf", "geq=lum='lum(X,Y)':cb='cb(X,Y)+16*between(X/W,0.25,0.32)':cr='cr(X,Y)'",
                        "-c:v", "ffv1", "-c:a", "copy", damaged], check=True)
        bad = report(damaged, 1)
        assert bad["result"] == "FAIL"
        assert [c["name"] for c in bad["checks"] if c["result"] != "PASS"] == ["yellow_Cb"], bad
print("PASS: decoded bar report", profile)
