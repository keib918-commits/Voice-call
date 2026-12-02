"""Update this package from the latest GitHub release of the repository named in update_source.json.

Runs ONLY when the user starts it (update.cmd / update.ps1 / update.sh). Nothing in the package checks for updates
by itself, and nothing reports anything anywhere.

What it does, in order (any failure leaves the installation as it was):
  1. reads update_source.json {"repo": "OWNER/NAME"}; the placeholder means "no update source" -> stops
  2. reads the local version from VERSION
  3. asks the public GitHub API for the latest release (an ordinary HTTPS request: no token, no account, only the
     generic User-Agent "voice-call-updater"), shows the version and the release notes, asks before doing anything;
     the same or an older version -> stops
  4. downloads the release's zip asset and its SHA256SUMS asset, checks the zip's SHA-256; a mismatch or a missing
     asset -> stops. Only https URLs on GitHub hosts are followed, redirects included
  5. refuses while a call or the phone bridge is running
  6. backs up every package file it will replace or remove into data/backup/<old version>/
  7. extracts the zip into a temporary folder, rejecting absolute paths, "..", drive letters and links
  8. copies over only the package's own files (OWNED_DIRS / OWNED_FILES); never settings.json, bridge_projects.json,
     update_source.json, data/ or .venv/
Exit codes: 0 updated, 1 failed (nothing changed), 2 nothing to do (no source, up to date, declined), 3 busy.

Standard library only, so it also runs when the app itself is broken.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import stat
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import setup_helper  # noqa: E402

PLACEHOLDER = "OWNER/NAME"
USER_AGENT = "voice-call-updater"
GITHUB_API = "https://api.github.com"
# Hosts a release download may come from (the API, the release page, and GitHub's download hosts it redirects to).
GITHUB_HOSTS = {"api.github.com", "github.com", "objects.githubusercontent.com",
                "release-assets.githubusercontent.com", "github-releases.githubusercontent.com"}
# FOR THE TESTS ONLY: when this environment variable is set, the API base URL is taken from it and plain http to
# 127.0.0.1 is accepted, so the tests can serve a fake release from their own process. Never set it yourself.
TEST_API_ENV = "VOICE_CALL_UPDATE_TEST_API"

OWNED_DIRS = ("app", "skills", "installer", "tests", "docs")
OWNED_FILES = ("VERSION", "LICENSE.md", "README.md", "README_KO.md", "THIRD_PARTY.md", "CHECKLIST.md", "SECURITY.md", "CHANGELOG.md", ".gitignore",
               "requirements.txt", "requirements-gpu.txt", "settings.example.json", "bridge_projects.example.json",
               "install.ps1", "install.cmd", "install.sh", "uninstall.ps1", "uninstall.cmd", "uninstall.sh",
               "update.ps1", "update.cmd", "update.sh", "get.ps1", "get.sh")
NEVER = ("settings.json", "bridge_projects.json", "update_source.json", "data", ".venv")
MAX_JSON = 2 * 1024 * 1024
MAX_ZIP = 200 * 1024 * 1024
MAX_UNZIPPED = 500 * 1024 * 1024
MAX_ENTRIES = 5000
TIMEOUT = 30


class UpdateError(Exception):
    """A failure; the message is shown to the user (already in their language)."""


class Busy(Exception):
    pass


LANG = "ko"


def t(key: str, *args) -> str:
    return setup_helper.msg(LANG, key, *[str(a) for a in args])


def say(text: str) -> None:
    print("  " + text, flush=True)


def ask(question: str) -> bool:
    try:
        a = input(f"{question} {t('yes_no')} ")
    except EOFError:
        return False
    return a.strip().lower() in ("y", "yes", "ㅛ", "예")


# ----------------------------------------------------------------------------- versions and the source
def parse_version(s: str) -> tuple:
    v = str(s or "").strip()
    if v[:1] in ("v", "V"):
        v = v[1:]
    v = re.split(r"[-+]", v, maxsplit=1)[0]
    parts = v.split(".")
    if not (1 <= len(parts) <= 4) or not all(p.isdigit() for p in parts):
        raise UpdateError(t("up_bad_version", s))
    return tuple(int(p) for p in parts) + (0,) * (4 - len(parts))


def show_version(v: tuple) -> str:
    while len(v) > 3 and v[-1] == 0:
        v = v[:-1]
    return ".".join(str(x) for x in v)


def read_local_version() -> tuple:
    try:
        return parse_version((ROOT / "VERSION").read_text(encoding="utf-8-sig"))
    except OSError:
        raise UpdateError(t("up_bad_version", "VERSION")) from None


def read_repo() -> str | None:
    try:
        repo = str(json.loads((ROOT / "update_source.json").read_text(encoding="utf-8-sig")).get("repo") or "").strip()
    except (OSError, ValueError):
        repo = ""
    if not repo or repo == PLACEHOLDER:
        return None
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}", repo) or ".." in repo:
        raise UpdateError(t("up_bad_source", repo))
    return repo


# ----------------------------------------------------------------------------- HTTPS to GitHub only
def test_mode() -> bool:
    return bool(os.environ.get(TEST_API_ENV))


def api_base() -> str:
    return (os.environ.get(TEST_API_ENV) or GITHUB_API).rstrip("/")


def check_url(url: str) -> str:
    u = urllib.parse.urlsplit(url)
    host = (u.hostname or "").lower()
    if u.scheme == "https" and host in GITHUB_HOSTS:
        return url
    if test_mode() and u.scheme == "http" and host == "127.0.0.1":
        return url
    raise UpdateError(t("up_url_refused", f"{u.scheme}://{host}"))


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to an allowed address (checked before anything is sent there)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(urllib.parse.urljoin(req.full_url, newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, accept: str, limit: int, show: str = "") -> bytes:
    check_url(url)
    handlers = [_SafeRedirect()]
    if test_mode():
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            data = r.read(limit + 1)
    except UpdateError:
        raise
    except urllib.error.HTTPError as e:
        raise UpdateError(t("up_network", f"HTTP {e.code} {show}".strip())) from None
    except (urllib.error.URLError, OSError) as e:
        raise UpdateError(t("up_network", getattr(e, "reason", e))) from None
    if len(data) > limit:
        raise UpdateError(t("up_bad_zip", "too large"))
    return data


def latest_release(repo: str) -> dict:
    data = fetch(f"{api_base()}/repos/{repo}/releases/latest", "application/vnd.github+json", MAX_JSON, "releases/latest")
    try:
        rel = json.loads(data.decode("utf-8"))
    except ValueError:
        raise UpdateError(t("up_network", "not JSON")) from None
    if not isinstance(rel, dict) or "tag_name" not in rel:
        raise UpdateError(t("up_network", "no release"))
    return rel


def pick_assets(rel: dict) -> tuple[dict, dict]:
    assets = [a for a in (rel.get("assets") or []) if isinstance(a, dict) and a.get("name") and a.get("browser_download_url")]
    zips = [a for a in assets if str(a["name"]).lower().endswith(".zip")]
    if len(zips) > 1:
        zips = [a for a in zips if str(a["name"]).lower().startswith("voice-call")] or zips
    if len(zips) != 1:
        raise UpdateError(t("up_missing_asset", "zip"))
    sums = [a for a in assets if str(a["name"]) in ("SHA256SUMS", "SHA256SUMS.txt")]
    if not sums:
        raise UpdateError(t("up_missing_asset", "SHA256SUMS"))
    return zips[0], sums[0]


def parse_sums(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        m = re.fullmatch(r"\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*", line)
        if m:
            out[m.group(2)] = m.group(1).lower()
    return out


def clean_notes(text: str, limit: int = 4000) -> str:
    """Release notes are someone else's text: no terminal control characters, limited length."""
    s = "".join(ch for ch in str(text or "") if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    return s[:limit] + ("\n..." if len(s) > limit else "")


# ----------------------------------------------------------------------------- is anything running?
def busy_reason() -> str:
    """A call holds the call lock, or something listens on the bridge port."""
    try:
        d = json.loads((ROOT / "data" / "call.lock").read_text(encoding="utf-8"))
        if time.time() - float(d.get("ts", 0)) < 240 and _pid_alive(int(d.get("pid", 0))):
            return "call"
    except (OSError, ValueError, TypeError):
        pass
    try:
        port = int(json.loads((ROOT / "settings.json").read_text(encoding="utf-8-sig")).get("bridge_port") or 3791)
    except (OSError, ValueError, TypeError):
        port = 3791
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return "bridge"
    except OSError:
        return ""


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform.startswith("win"):
        import ctypes

        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


# ----------------------------------------------------------------------------- the zip
def _bad_name(name: str) -> bool:
    n = name.replace("\\", "/")
    # absolute, a drive letter or any ":" (also Windows alternate data streams), NUL, or a ".." part
    if not n or "\x00" in n or n.startswith("/") or ":" in n:
        return True
    return any(part == ".." for part in n.split("/"))


def safe_extract(zip_path: Path, dest: Path) -> Path:
    """Extract with protection against path traversal and zip bombs; returns the package folder inside dest."""
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise UpdateError(t("up_bad_zip", "not a zip")) from None
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ENTRIES:
            raise UpdateError(t("up_bad_zip", "too many entries"))
        if sum(i.file_size for i in infos) > MAX_UNZIPPED:
            raise UpdateError(t("up_bad_zip", "too large"))
        dest_real = dest.resolve()
        for i in infos:
            if _bad_name(i.filename):
                raise UpdateError(t("up_bad_zip", f"unsafe path {i.filename!r}"))
            if stat.S_ISLNK(i.external_attr >> 16):
                raise UpdateError(t("up_bad_zip", f"link {i.filename!r}"))
            target = (dest / i.filename.replace("\\", "/")).resolve()
            if target != dest_real and dest_real not in target.parents:
                raise UpdateError(t("up_bad_zip", f"unsafe path {i.filename!r}"))
        for i in infos:
            target = dest / i.filename.replace("\\", "/")
            if i.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(i) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
    # the package may sit in one top folder ("voice-call-0.2.0/...")
    if (dest / "VERSION").is_file():
        return dest
    tops = [p for p in dest.iterdir()]
    if len(tops) == 1 and tops[0].is_dir() and (tops[0] / "VERSION").is_file():
        return tops[0]
    raise UpdateError(t("up_bad_zip", "no VERSION file"))


# ----------------------------------------------------------------------------- what to copy
def _skip(rel: PurePosixPath) -> bool:
    return (rel.parts[0] in NEVER or "__pycache__" in rel.parts or rel.suffix in (".pyc", ".pyo")
            or rel.name in NEVER)


def package_files(base: Path) -> list[str]:
    """The package's own files under `base`, as relative POSIX paths."""
    out = []
    for name in OWNED_FILES:
        if (base / name).is_file():
            out.append(name)
    for d in OWNED_DIRS:
        root = base / d
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            rel = PurePosixPath(p.relative_to(base).as_posix())
            if p.is_file() and not p.is_symlink() and not _skip(rel):
                out.append(str(rel))
    return sorted(out)


def apply_update(new_root: Path, old_version: str) -> tuple[int, int, Path]:
    """Copy the new package over the installation. Everything it replaces or removes is backed up first; on any
    failure every change is undone. Returns (files written, stale files removed, backup folder)."""
    new_files = package_files(new_root)
    old_files = set(package_files(ROOT))
    stale = sorted(f for f in old_files - set(new_files) if PurePosixPath(f).parts[0] in OWNED_DIRS)
    backup = ROOT / "data" / "backup" / old_version
    if backup.exists():
        backup = backup.with_name(f"{old_version}-{time.strftime('%Y%m%d-%H%M%S')}")
    # 1. back up what will change
    for rel in sorted(set(new_files) & old_files) + stale:
        dst = backup / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    created, replaced, removed, tmps = [], [], [], []
    try:
        for rel in new_files:
            src, dst = new_root / rel, ROOT / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            tmp = dst.with_name(dst.name + ".update-tmp")
            tmps.append(tmp)
            shutil.copy2(src, tmp)
            existed = dst.exists()
            os.replace(tmp, dst)        # a whole-file swap: a running script never sees a half-written file
            (replaced if existed else created).append(rel)
        for rel in stale:
            os.remove(ROOT / rel)
            removed.append(rel)
    except Exception:
        # undo: put back what was replaced or removed, delete what was created
        restored = True
        for rel in replaced + removed:
            try:
                tmp = (ROOT / rel).with_name(Path(rel).name + ".update-tmp")
                shutil.copy2(backup / rel, tmp)
                os.replace(tmp, ROOT / rel)
            except OSError:
                restored = False
        if restored:   # everything is back as it was: the backup copy is not needed (kept if anything could not be put back)
            def _force(func, path, _exc):   # a read-only file (its attribute was copied with it) is removable too
                try:
                    os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
                    func(path)
                except OSError:
                    pass
            if sys.version_info >= (3, 12):
                shutil.rmtree(backup, onexc=_force)
            else:
                shutil.rmtree(backup, onerror=_force)
            for d in (backup.parent, backup.parent.parent):   # data/backup, data - only if they were made just now and are empty
                try:
                    d.rmdir()
                except OSError:
                    pass
        for rel in created:
            try:
                os.remove(ROOT / rel)
            except OSError:
                pass
        for tmp in tmps:
            try:
                tmp.unlink()
            except OSError:
                pass
        raise
    return len(new_files), len(removed), backup


# ----------------------------------------------------------------------------- main
def run() -> int:
    global LANG
    LANG = setup_helper.lang_of(str(ROOT / "settings.json"))
    print(t("up_title", ROOT), flush=True)
    try:
        repo = read_repo()
    except UpdateError as e:
        say(str(e))
        return 2
    if repo is None:
        say(t("up_no_source"))
        return 2
    try:
        local = read_local_version()
        say(t("up_current", show_version(local)))
        say(t("up_checking", repo))
        rel = latest_release(repo)
        latest = parse_version(rel.get("tag_name"))
        say(t("up_latest", show_version(latest)))
        if latest <= local:
            say(t("up_same"))
            return 2
        notes = clean_notes(rel.get("body") or "")
        if notes.strip():
            say(t("up_notes"))
            print(notes, flush=True)
        if not ask(t("up_ask", show_version(latest))):
            say(t("up_cancel"))
            return 2
        zip_asset, sums_asset = pick_assets(rel)
        with tempfile.TemporaryDirectory(prefix="voice-call-update-") as tmpd:
            tmp = Path(tmpd)
            say(t("up_downloading", sums_asset["name"]))
            sums = parse_sums(fetch(sums_asset["browser_download_url"], "application/octet-stream", MAX_JSON,
                                    sums_asset["name"]).decode("utf-8", "replace"))
            want = sums.get(zip_asset["name"])
            if not want:
                raise UpdateError(t("up_missing_asset", f"SHA256SUMS: {zip_asset['name']}"))
            say(t("up_downloading", zip_asset["name"]))
            data = fetch(zip_asset["browser_download_url"], "application/octet-stream", MAX_ZIP, zip_asset["name"])
            got = hashlib.sha256(data).hexdigest()
            if got != want:
                raise UpdateError(t("up_mismatch"))
            say(t("up_verified", got))
            zpath = tmp / "release.zip"
            zpath.write_bytes(data)
            new_root = safe_extract(zpath, tmp / "x")
            inner = parse_version((new_root / "VERSION").read_text(encoding="utf-8-sig"))
            if inner != latest:
                raise UpdateError(t("up_version_mismatch", show_version(latest), show_version(inner)))
            reason = busy_reason()
            if reason:
                say(t("up_busy", reason))
                return 3
            try:
                n, removed, backup = apply_update(new_root, show_version(local))
            except UpdateError:
                raise
            except Exception as e:  # noqa: BLE001
                say(t("up_rolled_back"))
                raise UpdateError(type(e).__name__) from None
            say(t("up_backup", backup))
            say(t("up_done", show_version(latest), n, removed))
            return 0
    except UpdateError as e:
        say(t("up_failed", e))
        return 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    sys.exit(run())
