"""Session launcher for phone calls: the phone bridge runs Claude Code itself.

    claude -p --input-format stream-json --output-format stream-json --verbose --model <m> --permission-mode <mode>

with stdin kept open. That is the same headless mode the Agent SDK uses; while stdin stays open the session lives,
and a background agent that finishes (the Sonnet voice agent handing back) wakes the main session again. The first
line written to stdin is the call's first message; what the main session writes (text and a one-line note per tool
call) is passed to `on_work`, which the bridge shows on the phone's call page.

Billing: the session runs on the user's Claude subscription login. ANTHROPIC_API_KEY is removed from the child's
environment, and if Claude Code still reports an API key source at start, the session is stopped before it works.

Lifetime: the session ends by itself after the call ended and its last turn finished (stdin is closed, Claude Code
exits). The conversation is saved like any other, under the project, with the name given at start.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

import vc_platform
import vc_settings

GRACE_S = 60            # after the call ended: this long without any event and without a running turn -> close
HARD_LIMIT_S = 60 * 60  # after the call ended: never keep a session longer than this
NEVER_LIVE_S = 90       # started but the phone call never became live (and is not armed any more) -> wind down


def claude_exe() -> str | None:
    """Where Claude Code is: settings.json claude_path, then PATH, then the usual per-user places."""
    return vc_platform.find_claude(str(vc_settings.load().get("claude_path") or "").strip())


def _short(s: str, n: int = 90) -> str:
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _t(key: str, **kw) -> str:
    return vc_settings.text(vc_settings.load(), key, **kw)


def tool_note(name: str, inp: dict) -> str | None:
    """One short line for the phone, in the configured language: what the main session is doing. Never the
    content of a command or a file."""
    if name in ("ToolSearch", "TodoWrite", "SubagentHandback"):
        return None
    if name == "Agent":
        return _t("note_agent") + _short(inp.get("description", ""), 60)
    if name == "SendMessage":
        return _t("note_send")
    if name in ("Bash", "PowerShell"):
        return _t("note_cmd") + _short(inp.get("description", "") or _t("note_no_desc"), 70)
    if name in ("Read", "Edit", "Write", "NotebookEdit"):
        key = {"Read": "note_read", "Write": "note_write"}.get(name, "note_edit")
        return _t(key) + Path(str(inp.get("file_path", ""))).name
    if name in ("Grep", "Glob"):
        return _t("note_find") + _short(inp.get("pattern", ""), 50)
    if name == "Skill":
        return _t("note_skill") + _short(inp.get("skill", ""), 40)
    if name.startswith("mcp__"):
        parts = name.split("__")
        return _t("note_tool") + parts[1] + " · " + parts[-1]
    return _t("note_tool") + name


class OwnSession:
    def __init__(self, on_work, log, call_live, tag: str = "") -> None:
        self.on_work = on_work        # async (session, kind: "text" | "tool", text)
        self.log = log
        self.call_live = call_live    # () -> bool: the phone is armed or in a call
        self.tag = tag
        self.proc: asyncio.subprocess.Process | None = None
        self.session_id: str | None = None
        self.record: Path | None = None
        self.busy = False
        self.started = 0.0
        self.was_live = False
        self.released_at = 0.0
        self.last_event = 0.0
        self.turns = 0
        self.cost = 0.0
        self.refused = False
        self._tasks: list[asyncio.Task] = []

    def alive(self) -> bool:
        return self.proc is not None and self.proc.returncode is None

    async def start(self, path: str, model: str, message: str, name: str, extra_args: list[str],
                    record: Path | None, permission_mode: str = "auto") -> str:
        exe = claude_exe()
        if not exe:
            return _t("claude_missing")
        env = dict(os.environ)
        env.pop("ANTHROPIC_API_KEY", None)   # the subscription login, not API billing
        cmd = [exe, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
               "--model", model, "--permission-mode", permission_mode or "auto", "--name", name, *extra_args]
        try:
            self.proc = await asyncio.create_subprocess_exec(
                *cmd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                cwd=path, env=env, creationflags=vc_platform.no_window_flags(), limit=64 * 1024 * 1024)
        except Exception as e:  # noqa: BLE001
            self.log.error("own session start failed: %s", e)
            return _t("session_start_failed")
        self.started = self.last_event = time.time()
        self.record = record
        self.log.info("own session started pid=%s model=%s cwd=%s", self.proc.pid, model, path)
        try:
            await self.send(message)
        except Exception as e:  # noqa: BLE001
            self.log.error("own session first message failed: %s", e)
            await self.stop()
            return _t("first_message_failed")
        self._tasks = [asyncio.create_task(self._pump()), asyncio.create_task(self._pump_err()),
                       asyncio.create_task(self._watch())]
        return ""

    async def send(self, text: str) -> None:
        """One user message into the session (the first message of the call; later a typed order, if ever)."""
        assert self.proc is not None and self.proc.stdin is not None
        line = json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}},
                          ensure_ascii=False) + "\n"
        self.proc.stdin.write(line.encode("utf-8"))
        await self.proc.stdin.drain()
        self.busy = True

    def call_released(self) -> None:
        """The phone call this session served has ended (or will never happen)."""
        if not self.released_at:
            self.released_at = time.time()

    async def stop(self, wait_s: float = 8.0) -> None:
        """Close stdin: Claude Code finishes and exits. Kill only if it does not."""
        p = self.proc
        if p is None or p.returncode is not None:
            return
        try:
            if p.stdin is not None and not p.stdin.is_closing():
                p.stdin.close()
            await asyncio.wait_for(p.wait(), wait_s)
        except Exception:  # noqa: BLE001
            try:
                p.kill()
            except Exception:  # noqa: BLE001
                pass
        self.log.info("own session ended pid=%s rc=%s turns=%d cost=%.4f id=%s", p.pid, p.returncode, self.turns,
                      self.cost, self.session_id)

    def _write(self, text: str) -> None:
        if self.record is None:
            return
        try:
            with open(self.record, "a", encoding="utf-8") as f:
                f.write(text)
        except Exception as e:  # noqa: BLE001
            self.log.warning("session record: %s", e)

    async def _emit(self, kind: str, text: str) -> None:
        self._write((f"\n[{time.strftime('%H:%M:%S')}] " + text + "\n") if kind == "text"
                    else f"  · {time.strftime('%H:%M:%S')} {text}\n")
        try:
            await self.on_work(self, kind, text)
        except Exception as e:  # noqa: BLE001
            self.log.warning("on_work: %s", e)

    async def _pump(self) -> None:
        assert self.proc is not None and self.proc.stdout is not None
        while True:
            try:
                raw = await self.proc.stdout.readline()
            except ValueError:      # a line longer than the buffer: skip it
                continue
            except Exception as e:  # noqa: BLE001
                self.log.warning("own session read: %s", e)
                break
            if not raw:
                break
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except Exception:  # noqa: BLE001
                continue
            self.last_event = time.time()
            t = ev.get("type")
            if t == "system":
                sub = ev.get("subtype")
                if sub == "init" and str(ev.get("apiKeySource") or "none") != "none":
                    # Phone calls must run on the subscription login, never on pay-per-use API billing. The key is
                    # removed from our environment in start(); if Claude Code still reports a key source (a settings
                    # file, an apiKeyHelper, a key saved by /login), stop before a single paid token is spent.
                    self.refused = True
                    self.log.error("own session refused: apiKeySource=%s", ev.get("apiKeySource"))
                    await self._emit("tool", _t("api_key_stop"))
                    self.call_released()
                    try:
                        self.proc.kill()
                    except Exception:  # noqa: BLE001
                        pass
                    break
                if sub == "init" and not self.session_id:
                    self.session_id = ev.get("session_id")
                    self.log.info("own session auth: apiKeySource=%s (subscription login)", ev.get("apiKeySource"))
                    self._write(_t("record_title", when=time.strftime("%Y-%m-%d %H:%M")) + "\n"
                                + _t("record_id", sid=self.session_id) + "\n")
                elif sub == "task_notification":
                    self.busy = True    # a background agent came back: the next turn is about to start
            elif t == "assistant":
                if ev.get("parent_tool_use_id"):
                    continue            # a subagent's own messages (the voice agent): not the main session's
                self.busy = True
                for b in ev.get("message", {}).get("content", []):
                    if b.get("type") == "text" and str(b.get("text", "")).strip():
                        await self._emit("text", str(b["text"]).strip())
                    elif b.get("type") == "tool_use":
                        note = tool_note(str(b.get("name", "")), b.get("input") or {})
                        if note:
                            await self._emit("tool", note)
            elif t == "result":
                self.busy = False
                self.turns += 1
                self.cost = float(ev.get("total_cost_usd") or self.cost)
                if ev.get("is_error"):
                    await self._emit("tool", _t("session_error") + _short(str(ev.get("result", "")), 200))
        self.busy = False
        if not self.session_id and not self.refused:
            # Claude Code ended before it even started (not signed in, a model or permission mode this account
            # cannot use, ...). Say so on the phone instead of leaving the page on "connecting".
            await self._emit("tool", _t("never_started"))
            self.call_released()

    async def _pump_err(self) -> None:
        assert self.proc is not None and self.proc.stderr is not None
        while True:
            raw = await self.proc.stderr.readline()
            if not raw:
                break
            self.log.info("own session stderr: %s", raw.decode("utf-8", "replace").rstrip()[:300])

    async def _watch(self) -> None:
        while self.alive():
            await asyncio.sleep(5)
            now = time.time()
            live = False
            try:
                live = bool(self.call_live())
            except Exception:  # noqa: BLE001
                pass
            if live and not self.released_at:
                self.was_live = True
            elif not self.released_at and now - self.started > NEVER_LIVE_S:
                self.call_released()    # the call never connected, or ended without a release
            if not self.released_at:
                continue
            idle = now - max(self.released_at, self.last_event)
            if (not self.busy and idle > GRACE_S) or now - self.released_at > HARD_LIMIT_S:
                await self.stop()
                break
