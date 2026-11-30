"""Prepare a PC voice call: make the call folder and the call agent's rules, print what the main session needs.

usage:  <install>\\.venv\\Scripts\\python.exe <install>\\app\\newcall.py --project <name> [--path <project folder>]
        (macOS / Linux: <install>/.venv/bin/python <install>/app/newcall.py ...)

Makes  <install>\\data\\calls\\<project>\\<YYYY-MM-DD_HHMMSS>\\  with
  transcript.md   empty; the call agent appends both sides of the talk, the call window shows it live
  agent.md        the call agent's complete rules, with the names and phrases from settings.json
and prints one JSON object (UTF-8) with the paths and the phrases the main session may need.
brief.md is written by the main session itself (only it knows what is on the user's screen).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vc_platform  # noqa: E402
import vc_settings  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="project name, normally the folder name of the session")
    ap.add_argument("--path", default="", help="the project folder (default: the current folder)")
    a = ap.parse_args()

    cfg = vc_settings.load()
    path = a.path or str(Path.cwd())
    call_dir = vc_settings.CALLS_DIR / vc_settings.safe_name(a.project) / time.strftime("%Y-%m-%d_%H%M%S")
    call_dir.mkdir(parents=True, exist_ok=True)
    (call_dir / "transcript.md").write_text("", encoding="utf-8")
    tpl = (HERE / "pc_agent_template.md").read_text(encoding="utf-8")
    (call_dir / "agent.md").write_text(
        vc_settings.fill_template(tpl, cfg, {"project": a.project, "path": path, "call_dir": str(call_dir)}),
        encoding="utf-8")
    out = {
        "call_dir": str(call_dir),
        "transcript": str(call_dir / "transcript.md"),
        "brief": str(call_dir / "brief.md"),
        "agent_rules": str(call_dir / "agent.md"),
        # the command that opens the call window on this operating system (run it as given, as one argument list)
        "show_window_cmd": (["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                             str(HERE / "show_transcript.ps1"), "-Path", str(call_dir / "transcript.md")]
                            if vc_platform.IS_WIN else
                            [str(vc_platform.venv_python(vc_settings.ROOT_DIR / ".venv")), str(HERE / "show_window.py"),
                             str(call_dir / "transcript.md")]),
        "os": vc_platform.NAME,
        "language": cfg["language"],
        "assistant_name": cfg["assistant_name"],
        "user_title": cfg["user_title"],
        "greeting": cfg["greeting"],
        "handoff_phrase": cfg["handoff_phrase"],
        "closing_phrase": cfg["closing_phrase"],
        "idle_closing_phrase": cfg["idle_closing_phrase"],
    }
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
