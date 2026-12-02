"""Helper for install.sh / uninstall.sh (macOS, Linux). Standard library only, so it runs on the system Python
before the tool's own environment exists. Never run on macOS or Linux by the author - see docs/en/macos-linux.md.

  setup_helper.py msg <lang> <key> [args...]            print a message from messages.<lang>.json ({0}, {1}, ...)
  setup_helper.py lang-of <settings.json>               print the language in a settings file ("ko" if none)
  setup_helper.py lang-code <answer>                    1 / Enter / ko -> ko ; 2 / en / english -> en
  setup_helper.py settings <root> <lang> <name> <title> <wake>
                                                        create <root>/settings.json from the example (never overwrite)
  setup_helper.py token <file>                          create the bridge token if it does not exist
  setup_helper.py skill-text <root>                     print SKILL.md with the install folder filled in
  setup_helper.py skill-same <installed SKILL.md> <root>   exit 0 when the installed skill is exactly this one
  setup_helper.py skill-mine <installed SKILL.md> <root>   exit 0 when the installed skill names this install
  setup_helper.py service <linux|macos> <root>          print a systemd user unit / launchd plist for the bridge
"""
from __future__ import annotations

import json
import os
import plistlib
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABEL = "local.voice-call.bridge"
UNIT_NAME = "voice-call-bridge.service"


def msg(lang: str, key: str, *args: str) -> str:
    lang = lang if lang in ("ko", "en") else "ko"
    try:
        m = json.loads((HERE / f"messages.{lang}.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        m = {}
    s = m.get(key, key)
    try:
        return s.format(*args)
    except (IndexError, KeyError, ValueError):
        return s


def lang_code(answer: str) -> str:
    a = (answer or "").strip().lower()
    return "en" if a in ("2", "en", "e", "english") else "ko"


def lang_of(path: str) -> str:
    try:
        return "en" if json.loads(Path(path).read_text(encoding="utf-8-sig")).get("language") == "en" else "ko"
    except Exception:  # noqa: BLE001
        return "ko"


def make_settings(root: str, lang: str, name: str, title: str, wake: str) -> int:
    dst = Path(root) / "settings.json"
    if dst.exists():
        return 0
    data = json.loads((Path(root) / "settings.example.json").read_text(encoding="utf-8-sig"))
    data["language"] = lang if lang in ("ko", "en") else "ko"
    data["assistant_name"] = name
    data["user_title"] = title
    data["wake_words"] = [wake]
    tmp = dst.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, dst)
    return 0


def make_token(path: str) -> int:
    p = Path(path)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(secrets.token_urlsafe(32), encoding="utf-8")
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
    return 0


def skill_text(root: str) -> str:
    return (Path(root) / "skills" / "call" / "SKILL.md").read_text(encoding="utf-8").replace("__VOICE_CALL_DIR__", root)


def _systemd_quote(s: str) -> str:
    """One quoted argument of a systemd command line: backslash, quote and % (a specifier) escaped."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'


def service_text(kind: str, root: str) -> str:
    rootp = Path(root)
    py = str(rootp / ".venv" / "bin" / "python")
    bridge = str(rootp / "app" / "phone_bridge.py")
    app = str(rootp / "app")
    if kind == "linux":
        return "\n".join([
            "[Unit]",
            "Description=voice-call phone bridge (Claude Code voice calls from the phone)",
            "After=network-online.target",
            "",
            "[Service]",
            "Type=simple",
            "WorkingDirectory=" + app.replace("%", "%%"),
            "ExecStart=" + _systemd_quote(py) + " " + _systemd_quote(bridge),
            "Restart=on-failure",
            "RestartSec=5",
            "",
            "[Install]",
            "WantedBy=default.target",
            "",
        ])
    if kind == "macos":
        return plistlib.dumps({
            "Label": LABEL,
            "ProgramArguments": [py, bridge],
            "WorkingDirectory": app,
            "RunAtLoad": True,
            "KeepAlive": False,
            "ProcessType": "Background",
        }).decode("utf-8")
    raise SystemExit("service: linux or macos")


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "msg":
        print(msg(args[0], args[1], *args[2:]))
    elif cmd == "lang-of":
        print(lang_of(args[0]))
    elif cmd == "lang-code":
        print(lang_code(args[0] if args else ""))
    elif cmd == "settings":
        return make_settings(*args[:5])
    elif cmd == "token":
        return make_token(args[0])
    elif cmd == "skill-text":
        sys.stdout.write(skill_text(args[0]))
    elif cmd == "skill-same":
        try:
            return 0 if Path(args[0]).read_text(encoding="utf-8") == skill_text(args[1]) else 1
        except OSError:
            return 1
    elif cmd == "skill-mine":
        try:
            return 0 if args[1] in Path(args[0]).read_text(encoding="utf-8") else 1
        except OSError:
            return 1
    elif cmd == "service":
        sys.stdout.write(service_text(args[0], args[1]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
