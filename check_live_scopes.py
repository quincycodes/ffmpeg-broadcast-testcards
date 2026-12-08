"""Exercise the actual scopes CLI on POSIX using loopback and an SDL virtual display."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time

CLI = [sys.executable, str(Path(__file__).with_name("testcard.py").resolve())]


def check(protocol, profile):
    kind = socket.SOCK_STREAM if protocol == "rtmp" else socket.SOCK_DGRAM
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"{protocol}://127.0.0.1:{sock.getsockname()[1]}"
    if protocol == "rtmp":
        url += "/live/test"
    source = url + ("?mode=listener" if protocol == "srt" else "")
    target = url + ("?mode=caller&pkt_size=1316" if protocol == "srt" else "")
    args = ["scopes", source, "--profile", profile]
    if protocol == "rtmp":
        args.append("--listen")
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, SDL_RENDER_DRIVER="software", SDL_VIDEODRIVER="dummy",
                   FFREPORT="file=receiver.log:level=48")
        rx = subprocess.Popen(CLI + args, env=env, cwd=work, start_new_session=True,
                              stderr=subprocess.DEVNULL)
        try:
            log = Path(work) / "receiver.log"
            deadline = time.monotonic() + 15
            while not log.exists():
                if rx.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError(f"{protocol} receiver did not start")
                time.sleep(0.1)
            time.sleep(0.7)
            subprocess.run(CLI + ["stream", profile, "bars", target, "--duration", "3"],
                           check=True, timeout=45)
            # UDP has no EOF: wait for proof of display, not process termination.
            size = "4096x1024" if profile == "uhd-hlg" else "1024x256"
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if log.exists() and f"Created {size} texture" in log.read_text(errors="replace"):
                    print(f"PASS {protocol} {profile}: rendered live scopes")
                    return
                if rx.poll() is not None:
                    break
                time.sleep(0.1)
            raise RuntimeError(f"No {size} scope texture rendered for {protocol} {profile}")
        finally:
            try:
                os.killpg(rx.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            rx.wait(timeout=10)


if __name__ == "__main__":
    for transport, profile in (("udp", "uhd"), ("srt", "uhd-hlg"), ("rtmp", "fhd")):
        check(transport, profile)
