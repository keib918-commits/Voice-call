"""Phone bridge for the voice-call server.

Lets a voice call use the user's PHONE as microphone and speaker instead of the PC's sound devices.

  phone browser  <--WebSocket over Tailscale HTTPS-->  this bridge (127.0.0.1:<bridge_port>)  <--local HTTP-->  engine.py

  * The phone opens the call page (phone_call.html) and keeps one WebSocket open. It plays the audio it is
    sent and streams 16 kHz mono int16 microphone audio while it is told to listen.
  * engine.py (inside any Claude Code session's voice-call MCP server) asks this bridge to play a sentence
    or to record one utterance. The voice stays in engine.py; this file moves audio, finds the end of an
    utterance (webrtcvad, same rule as engine.listen) and holds ONE shared speech-recognition model for every
    session on the PC.
  * When the phone presses 통화 시작, the bridge starts a headless Claude Code session in the chosen project
    (own_session.py, the user's subscription login) whose first message starts the background voice agent.
  * A call belongs to the phone only when the phone ARMED it (pressed 통화 시작) and a session then CLAIMS
    it. A PC call that is already running never claims the phone, so the two kinds of call do not collide.

Security:
  * binds to 127.0.0.1 only. The only way in from outside is Tailscale Serve (tailnet-only HTTPS), which adds a
    Tailscale-User-Login header. settings.json phone_allowed_logins can limit which tailnet logins may use it.
  * every request must name an allowed host (127.0.0.1, localhost, a *.ts.net name, or phone_extra_hosts), and the
    phone WebSocket must come from such an origin - so a web page open in a browser on this PC cannot drive it.
  * /api/* is for engine.py on this PC: it needs the token in data\\bridge_token.txt and is refused when the
    request came through Tailscale Serve.

Run: pythonw phone_bridge.py     Log: data\\voice-call-bridge.log
"""
from __future__ import annotations

import asyncio
import collections
import io
import json
import logging
import secrets
import sys
import time
import wave
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import webrtcvad  # noqa: E402
from aiohttp import WSMsgType, web  # noqa: E402

import own_session  # noqa: E402
import vc_platform  # noqa: E402
import vc_settings  # noqa: E402

SR = 16000
FRAME_MS = 30
FRAME_BYTES = SR * FRAME_MS // 1000 * 2
ARM_SECONDS = 300          # how long an armed phone waits for a session to claim it
OWNER_IDLE_SECONDS = 1800  # a claimed call with no activity for this long is dropped

