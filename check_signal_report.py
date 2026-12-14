"""Verify the machine-readable QC contract using controlled sync recordings."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

cli = [sys.executable, "testcard.py"]


def report(path, profile, expected_status, code, *options):
    run = subprocess.run(cli + ["report-sync", profile, path, *options], capture_output=True, text=True)
    data = json.loads(run.stdout)
    assert (data["result"], run.returncode) == (expected_status, code), data
    return data


with tempfile.TemporaryDirectory() as work:
    source = Path(work) / "sync.mov"
    subprocess.run(cli + ["export", "fhd", "sync", source, "--duration", "3.2"], check=True)
    good = report(source, "fhd", "PASS", 0)
    assert all(c["result"] == "PASS" for c in good["checks"])
    assert good["evidence"]["video_frames"] == 80
    assert good["evidence"]["matched_pairs_per_channel"] == [4, 4]
    assert good["provenance"]["video_stream_index"] != good["provenance"]["audio_stream_index"]

    wrong = report(source, "uhd", "FAIL", 1)
    assert [c["name"] for c in wrong["checks"] if c["result"] == "FAIL"] == ["raster"]

    delayed = Path(work) / "delayed.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-af", "adelay=40|40",
                    "-c:v", "copy", "-c:a", "pcm_s24le", delayed], check=True)
    shifted = report(delayed, "fhd", "FAIL", 1)
    failures = [c for c in shifted["checks"] if c["result"] == "FAIL"]
    assert len(failures) == 1 and failures[0]["name"] == "audio_minus_video_ms"
    assert abs(failures[0]["measured"] - 40) <= 1

    # Even one channel one millisecond late must not pass the strict timing gate.
    slight = Path(work) / "one-channel.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-af", "adelay=0|48S",
                    "-c:v", "copy", "-c:a", "pcm_s24le", slight], check=True)
    strict = report(slight, "fhd", "FAIL", 1)
    timing = next(c for c in strict["checks"] if c["name"] == "audio_minus_video_ms")
    assert (timing["measured"], timing["tolerance"], timing["result"]) == (1, 0, "FAIL")

    invalid = Path(work) / "broken.mov"
    invalid.write_bytes(b"not a video")
    broken = report(invalid, "fhd", "ERROR", 2)
    assert broken["checks"][-1]["result"] == "ERROR" and not broken["evidence"]

    # At 50p the frame count doubles from 25p while the one-second flash cadence stays fixed.
    for profile in ("fhd", "uhd"):
        path = Path(work) / f"{profile}-50p.mov"
        subprocess.run(cli + ["export", profile, "sync", path, "--fps", "50",
                              "--duration", "3.2"], check=True)
        evidence = report(path, profile, "PASS", 0, "--fps", "50")["evidence"]
        assert evidence["video_frames"] == 160
        assert evidence["matched_pairs_per_channel"] == [4, 4]
        assert evidence["worst_signed_offset_ms"] == 0
print("PASS: aligned recording, wrong raster, late audio, unreadable signal and 1080p50/2160p50 sync")
