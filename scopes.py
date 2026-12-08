"""Display SDR waveform and chroma traces from the decoded video stream."""
import argparse
from pathlib import Path
import subprocess
import sys

from media_files import probe

# Plot 8-bit signal codes, not display RGB. Both plots have 256 rows.
SCOPE_FILTER = (
    "format=yuv444p,split[wy][uv];"
    "[wy]waveform=components=1:mirror=1:intensity=1:graticule=green,"
    "scale=768:256:flags=neighbor,setsar=1[w];"
    "[uv]vectorscope=x=1:y=2:intensity=1:graticule=green:colorspace=709,"
    "setsar=1[v];[w][v]hstack"
)


def scopes_command(argv):
    parser = argparse.ArgumentParser(prog="testcard.py scopes",
                                     description="Display FHD BT.709 waveform and vectorscope.")
    parser.add_argument("file", type=Path)
    path = parser.parse_args(argv).file.resolve()
    try:
        if not path.is_file():
            raise ValueError(f"File not found: {path}")
        streams = probe(path, "-select_streams", "v:0", "-show_streams")["streams"]
        video = streams[0] if streams else {}
        if ((video.get("width"), video.get("height")) != (1920, 1080)
                or any(video.get(tag) != "bt709" for tag in
                       ("color_space", "color_transfer", "color_primaries"))
                or not (video.get("color_range") == "tv" or
                        (video.get("codec_name") == "prores" and not video.get("color_range")))):
            raise ValueError("Expected 1920x1080 limited-range BT.709 video.")
        subprocess.run(["ffplay", "-v", "error", "-autoexit", "-an", "-sn", "-vst", "v:0",
                        "-window_title", "Waveform Y'  |  Vectorscope Cb/Cr", "-vf",
                        SCOPE_FILTER, str(path)], check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"FAIL scopes: {error}", file=sys.stderr)
        return 1
    return 0
