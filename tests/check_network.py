"""Network check: scans every code file of this package for network use and fails on anything not on the list below.

The package may contact only:
  1. the user's own phone bridge on 127.0.0.1 (engine.py talks to it; updater.py only checks whether its port is busy)
  2. the voice service the user configured (voices.py; edge-tts, called from engine.py, for the free Microsoft voice)
  3. the speech-recognition model download that faster-whisper does on first use (WhisperModel, engine.py)
  4. GitHub over HTTPS - only when the user runs them: installer/updater.py (the update command), and the one-line
     installs get.ps1 (Invoke-WebRequest) / get.sh (curl): the public releases/latest API, then the release's zip and
     SHA256SUMS from GitHub's download hosts - the hosts of updater.py's GITHUB_HOSTS, nothing else. The address
     that fetches get.ps1 / get.sh itself (raw.githubusercontent.com) is only printed in their header (PRINT_ONLY)
  5. the phone page talking to its own origin (relative fetch, WebSocket to location.host) - the user's own bridge
  6. PyPI, through pip, only from install.ps1 / install.sh while the user runs the installer (the packages listed in
     requirements.txt and requirements-gpu.txt)
Claude Code, started by the bridge for phone calls, is a separate product with its own connections to Anthropic.
There is no telemetry, analytics or crash reporting; any such name in the code fails the check, and so does any URL
to a host outside the list. URLs that are only PRINTED as installation instructions are listed in PRINT_ONLY.

Run:  python tests/check_network.py        exit 0 = clean, 1 = something outside the list (printed)
Standard library only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()
CODE_EXT = {".py", ".pyw", ".ps1", ".sh", ".cmd", ".html", ".js"}
DATA_FILES = ("settings.example.json", "bridge_projects.example.json", "update_source.json",
              "installer/messages.ko.json", "installer/messages.en.json")
SKIP_DIRS = {".venv", "data", "__pycache__", ".git"}

# hosts the program itself may send requests to
RUNTIME_HOSTS = {"127.0.0.1", "localhost", "api.typecast.ai", "api.openai.com", "api.elevenlabs.io", "api.github.com"}
# URLs only shown to the user as instructions (the package never requests them)
PRINT_ONLY = {"https://claude.ai/install.ps1", "https://claude.ai/install.sh", "https://code.claude.com/docs",
              "https://www.python.org/downloads/",
              "https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1",
              "https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh"}
# files allowed to contain the GitHub API address
GITHUB_API_FILES = {"installer/updater.py", "get.ps1", "get.sh"}
# the one-line installs: their only network use is GitHub (checked by check_get_script)
GET_SCRIPTS = {"get.ps1", "get.sh"}

# network primitive -> (the only files allowed to use it, the file types the pattern applies to; None = all code)
PY = {".py", ".pyw"}
JS = {".html", ".js"}
SHELL = {".ps1", ".sh", ".cmd"}
PRIMITIVES = {
    r"\burllib\.request\b": ({"app/engine.py", "app/voices.py", "installer/updater.py"}, PY),
    r"\b(urlopen|build_opener)\(": ({"app/engine.py", "app/voices.py", "installer/updater.py"}, PY),
    r"\bimport socket\b|\bsocket\.(create_connection|socket)\(": ({"installer/updater.py"}, PY),
    r"\bimport (http\.client|requests|httpx|pycurl|urllib3|websocket)\b|\bfrom (requests|httpx|urllib3|aiohttp\.client)\b"
    r"|\bClientSession\(|\b(requests|httpx)\.(get|post|put|request|Session|Client|AsyncClient)\b": (set(), PY),
    r"\bedge_tts\.Communicate\(": ({"app/engine.py"}, PY),
    r"\bWhisperModel\(": ({"app/engine.py"}, PY),
    r"\bfetch\(": ({"app/phone_call.html"}, JS),
    r"\bnew WebSocket\(": ({"app/phone_call.html"}, JS),
    r"XMLHttpRequest|sendBeacon|\bEventSource\(|\bimportScripts\(": (set(), JS),
    r"(?i)Invoke-WebRequest|Invoke-RestMethod|\biwr\b|\birm\b": ({"get.ps1"}, SHELL),
    r"(?i)Net\.WebClient|Start-BitsTransfer|HttpClient|HttpWebRequest|WebRequest\]::Create|Net\.Sockets|TcpClient": (set(), SHELL),
    r"(^|[\s;|&(`$])curl(\s|$)": ({"get.sh"}, SHELL),
    r"(^|[\s;|&(`$])wget(\s|$)|/dev/(tcp|udp)/": (set(), SHELL),
    # the installers download the Python packages of requirements*.txt from PyPI - only when the user runs them
    r"\bpip\b[^\n]*\binstall\b": ({"install.ps1", "install.sh"}, SHELL),
}
# exact lines allowed to contain a primitive although the file is not listed: printed instructions, never executed
PRINTED_LINES = {
    "install.ps1": {"Write-Host '    irm https://claude.ai/install.ps1 | iex'"},
}
TELEMETRY = re.compile(r"(?i)telemetry|analytics|\bsentry\b|\bposthog\b|\bmixpanel\b|\bamplitude\b|segment\.(io|com)|"
                       r"google-?analytics|googletagmanager|\bgtag\(|\bdatadog\b|\bnewrelic\b|\bbugsnag\b|\brollbar\b|"
                       r"\bcrashlytics\b|\bappcenter\b|plausible\.io|\bmatomo\b|\bhotjar\b|phone[_ -]?home")
URL = re.compile(r"""https?://[^\s"'`<>)\]\\]+""")


