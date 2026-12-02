"""Everything that depends on the operating system, in one place.

Windows is the default and the only system this tool has been run on. macOS and Linux are prepared (same program,
sounddevice for audio, tkinter for the call window) but were never run - see docs/en/macos-linux.md.

Rules: no Windows-only module (winreg, winsound, msvcrt) and no ctypes.windll is touched at import time or on a
non-Windows path; every such use sits inside a function behind IS_WIN.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")
NAME = "windows" if IS_WIN else "macos" if IS_MAC else "linux" if IS_LINUX else sys.platform

CREATE_NO_WINDOW = 0x08000000


# ----------------------------------------------------------------------------- processes
def no_window_flags() -> int:
    """creationflags for a child process that must not open a console window (Windows only)."""
    return CREATE_NO_WINDOW if IS_WIN else 0


def popen_detached_kwargs() -> dict:
    """Keyword arguments for subprocess.Popen so a started window outlives the command that started it."""
    if IS_WIN:
        return {"creationflags": 0x00000008 | 0x00000200}   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    return {"start_new_session": True}


def pid_alive(pid) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if IS_WIN:
        import ctypes

        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True        # it exists but belongs to someone else
    except OSError:
        return False
    return True


def terminate(pid) -> None:
    try:
        pid = int(pid)
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=CREATE_NO_WINDOW,
                           timeout=10)
        else:
            import signal

            os.kill(pid, signal.SIGTERM)
    except Exception:  # noqa: BLE001
        pass


# ----------------------------------------------------------------------------- paths
def venv_python(venv: Path, windowless: bool = False) -> Path:
    """The Python of the tool's own environment (pythonw on Windows when no console window is wanted)."""
    if IS_WIN:
        return venv / "Scripts" / ("pythonw.exe" if windowless else "python.exe")
    return venv / "bin" / "python"


def claude_dir() -> Path:
    """Claude Code's per-user folder (skills live in <this>/skills)."""
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude"))