vc_settings.ensure_data_dir()
logging.basicConfig(filename=str(vc_settings.DATA_DIR / "voice-call-bridge.log"), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
log = logging.getLogger("bridge")
logging.getLogger("aiohttp.access").setLevel(logging.WARNING)

TOKEN_FILE = vc_settings.TOKEN_FILE
if not TOKEN_FILE.exists():
    TOKEN_FILE.write_text(secrets.token_urlsafe(32), encoding="utf-8")
TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()


def cfg() -> dict:
    return vc_settings.load()


class State:
    ws: web.WebSocketResponse | None = None
    armed_until = 0.0
    owner_pid: int | None = None
    owner_ts = 0.0
    hangup = False
    listening = False
    frames: asyncio.Queue | None = None
    remainder = bytearray()
    play_seq = 0
    played: dict = {}
    lines: collections.deque = collections.deque(maxlen=160)   # spoken lines and the main session's written work
    busy: asyncio.Lock | None = None
    own: list = []                    # sessions started by the bridge (own_session.py), newest last
    # fast connect: the bridge greets and records the first sentence while the session starts
    call_dir: Path | None = None      # this call's folder; the bridge writes transcript.md there
    early_task: asyncio.Task | None = None
    greeting = ""                     # the greeting the bridge played for this call
    skip_first_play = False           # the agent's opening line was already played by the bridge
    skip_first_text = False


S = State()


def _pid_alive(pid: int) -> bool:
    return vc_platform.pid_alive(pid)


def _owner_valid() -> bool:
    if S.owner_pid is None:
        return False
    if time.time() - S.owner_ts > OWNER_IDLE_SECONDS or not _pid_alive(S.owner_pid):
        log.info("owner %s dropped (idle or gone)", S.owner_pid)
        S.owner_pid = None
        return False
    return True


async def _send(obj: dict) -> bool:
    ws = S.ws
    if ws is None or ws.closed:
        return False
    try:
        await ws.send_str(json.dumps(obj, ensure_ascii=False))
        return True
    except Exception as e:  # noqa: BLE001
        log.warning("send failed: %s", e)
        return False


async def _wait_phone(seconds: float) -> bool:
    """Wait for the phone to be connected (it reconnects by itself after a network change)."""
    until = time.time() + seconds
    while time.time() < until:
        if S.ws is not None and not S.ws.closed:
            return True
        await asyncio.sleep(0.25)
    return False


# ----------------------------------------------------------------------------- who may connect
def _host_ok(host: str) -> bool:
    """127.0.0.1 / localhost / ::1, any Tailscale name (*.ts.net), or a host listed in phone_extra_hosts."""
    h = (host or "").strip().lower()
    if h.startswith("["):
        h = h[1:].split("]")[0]
    else:
        h = h.rsplit(":", 1)[0] if h.count(":") == 1 else h
    if h in ("127.0.0.1", "localhost", "::1") or h.endswith(".ts.net"):
        return True
    return h in [str(x).strip().lower() for x in cfg().get("phone_extra_hosts", []) if str(x).strip()]


def _login_ok(req: web.Request) -> bool:
    login = req.headers.get("Tailscale-User-Login")
    if login is None:
        return True                     # not through Tailscale Serve: a request from this PC itself
    allowed = [str(x).strip().lower() for x in cfg().get("phone_allowed_logins", []) if str(x).strip()]
    return not allowed or login.strip().lower() in allowed


@web.middleware
async def guard(req: web.Request, handler):
    if not _host_ok(req.host):
        log.warning("refused request for host %r", req.host)
        return web.Response(status=403, text="forbidden")
    if not req.path.startswith("/api/") and not _login_ok(req):
        log.warning("refused tailnet login %r", req.headers.get("Tailscale-User-Login"))
        return web.Response(status=403, text="this login may not use the call page")
    return await handler(req)


def _origin_ok(req: web.Request) -> bool:
    origin = req.headers.get("Origin")
    if not origin:
        return False
    return _host_ok(urlsplit(origin).netloc)


# ----------------------------------------------------------------------------- phone side
def _page_settings() -> dict:
    c = cfg()
    # the page heading, the browser title and the home-screen app name are the assistant's name alone;
    # lang picks the page's string table (ko / en)
    return {"lang": c["language"], "assistant": c["assistant_name"], "user": c["user_title"],
            "wake": c["wake_words"][0], "title": c["assistant_name"]}


async def page(_req: web.Request) -> web.Response:
    html = (HERE / "phone_call.html").read_text(encoding="utf-8")
    data = json.dumps(_page_settings(), ensure_ascii=False).replace("<", "\\u003c")
    html = html.replace("/*__VC_PAGE_SETTINGS__*/null", data)
    return web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-store"})


async def manifest(_req: web.Request) -> web.Response:
    """Web app manifest, so the page can sit on the phone's home screen as its own icon."""
    ps = _page_settings()
    title = ps["title"]
    return web.json_response({
        "name": title, "short_name": title, "lang": ps["lang"], "start_url": "/", "scope": "/", "display": "standalone",
        "background_color": "#0e0e10", "theme_color": "#0e0e10",   # the page black: no coloured system bars
        "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
                  {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    })


async def save_settings(req: web.Request) -> web.Response:
    """The phone page's settings view: language, assistant name, form of address - and nothing else (no keys, no
    paths, no permissions). Protected like the page (host check and tailnet login list in `guard`), and in addition
    the request must come from the call page itself (allowed Origin), and no call may be on."""
    if not _origin_ok(req):
        log.warning("settings: refused origin %r", req.headers.get("Origin"))
        return web.json_response({"ok": False, "error": "forbidden"}, status=403)
    if _owner_valid() or time.time() < S.armed_until or vc_settings.pc_call_active():
        return web.json_response({"ok": False, "error": "in_call"}, status=409)
    if req.content_length is not None and req.content_length > 4096:
        return web.json_response({"ok": False, "error": "bad_request"}, status=400)
    try:
        data = await req.json()
    except Exception:  # noqa: BLE001
        return web.json_response({"ok": False, "error": "bad_request"}, status=400)
    values, err = vc_settings.validate_phone_settings(data)
    if err:
        return web.json_response({"ok": False, "error": err}, status=400)
    try:
        await asyncio.to_thread(vc_settings.write_phone_settings, values)
    except Exception as e:  # noqa: BLE001
        log.error("settings: write failed: %s", e)
        return web.json_response({"ok": False, "error": "write_failed"}, status=500)
    log.info("settings changed from the phone page (language %s)", values["language"])
    return web.json_response({"ok": True})


async def icon(req: web.Request) -> web.StreamResponse:
    name = "icon-512.png" if "512" in req.path else "icon-192.png"
    return web.FileResponse(HERE / name)


async def projects(_req: web.Request) -> web.Response:
    data = vc_settings.projects()
    listed = await asyncio.to_thread(vc_settings.project_list, data)
    return web.json_response({"projects": [p["name"] for p in listed], "models": data.get("models", [])},
                             headers={"Cache-Control": "no-store"})


# ----------------------------------------------------------------------------- call history for the phone page
# Nothing new is stored: every call (PC or phone) already has its folder under data\calls\<project>\<stamp>\ with
# transcript.md (and session.md when the bridge started the session). These two routes only read them.
def _hist_name_ok(s: str) -> bool:
    return bool(s) and not s.startswith((".", "_")) and all(ch.isalnum() or ch in "._-" for ch in s)


def _hist_lines(path: Path) -> list[dict]:
    out = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace").lstrip("﻿")
    except Exception:  # noqa: BLE001
        return out
    c = cfg()
    user_p, ai_p = c["user_title"] + ":", c["assistant_name"] + ":"
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("(무응답"):
            continue
        if ln.startswith(user_p):
            out.append({"who": "user", "text": ln[len(user_p):].strip()})
        elif ln.startswith(ai_p):
            out.append({"who": "ai", "text": ln[len(ai_p):].strip()})
        else:
            out.append({"who": "note", "text": ln})
    return out


def _hist_list() -> list[dict]:
    rows = []
    base = vc_settings.CALLS_DIR
    if not base.exists():
        return rows
    for proj in base.iterdir():
        if not proj.is_dir() or not _hist_name_ok(proj.name):
            continue
        for d in proj.iterdir():
            t = d / "transcript.md"
            if not d.is_dir() or not _hist_name_ok(d.name) or not t.exists():
                continue
            lines = _hist_lines(t)
            if not lines:
                continue
            first = next((x["text"] for x in lines if x["who"] == "user"), lines[0]["text"])
            rows.append({"project": proj.name, "id": d.name, "lines": len(lines), "preview": first[:90],
                         "phone": (d / "session.md").exists(), "ended": int(t.stat().st_mtime)})
    rows.sort(key=lambda r: r["id"], reverse=True)   # the folder name is the start time
    return rows[:200]


async def history(_req: web.Request) -> web.Response:
    return web.json_response({"calls": await asyncio.to_thread(_hist_list)}, headers={"Cache-Control": "no-store"})


async def history_item(req: web.Request) -> web.Response:
    p, i = req.query.get("p", ""), req.query.get("id", "")
    if not (_hist_name_ok(p) and _hist_name_ok(i)):
        return web.json_response({"ok": False}, status=400)
    d = vc_settings.CALLS_DIR / p / i
    if not (d / "transcript.md").exists():
        return web.json_response({"ok": False}, status=404)
    lines = await asyncio.to_thread(_hist_lines, d / "transcript.md")
    work = ""
    try:
        if (d / "session.md").exists():   # what the main session wrote (phone calls)
            work = (d / "session.md").read_text(encoding="utf-8", errors="replace")[:20000]
    except Exception:  # noqa: BLE001
        pass
    return web.json_response({"ok": True, "lines": lines, "work": work}, headers={"Cache-Control": "no-store"})


# ----------------------------------------------------------------------------- starting the call's session
def _prepare_call(project_name: str, path: str) -> Path:
    """Make the call folder with everything the call needs, so the session spends no turns on preparation:
    transcript.md (the bridge appends to it), brief.md and agent.md (the voice agent's complete rules)."""
    c = cfg()
    call_dir = vc_settings.CALLS_DIR / vc_settings.safe_name(Path(path).name or project_name) / time.strftime("%Y-%m-%d_%H%M%S")
    call_dir.mkdir(parents=True, exist_ok=True)
    (call_dir / "transcript.md").write_text("", encoding="utf-8")
    (call_dir / "brief.md").write_text(
        f"# Call brief - phone call, {time.strftime('%Y-%m-%d %H:%M')}\n\n"
        f"Project: {project_name} (`{path}`). Started from the user's phone: a new Claude Code session started by the "
        "phone bridge, no earlier conversation, nothing on any screen except the phone's call page.\n"
        "The voice agent's rules are in agent.md in this folder. The bridge records transcript.md and session.md "
        "(what the main session wrote).\n",
        encoding="utf-8")
    tpl = (HERE / "phone_agent_template.md").read_text(encoding="utf-8")
    (call_dir / "agent.md").write_text(vc_settings.fill_template(tpl, c, {"project": project_name, "path": path}),
                                       encoding="utf-8")
    return call_dir


def _first_message(call_dir: Path) -> str:
    c = cfg()
    skill = Path.home() / ".claude" / "skills" / "call" / "SKILL.md"
    return (
        "/call phone call - fast connect\n"
        f"The user ({c['user_title']}) called from their phone, away from the PC. The phone has already played the "
        "greeting, so every second counts.\n"
        "Do not read the skill or any other file first and do not make a call folder, brief or transcript window "
        "(all of that is ready). As your VERY FIRST action call the Agent tool once:\n"
        "- subagent_type: general-purpose / model: sonnet / run_in_background: true\n"
        "- description: Phone call agent\n"
        f"- prompt (exactly): Phone call agent. Your complete rules are in \"{call_dir / 'agent.md'}\". "
        "In your FIRST turn make these two tool calls in parallel: (a) ToolSearch with query "
        "\"select:mcp__voice-call__converse\" (b) Read that file. Then at once call "
        f"mcp__voice-call__converse(message=\"{c['greeting']}\") and follow the file.\n"
        "Then end your turn with the one line \"call connected\" (the agent holds the line).\n"
        "When the agent returns (HANDOFF / CALL_ENDED / ERROR), read "
        f"{skill} and handle it by its main-session steps and its 'Phone call' section. If it is a HANDOFF, "
        "first SendMessage the same agent to say "
        f"\"{c['handoff_phrase']}\" and to keep listening, then read the skill.\n"
        f"Call folder: {call_dir} (brief.md, transcript.md, agent.md - the transcript is written automatically).\n"
        "This session was started by the phone bridge (headless Claude Code, nobody at the PC). The user reads what "
        "you write on the phone's call page under the spoken lines - a narrow screen, so short lines and lists, no "
        "tables. There is nobody to approve a permission prompt: if something is blocked, find another way or note "
        "it as waiting for the user, and go on. After the call ends and your last turn is done this session closes "
        "by itself (the conversation stays in this project's conversation list)."
    )


def _resolve(project_name: str, model: str) -> tuple[str | None, list[str]]:
    data = vc_settings.projects()
    path = next((p.get("path") for p in vc_settings.project_list(data) if p.get("name") == project_name), None)
    if model not in [m.get("slug") for m in data.get("models", [])]:
        path = None
    if path and not Path(path).is_dir():
        log.warning("project folder not found: %s", path)
        path = None
    return path, [str(a) for a in data.get("own_args", [])]


async def _add_work(sess, kind: str, text: str) -> None:
    """What the call's main session wrote: show it on the phone, under the spoken lines."""
    if S.own and sess is not S.own[-1] and sess.tag:
        text = f"[{sess.tag}] {text}"     # a session of an earlier call that is still finishing its work
    line = {"who": "work" if kind == "text" else "tool", "text": text[:6000]}
    S.lines.append(line)
    await _send({"type": "text", **line})


async def _start_own(project_name: str, model: str) -> str:
    """Start the call's main session: a headless Claude Code process that this bridge keeps alive."""
    path, extra_args = _resolve(project_name, model)
    if path is None:
        return vc_settings.text(cfg(), "project_not_found")
    for old in S.own:
        old.call_released()               # an earlier call's session finishes its turn and closes by itself
    S.own[:] = [s for s in S.own if s.alive()]
    S.call_dir = _prepare_call(project_name, path)
    sess = own_session.OwnSession(_add_work, log, lambda: time.time() < S.armed_until or _owner_valid(),
                                  tag=project_name)
    err = await sess.start(path, model, _first_message(S.call_dir), vc_settings.text(cfg(), "session_name", when=time.strftime("%m-%d %H:%M")),
                           extra_args, S.call_dir / "session.md", str(cfg().get("phone_permission_mode") or "auto"))
    if not err:
        S.own.append(sess)
    return err


async def phone_ws(req: web.Request) -> web.WebSocketResponse:
    if not _origin_ok(req):
        log.warning("refused WebSocket from origin %r", req.headers.get("Origin"))
        return web.Response(status=403, text="forbidden")
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=4 * 1024 * 1024)
    await ws.prepare(req)
    old = S.ws
    S.ws = ws
    if old is not None and not old.closed:
        try:  # the newest page wins; the older one is told so, and does not reconnect (two tabs would fight)
            await old.send_str(json.dumps({"type": "replaced"}))
        except Exception:  # noqa: BLE001
            pass
        await old.close()
    log.info("phone connected (%s)", "tailnet" if req.headers.get("Tailscale-User-Login") else "local")
    await _send({"type": "hello", "in_call": _owner_valid(), "armed": time.time() < S.armed_until,
                 "listening": S.listening, "lines": list(S.lines)})
    try:
        async for msg in ws:
            if msg.type == WSMsgType.BINARY:
                if S.listening and S.frames is not None:
                    S.remainder.extend(msg.data)
                    while len(S.remainder) >= FRAME_BYTES:
                        S.frames.put_nowait(bytes(S.remainder[:FRAME_BYTES]))
                        del S.remainder[:FRAME_BYTES]
            elif msg.type == WSMsgType.TEXT:
                try:
                    m = json.loads(msg.data)
                except Exception:  # noqa: BLE001
                    continue
                t = m.get("type")
                if t == "played":
                    fut = S.played.pop(m.get("id"), None)
                    if fut is not None and not fut.done():
                        fut.set_result(True)
                elif t == "start":
                    if _owner_valid():
                        await _send({"type": "status", "text": vc_settings.text(cfg(), "already_in_call")})
                        continue
                    S.hangup = False
                    S.lines.clear()
                    S.skip_first_play = S.skip_first_text = False
                    if S.early_task is not None:
                        S.early_task.cancel()
                    S.armed_until = time.time() + ARM_SECONDS
                    asyncio.get_running_loop().run_in_executor(None, _get_model)  # have the recognizer ready
                    await _send({"type": "status", "text": vc_settings.text(cfg(), "connecting")})

                    async def _launch(project: str, model: str) -> None:
                        err = await _start_own(project, model)
                        if err:
                            S.armed_until = 0.0
                            if S.early_task is not None:
                                S.early_task.cancel()
                                S.early_task = None
                            await _send({"type": "failed", "text": err})

                    # the session starts in the background; meanwhile the phone is greeted and listened to
                    asyncio.create_task(_launch(str(m.get("project")), str(m.get("model"))))
                    S.early_task = asyncio.create_task(_early_open())
                elif t == "hangup":
                    if _owner_valid() or time.time() < S.armed_until:
                        # also while the session is still starting: its voice agent then hears the hang-up text on
                        # its first turn and closes properly
                        S.hangup = True
                        await _send({"type": "status", "text": vc_settings.text(cfg(), "hanging_up")})
                    else:
                        await _send({"type": "ended"})
    finally:
        if S.ws is ws:
            S.ws = None
        log.info("phone disconnected")
    return ws


# ----------------------------------------------------------------------------- engine side (loopback only)
def _local(req: web.Request) -> bool:
    return req.headers.get("X-Bridge-Token") == TOKEN and "Tailscale-User-Login" not in req.headers


def _deny() -> web.Response:
    return web.json_response({"ok": False, "error": "forbidden"}, status=403)


async def api_status(req: web.Request) -> web.Response:
    if not _local(req):
        return _deny()
    return web.json_response({"ok": True, "phone": S.ws is not None and not S.ws.closed,
                              "armed": time.time() < S.armed_until,
                              "owner_pid": S.owner_pid if _owner_valid() else None, "stt": _model_info})


async def api_claim(req: web.Request) -> web.Response:
    if not _local(req):
        return _deny()
    pid = int((await req.json()).get("pid", 0))
    if _owner_valid():
        ok = S.owner_pid == pid
    else:
        ok = time.time() < S.armed_until and S.ws is not None and not S.ws.closed
        if ok:
            S.owner_pid = pid
            S.armed_until = 0.0
            log.info("call claimed by pid %s", pid)
            await _send({"type": "connected"})
    if ok:
        S.owner_ts = time.time()
    return web.json_response({"ok": ok})


async def api_release(req: web.Request) -> web.Response:
    if not _local(req):
        return _deny()
    pid = int((await req.json()).get("pid", 0))
    if S.owner_pid == pid:
        S.owner_pid = None
        S.armed_until = 0.0
        S.hangup = False
        S.skip_first_play = S.skip_first_text = False
        log.info("call released by pid %s", pid)
        for s in S.own:
            s.call_released()             # its main session writes the closing note, then closes by itself
        await _send({"type": "ended"})
    return web.json_response({"ok": True})


async def _add_line(who: str, text: str) -> None:
    """Show a line on the phone and, for a call the bridge prepared, append it to that call's transcript.md."""
    line = {"who": who, "text": text[:2000]}
    S.lines.append(line)
    await _send({"type": "text", **line})
    if S.call_dir is not None:
        c = cfg()
        try:
            with open(S.call_dir / "transcript.md", "a", encoding="utf-8") as f:
                name = c["user_title"] if who == "user" else c["assistant_name"]
                f.write(f"{name}: " + text.replace("\n", " ") + "\n")
        except Exception as e:  # noqa: BLE001
            log.warning("transcript: %s", e)


async def api_text(req: web.Request) -> web.Response:
    if not _local(req):
        return _deny()
    m = await req.json()
    who, text = m.get("who", "ai"), str(m.get("text", ""))
    who = "user" if who == "user" else "ai"
    if who == "ai" and S.skip_first_text:
        S.skip_first_text = False
        if text.strip() == S.greeting.strip():   # already shown when the bridge greeted
            return web.json_response({"ok": True})
        S.skip_first_play = False      # the agent opened with something else: that must be heard
    await _add_line(who, text)
    return web.json_response({"ok": True})


async def _phone_play(data: bytes) -> bool:
    """Play one WAV on the phone and wait until it has finished."""
    try:
        with wave.open(io.BytesIO(data)) as w:
            seconds = w.getnframes() / float(w.getframerate())
    except Exception:  # noqa: BLE001
        seconds = 10.0
    async with S.busy:
        if not await _wait_phone(20):
            return False
        S.play_seq += 1
        pid = S.play_seq
        fut = asyncio.get_running_loop().create_future()
        S.played[pid] = fut
        try:
            await S.ws.send_str(json.dumps({"type": "play", "id": pid}))
            await S.ws.send_bytes(data)
            await asyncio.wait_for(fut, timeout=seconds + 8)
            return True
        except Exception as e:  # noqa: BLE001
            S.played.pop(pid, None)
            log.warning("play %d failed: %s", pid, e)
            return False


async def api_play(req: web.Request) -> web.Response:
    """Body = one WAV file. Returns when the phone has finished playing it."""
    if not _local(req):
        return _deny()
    data = await req.read()
    S.owner_ts = time.time()
    if S.skip_first_play:   # the agent's opening line: the bridge played it when the call was placed
        S.skip_first_play = False
        return web.json_response({"ok": True, "skipped": True})
    if await _phone_play(data):
        return web.json_response({"ok": True})
    return web.json_response({"ok": False, "error": "play failed"}, status=504)


HUNG = "hangup"


async def _phone_record(p: dict):
    """Record one utterance from the phone: bytes (int16 16 kHz PCM), None on timeout, HUNG on 끊기."""
    timeout_s = float(p.get("timeout_s", 45))
    discard = max(2, int(p.get("discard_ms", 0)) // FRAME_MS)
    silence_frames = max(1, int(p.get("silence_ms", 900)) // FRAME_MS)
    min_speech_frames = max(1, int(p.get("min_speech_ms", 200)) // FRAME_MS)
    max_frames = int(float(p.get("max_utterance_s", 120)) * 1000 / FRAME_MS)
    vad = webrtcvad.Vad(int(p.get("vad", 2)))
    async with S.busy:
        if S.hangup:
            return HUNG
        if not await _wait_phone(min(20.0, timeout_s)):
            return None
        S.frames = asyncio.Queue()
        S.remainder.clear()
        S.listening = True
        await _send({"type": "listen", "on": True})
        pre: collections.deque = collections.deque(maxlen=20)
        voiced: list[bytes] = []
        started = False
        speech_run = silent_run = seen = 0
        t0 = time.time()
        try:
            while True:
                if S.hangup:
                    return HUNG
                try:
                    frame = await asyncio.wait_for(S.frames.get(), timeout=0.5)
                except asyncio.TimeoutError:
                    if not started and time.time() - t0 > timeout_s:
                        return None
                    if started and (S.ws is None or S.ws.closed):
                        break  # the line dropped mid-sentence: use what was heard
                    continue
                seen += 1
                if seen <= discard:
                    continue
                is_speech = vad.is_speech(frame, SR)
                if not started:
                    pre.append(frame)
                    speech_run = speech_run + 1 if is_speech else 0
                    if speech_run >= min_speech_frames:
                        started = True
                        voiced.extend(pre)
                        silent_run = 0
                        await _send({"type": "hearing"})
                    elif time.time() - t0 > timeout_s:
                        return None
                else:
                    voiced.append(frame)
                    silent_run = 0 if is_speech else silent_run + 1
                    if silent_run >= silence_frames or len(voiced) >= max_frames:
                        break
            return b"".join(voiced)
        finally:
            S.listening = False
            S.owner_ts = time.time()
            await _send({"type": "listen", "on": False})


async def api_listen(req: web.Request) -> web.Response:
    """Record one utterance from the phone. 200 + raw int16 16 kHz PCM, 204 on timeout,
    200 with X-Result: hangup when the user pressed 끊기."""
    if not _local(req):
        return _deny()
    p = await req.json()
    S.owner_ts = time.time()
    res = None
    early, S.early_task = S.early_task, None
    if early is not None:   # the bridge started listening when the call was placed: that sentence comes first
        try:
            res = await early
        except Exception as e:  # noqa: BLE001
            log.warning("early listen: %s", e)
    if res is None:
        res = await _phone_record(p)
    if res == HUNG:
        S.hangup = False
        return web.Response(status=200, headers={"X-Result": "hangup"})
    if res is None:
        return web.Response(status=204)
    return web.Response(body=res, content_type="application/octet-stream")


# ----------------------------------------------------------------------------- fast connect
async def _greeting_wav(greeting: str) -> bytes | None:
    """The opening line in the call voice, synthesized once and kept in data\\greeting.wav."""
    import numpy as np

    import engine

    c = engine.load_config()
    cache = vc_settings.DATA_DIR / "greeting.wav"
    tag = vc_settings.DATA_DIR / "greeting.tag"
    want = engine.voice_signature(c, greeting) + "|" + greeting
    if cache.exists() and tag.exists() and tag.read_text(encoding="utf-8") == want:
        return cache.read_bytes()
    data = await engine._synth(greeting, c)
    if not data:
        return None
    rate = 24000
    pcm = engine._trim(engine._decode(data, rate), rate)
    pcm = np.concatenate([np.zeros(rate * 120 // 1000, dtype=np.float32), pcm,
                          np.zeros(rate * 150 // 1000, dtype=np.float32)])
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(pcm, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
    cache.write_bytes(buf.getvalue())
    tag.write_text(want, encoding="utf-8")
    return buf.getvalue()


async def _early_open():
    """Right after 통화 시작: greet on the phone and record the first sentence while the session is still
    starting. The voice agent's first converse() then finds the greeting done and the sentence waiting."""
    import engine

    try:
        c = engine.load_config()
        greeting = c["greeting"]
        wav = await _greeting_wav(greeting)
        if wav is None or not await _phone_play(wav):
            return None
        S.greeting = greeting
        S.skip_first_play = True
        S.skip_first_text = True
        await _add_line("ai", greeting)
        return await _phone_record({"timeout_s": 60, "discard_ms": c["post_speech_discard_ms"],
                                    "silence_ms": c["silence_ms"], "min_speech_ms": c["min_speech_ms"],
                                    "max_utterance_s": c["max_utterance_s"], "vad": c["vad_aggressiveness"]})
    except Exception as e:  # noqa: BLE001
        log.warning("early open: %s", e)
        return None


# ----------------------------------------------------------------------------- shared speech recognition
# One recognizer for every session on this PC. If each Claude Code session's voice-call server loaded its own copy,
# a small GPU would fill up after a few open sessions and recognition would become many times slower. Sessions ask
# this bridge to transcribe unless they already hold a model themselves.
_model = None
_model_info = "not loaded"
_model_lock = None


def _get_model():
    global _model, _model_info, _model_lock
    import threading

    if _model_lock is None:
        _model_lock = threading.Lock()
    with _model_lock:
        if _model is not None:
            return _model
        import engine

        t0 = time.time()
        _model, _model_info = engine.load_whisper(engine.load_config(), " (shared)")
        for name in ("httpx", "httpcore", "huggingface_hub", "faster_whisper"):
            logging.getLogger(name).setLevel(logging.ERROR)
        log.info("shared STT ready: %s (%.1fs)", _model_info, time.time() - t0)
        return _model


def _transcribe_sync(pcm: bytes, raw: bool = False) -> dict:
    import numpy as np

    import engine

    audio = np.frombuffer(pcm[: len(pcm) // 2 * 2], dtype=np.int16).astype(np.float32) / 32768.0
    t0 = time.time()
    text = engine.transcribe(_get_model(), audio, engine.load_config(), keep_hint_echo=raw)
    secs = time.time() - t0
    log.info("shared STT: %.1fs audio -> %d chars in %.1fs", audio.size / SR, len(text), secs)
    return {"ok": True, "text": text, "info": _model_info, "seconds": round(secs, 2)}


async def api_transcribe(req: web.Request) -> web.Response:
    """Body = raw int16 16 kHz mono PCM. Returns {'ok', 'text', 'info'}."""
    if not _local(req):
        return _deny()
    pcm = await req.read()
    try:
        return web.json_response(await asyncio.to_thread(_transcribe_sync, pcm, req.query.get("raw") == "1"))
    except Exception as e:  # noqa: BLE001
        log.error("shared STT failed: %s", e)
        return web.json_response({"ok": False, "error": "stt failed"}, status=500)


async def api_standby(req: web.Request) -> web.Response:
    """The call went to standby (waiting for the wake word) or came back: show it on the phone."""
    if not _local(req):
        return _deny()
    await _send({"type": "standby", "on": bool((await req.json()).get("on"))})
    return web.json_response({"ok": True})


async def api_warm(req: web.Request) -> web.Response:
    """Load the shared model now (called when a call is about to start)."""
    if not _local(req):
        return _deny()
    asyncio.get_running_loop().run_in_executor(None, _get_model)
    return web.json_response({"ok": True, "info": _model_info})


def _port() -> int:
    try:
        return int(cfg().get("bridge_port") or 3791)
    except (TypeError, ValueError):
        return 3791


async def on_start(_app: web.Application) -> None:
    S.busy = asyncio.Lock()
    log.info("bridge up on 127.0.0.1:%d", _port())


def main() -> None:
    app = web.Application(client_max_size=64 * 1024 * 1024, middlewares=[guard])
    app.on_startup.append(on_start)
    app.router.add_get("/", page)
    app.router.add_get("/projects", projects)
    app.router.add_get("/history", history)
    app.router.add_get("/history/item", history_item)
    app.router.add_post("/settings", save_settings)
    app.router.add_get("/manifest.json", manifest)
    app.router.add_get("/icon-192.png", icon)
    app.router.add_get("/icon-512.png", icon)
    app.router.add_get("/ws", phone_ws)
    app.router.add_get("/api/status", api_status)
    app.router.add_post("/api/claim", api_claim)
    app.router.add_post("/api/release", api_release)
    app.router.add_post("/api/text", api_text)
    app.router.add_post("/api/play", api_play)
    app.router.add_post("/api/listen", api_listen)
    app.router.add_post("/api/transcribe", api_transcribe)
    app.router.add_post("/api/warm", api_warm)
    app.router.add_post("/api/standby", api_standby)
    web.run_app(app, host="127.0.0.1", port=_port(), print=None, access_log=None)


if __name__ == "__main__":
    main()