def files():
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.resolve() == SELF or SKIP_DIRS & set(p.relative_to(ROOT).parts):
            continue
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix.lower() in CODE_EXT or rel in DATA_FILES:
            yield rel, p.read_text(encoding="utf-8", errors="replace")


def check() -> list[str]:
    problems = []
    for rel, text in files():
        is_code = Path(rel).suffix.lower() in CODE_EXT
        for n, line in enumerate(text.splitlines(), 1):
            where = f"{rel}:{n}"
            for m in URL.finditer(line):
                url = m.group(0).rstrip(".,;:")
                host = re.sub(r"^https?://", "", url).split("/")[0].split(":")[0].lower()
                if url in PRINT_ONLY or any(url.startswith(p + "/") for p in PRINT_ONLY):
                    continue
                if host in RUNTIME_HOSTS:
                    if host == "api.github.com" and rel not in GITHUB_API_FILES:
                        problems.append(f"{where}: GitHub URL outside the updater and the one-line installs: {url}")
                    if rel in GET_SCRIPTS and host not in ("api.github.com", "127.0.0.1"):
                        problems.append(f"{where}: the one-line install may contact only GitHub: {url}")
                    if url.startswith("http://") and host not in ("127.0.0.1", "localhost"):
                        problems.append(f"{where}: plain http to a remote host: {url}")
                    continue
                problems.append(f"{where}: URL to a host outside the list: {url}")
            if not is_code:
                continue
            stripped = line.strip()
            ext = Path(rel).suffix.lower()
            for pat, (allowed, kinds) in PRIMITIVES.items():
                if kinds is not None and ext not in kinds:
                    continue
                if re.search(pat, line) and rel not in allowed and stripped not in PRINTED_LINES.get(rel, set()):
                    problems.append(f"{where}: network use not allowed in this file ({pat}): {stripped[:120]}")
            if TELEMETRY.search(line):
                problems.append(f"{where}: telemetry / analytics name: {stripped[:120]}")
        if rel == "app/phone_call.html":
            for m in re.finditer(r"\bfetch\(\s*(['\"`]?)(.)(.)", text):
                # a path of the page's own origin: a quoted string starting with one "/" (not "//", which is another host)
                if not m.group(1) or m.group(2) != "/" or m.group(3) in "/\\":
                    problems.append(f"{rel}: fetch() to something other than a path of the page's own origin")
            for m in re.finditer(r"new WebSocket\(([^;]*)", text):
                if "location.host" not in m.group(1):
                    problems.append(f"{rel}: WebSocket to something other than the page's own host")
            if re.search(r"<(script|link|img|iframe)[^>]+(src|href)=['\"]?(https?:)?//", text, re.I):
                problems.append(f"{rel}: external resource in the page")
        if rel == "app/phone_bridge.py":
            hosts = re.findall(r"run_app\([^)]*host=['\"]([^'\"]+)['\"]", text)
            if hosts != ["127.0.0.1"]:
                problems.append(f"{rel}: the bridge must listen on 127.0.0.1 only (found {hosts})")
        if rel in GET_SCRIPTS:
            problems += check_get_script(rel, text)
    return problems


def github_hosts() -> set[str]:
    """The download hosts of installer/updater.py (GITHUB_HOSTS) - the one-line installs must use the same list."""
    text = (ROOT / "installer" / "updater.py").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"GITHUB_HOSTS\s*=\s*\{([^}]*)\}", text)
    return set(re.findall(r"['\"]([a-z0-9.-]+)['\"]", m.group(1))) if m else set()


# a host name written without a URL (e.g. in a list of allowed download hosts)
HOST_NAME = re.compile(r"(?<![\w.-])[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|dev|app|ai|co|cloud|info|xyz)(?![\w-])")
# switching off the HTTPS certificate check
NO_TLS_CHECK = re.compile(r"(?i)SkipCertificateCheck|ServerCertificateValidationCallback|--insecure|(^|\s)-k(\s|$)|"
                          r"SecurityProtocolType\]::(Ssl3|Tls|Tls11)\b")


def check_get_script(rel: str, text: str) -> list[str]:
    """get.ps1 / get.sh: every host they name is GitHub's (updater.py's download hosts, plus raw.githubusercontent.com
    of the printed one-line command), and the HTTPS certificate check is never switched off."""
    problems = []
    gh = github_hosts()
    if not gh:
        return [f"{rel}: could not read GITHUB_HOSTS from installer/updater.py"]
    allowed = gh | {"raw.githubusercontent.com"}
    for n, line in enumerate(text.splitlines(), 1):
        for m in HOST_NAME.finditer(line):
            if m.group(0) not in allowed:
                problems.append(f"{rel}:{n}: host outside GitHub in the one-line install: {m.group(0)}")
        if NO_TLS_CHECK.search(line):
            problems.append(f"{rel}:{n}: HTTPS certificate check switched off or an old TLS version: {line.strip()[:120]}")
    return problems


def main() -> int:
    problems = check()
    for p in problems:
        print("FAIL " + p)
    print("network check: " + ("clean" if not problems else f"{len(problems)} problem(s)"))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    sys.exit(main())