def find_claude(own: str = "") -> str | None:
    """Where Claude Code is: the user's own setting, then PATH, then the usual per-user install places."""
    if own and Path(own).exists():
        return own
    home = Path.home()
    if IS_WIN:
        for name in ("claude.exe", "claude"):
            found = shutil.which(name)
            if found and Path(found).suffix.lower() in (".exe", ".cmd", ".bat"):
                return found
        places = [home / ".local" / "bin" / "claude.exe",
                  home / "AppData" / "Local" / "Microsoft" / "WinGet" / "Links" / "claude.exe",
                  Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming"))) / "npm" / "claude.cmd"]
    else:
        found = shutil.which("claude")
        if found:
            return found
        places = [home / ".local" / "bin" / "claude", home / ".claude" / "local" / "claude",
                  home / ".npm-global" / "bin" / "claude", Path("/opt/homebrew/bin/claude"), Path("/usr/local/bin/claude")]
    for p in places:
        if p.exists():
            return str(p)
    return None


def ui_fonts() -> tuple:
    """Font families for the call window, best first (tkinter picks the first one installed)."""
    if IS_WIN:
        return ("Pretendard", "맑은 고딕", "Malgun Gothic", "Segoe UI")
    if IS_MAC:
        return ("Pretendard", "Apple SD Gothic Neo", "Helvetica Neue")
    return ("Pretendard", "Noto Sans CJK KR", "Noto Sans KR", "NanumGothic", "DejaVu Sans")


# ----------------------------------------------------------------------------- audio output
def play_pcm(pcm, rate: int) -> None:
    """Play one finished sentence (float32 mono) and return when it has played. Windows: the system wave player
    (winsound), which buffers better on Bluetooth speakers than PortAudio. Elsewhere: sounddevice (PortAudio)."""
    if IS_WIN:
        import tempfile
        import uuid
        import wave
        import winsound

        import numpy as np

        path = Path(tempfile.gettempdir()) / f"voice-call-{uuid.uuid4().hex}.wav"
        try:
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes((np.clip(pcm, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
            winsound.PlaySound(str(path), winsound.SND_FILENAME)
        finally:
            path.unlink(missing_ok=True)
        return
    import sounddevice as sd

    sd.play(pcm, rate, blocking=True)


# ----------------------------------------------------------------------------- speaker watch (Windows only)
_MM_RENDER = r"SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"
_SPK_IGNORE = ("NVIDIA", "Display Audio", "High Definition Audio Device", "Nahimic", "Hands-Free")
_NAME_PROP = "{b3f8fa53-0004-438e-9003-51a46e139bfc},6"     # the device name in an endpoint's Properties key
SPEAKER_WATCH_SUPPORTED = IS_WIN


def is_ignored_output(name: str) -> bool:
    """A playback device that is not a speaker for this purpose: monitors (graphics-card / display audio) and the
    other outputs in _SPK_IGNORE."""
    low = (name or "").lower()
    return any(x.lower() in low for x in _SPK_IGNORE)


def default_output_name(log=None) -> str:
    """The name of the playback device Windows would use right now ("" on other systems and on any error).

    Asked from Core Audio inside this process (ctypes, about 10 ms), the name then read from the registry (read
    only). Deliberately no helper process (PowerShell or similar): one started from the MCP server hung for its
    whole timeout, so audio queries stay in-process."""
    if not IS_WIN:
        return ""
    try:
        import ctypes
        import winreg
        from ctypes import wintypes

        ole = ctypes.windll.ole32

        class GUID(ctypes.Structure):
            _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

        def guid(text: str):
            g = GUID()
            ole.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(g))
            return g

        eid = ""
        hr0 = ole.CoInitializeEx(None, 0)
        try:
            enum = ctypes.c_void_p()
            # CLSID_MMDeviceEnumerator, CLSCTX_ALL, IID_IMMDeviceEnumerator
            if ole.CoCreateInstance(ctypes.byref(guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")), None, 23,
                                    ctypes.byref(guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")),
                                    ctypes.byref(enum)) == 0 and enum:
                vt = ctypes.cast(ctypes.cast(enum, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
                release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
                dev = ctypes.c_void_p()
                # IMMDeviceEnumerator::GetDefaultAudioEndpoint(eRender, eConsole, &device)
                get_default = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                                 ctypes.POINTER(ctypes.c_void_p))(vt[4])
                try:
                    if get_default(enum, 0, 0, ctypes.byref(dev)) == 0 and dev:
                        dvt = ctypes.cast(ctypes.cast(dev, ctypes.POINTER(ctypes.c_void_p))[0],
                                          ctypes.POINTER(ctypes.c_void_p))
                        pid = ctypes.c_wchar_p()
                        # IMMDevice::GetId(&id)
                        get_id = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_wchar_p))(dvt[5])
                        try:
                            if get_id(dev, ctypes.byref(pid)) == 0:
                                eid = pid.value or ""
                                ole.CoTaskMemFree(pid)
                        finally:
                            release(dvt[2])(dev)
                finally:
                    release(vt[2])(enum)
        finally:
            if hr0 in (0, 1):      # S_OK / S_FALSE: this call initialised COM on this thread
                ole.CoUninitialize()
        if not eid:
            return ""
        key = eid.split("}.")[-1] if "}." in eid else eid     # "{0.0.0.00000000}.{guid}" -> the registry key "{guid}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _MM_RENDER + "\\" + key + r"\Properties", 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return str(winreg.QueryValueEx(k, _NAME_PROP)[0])
    except Exception as e:  # noqa: BLE001
        if log is not None:
            log.warning("default output check: %s", e)
        return ""


def render_endpoints(log=None) -> dict:
    """Playback endpoints connected right now: {endpoint id: device name}; monitors are left out. Windows reads
    them from the registry (read only). On other systems this returns {} and the speaker watch does nothing."""
    if not IS_WIN:
        return {}
    import winreg

    out = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _MM_RENDER, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as root:
            i = 0
            while True:
                try:
                    eid = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                try:
                    with winreg.OpenKey(root, eid) as k:
                        if winreg.QueryValueEx(k, "DeviceState")[0] & 0xF != 1:
                            continue
                    with winreg.OpenKey(root, eid + r"\Properties") as p:
                        name = str(winreg.QueryValueEx(p, _NAME_PROP)[0])
                except OSError:
                    continue
                if not is_ignored_output(name):
                    out[eid] = name
    except OSError as e:
        if log is not None:
            log.warning("speaker check: %s", e)
    return out


# ----------------------------------------------------------------------------- GPU libraries
def cuda_libraries_visible(names: tuple = ()) -> bool:
    """True when a CUDA BLAS library (the first thing ctranslate2 needs on a GPU) can be found: loadable by name
    (the pip wheels after add_nvidia_dll_dirs, or a system install), or present in a PATH folder on Windows.
    Any CUDA major version counts - this only answers "is CUDA installed at all", the real load is still tried."""
    import ctypes

    if not names:
        if IS_WIN:
            names = ("cublas64_12.dll", "cublas64_13.dll", "cublas64_11.dll")
        elif IS_LINUX:
            names = ("libcublas.so.12", "libcublas.so.13", "libcublas.so.11")
        else:
            return False
    for n in names:
        try:
            (ctypes.WinDLL if IS_WIN else ctypes.CDLL)(n)
            return True
        except OSError:
            pass
    if IS_WIN:
        for d in os.environ.get("PATH", "").split(os.pathsep):
            if d and any(os.path.isfile(os.path.join(d, n)) for n in names):
                return True
    return False


def add_nvidia_dll_dirs() -> None:
    """Windows: make the CUDA libraries from the pip wheels (nvidia-cublas-cu12, nvidia-cudnn-cu12) findable.
    Linux: the same wheels are preloaded by full path (RTLD_GLOBAL), so ctranslate2's later dlopen("libcublas.so.12")
    finds them without LD_LIBRARY_PATH; macOS has no CUDA."""
    if IS_LINUX:
        import ctypes
        import glob

        for base in sys.path:
            for pat in ("nvidia/cublas/lib/libcublasLt.so.*", "nvidia/cublas/lib/libcublas.so.*",
                        "nvidia/cudnn/lib/libcudnn.so.*"):
                for f in sorted(glob.glob(os.path.join(base, pat))):
                    try:
                        ctypes.CDLL(f, mode=ctypes.RTLD_GLOBAL)
                    except OSError:
                        pass
        return
    if not IS_WIN:
        return
    for base in sys.path:
        nv = Path(base) / "nvidia"
        if not nv.is_dir():
            continue
        for sub in nv.iterdir():
            b = sub / "bin"
            if b.is_dir():
                try:
                    os.add_dll_directory(str(b))
                except OSError:
                    pass
                if str(b) not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = str(b) + os.pathsep + os.environ.get("PATH", "")


# ----------------------------------------------------------------------------- window decoration
def dark_title_bar(tk_root) -> None:
    """Dark title bar for the call window (Windows 10/11); nothing elsewhere."""
    if not IS_WIN:
        return
    try:
        import ctypes

        tk_root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(tk_root.winfo_id())
        for attr in (20, 19):   # DWMWA_USE_IMMERSIVE_DARK_MODE (new and old id)
            v = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:  # noqa: BLE001
        pass
