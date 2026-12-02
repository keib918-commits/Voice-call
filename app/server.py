"""Voice call MCP server for Claude Code (Windows) - thin wrapper.

Hands-free two-way voice: Claude calls `converse(message)` -> the message is spoken, then the microphone
listens until the user stops talking, the speech is transcribed locally and returned as the tool result.

All audio logic lives in engine.py, which is reloaded when that file changes (no new session needed).
This file owns only what must survive a reload: logging, the speech-recognition model and the MCP tools.

stdout is the MCP channel - never print to it. Logs go to data\\voice-call.log in the install folder.
"""
from __future__ import annotations

import asyncio
import importlib
import logging
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import vc_settings  # noqa: E402

vc_settings.ensure_data_dir()
logging.basicConfig(
    filename=str(vc_settings.DATA_DIR / "voice-call.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    encoding="utf-8",
)
log = logging.getLogger("voice-call")

# numpy must be loaded HERE, before mcp.run() starts reading stdin. On Windows, loading numpy's native libraries
# for the first time while another thread sits in a blocking read on the stdin pipe never returns: the first
# tool call (the one that imports engine.py) hung forever, with no sound and no log line (seen 2026-12-02 in the
# first real call of an installed copy; reproduced with a plain MCP stdio client). Loaded at start, it is safe.
import numpy  # noqa: E402,F401


def _quiet() -> None:
    for name in ("httpx", "httpcore", "huggingface_hub", "faster_whisper", "mcp", "mcp.server",
                 "mcp.server.lowlevel.server", "asyncio"):
        logging.getLogger(name).setLevel(logging.ERROR)


_quiet()

# ----------------------------------------------------------------------------- engine (hot reload)
_engine = None
_engine_mtime = 0.0


def get_engine():
    global _engine, _engine_mtime
    mtime = (HERE / "engine.py").stat().st_mtime
    try:
        if _engine is None:
            _engine = importlib.import_module("engine")
            _engine_mtime = mtime
        elif mtime != _engine_mtime:
            _engine = importlib.reload(_engine)
            _engine_mtime = mtime
            log.info("engine reloaded")
    except Exception as e:  # noqa: BLE001
        log.error("engine load failed, keeping previous version: %s", e)
        if _engine is None:
            raise
    return _engine


# ----------------------------------------------------------------------------- speech recognition model
# The model is NOT loaded when the server starts. Every Claude Code session starts one of these servers; if each
# loaded its own copy, a small GPU would fill up after a few sessions and recognition would become much slower.
# engine._stt uses the shared model in phone_bridge.py when the bridge runs, and calls get_model() here only when
# the bridge cannot answer.
_model = None
_model_info = "not loaded"
_model_lock = threading.Lock()


def get_model():
    global _model, _model_info
    with _model_lock:
        if _model is not None:
            return _model
        eng = get_engine()
        t0 = time.time()
        _model_info = "loading"
        _model, _model_info = eng.load_whisper(eng.load_config())
        _quiet()
        log.info("STT ready: %s (%.1fs)", _model_info, time.time() - t0)
        return _model


def model_info() -> str:
    return _model_info


# ----------------------------------------------------------------------------- MCP
from mcp.server.fastmcp import FastMCP  # noqa: E402

mcp = FastMCP("voice-call")
_quiet()
_busy = asyncio.Lock()


@mcp.tool()
async def converse(message: str = "", wait_for_response: bool = True, listen_timeout_s: int = 0) -> str:
    """Speak `message` to the user through the speakers, then listen on the microphone and return what the
    user said (transcribed text). Use this for every spoken turn of a voice call.

    - message: what to say, in plain spoken Korean. No markdown, no file paths, no code. Keep it short.
      Empty string = say nothing and just listen.
    - wait_for_response: False = speak only (for "one moment" notices before long work), do not listen.
    - listen_timeout_s: seconds to wait for the user to start talking (0 = default).

    Returns the user's words, or "[무응답]" when nobody spoke before the timeout.
    """
    async with _busy:
        return await get_engine().converse(get_model, model_info, message, wait_for_response, listen_timeout_s)


@mcp.tool()
async def voice_status() -> str:
    """Report whether the microphone, the speaker, the speech recognizer and the voice are ready."""
    return get_engine().status(model_info)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        # usage: python server.py selftest "문장"  -> speaks it, then loads the recognizer and prints which one
        asyncio.run(get_engine().speak(sys.argv[2] if len(sys.argv) > 2 else "음성 통화 시험입니다."))
        get_model()
        print(_model_info)
    else:
        mcp.run()
