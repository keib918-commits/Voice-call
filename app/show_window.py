"""Open the PC call window for one call - the launcher for macOS and Linux (Windows uses show_transcript.ps1).

usage:  <install>/.venv/bin/python <install>/app/show_window.py <call folder>/transcript.md

Closes this install's earlier call window (its process id is kept in data/viewer.pid), then starts a new one that
follows the given transcript file, detached from the command that started it. Prints "OK ..." or "FAIL ...".
Needs tkinter (Linux: the system package python3-tk; macOS: the python.org installer includes it).
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vc_platform  # noqa: E402
import vc_settings  # noqa: E402

PID_FILE = vc_settings.DATA_DIR / "viewer.pid"


def main() -> int:
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_file():
        print("FAIL transcript not found")
        return 1
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("FAIL tkinter is missing (Linux: install the system package python3-tk)")
        return 2
    vc_settings.ensure_data_dir()
    try:
        old = int(PID_FILE.read_text(encoding="utf-8").strip())
        if vc_platform.pid_alive(old):
            vc_platform.terminate(old)
    except (OSError, ValueError):
        pass
    py = vc_platform.venv_python(vc_settings.ROOT_DIR / ".venv", windowless=True)
    if not py.exists():
        py = Path(sys.executable)
    p = subprocess.Popen([str(py), str(HERE / "transcript_viewer.pyw"), sys.argv[1]], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **vc_platform.popen_detached_kwargs())
    PID_FILE.write_text(str(p.pid), encoding="utf-8")
    time.sleep(1.5)
    if p.poll() is not None:
        print(f"FAIL the call window closed at once (exit {p.returncode})")
        return 3
    print(f"OK call window pid {p.pid}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
