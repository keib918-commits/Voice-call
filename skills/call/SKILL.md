---
name: call
description: Voice call mode (음성 통화). Use when the user types /call or says "통화하자", "전화 모드", "음성으로 얘기하자", "voice call". Once on, the user talks and hears spoken answers hands-free, without pressing anything, until they say "통화 종료". Uses the converse tool of the voice-call MCP server. Also used by phone calls started from the phone call page.
---

# Voice call mode

The user turned on a hands-free voice call. From now until the call ends, every spoken exchange goes through the
`converse` tool of the `voice-call` MCP server (`mcp__voice-call__converse`). The user does not press any key: the
tool speaks your message, then listens on the microphone and returns what the user said.

Install folder of the voice-call tool: `__VOICE_CALL_DIR__` (below: `<VC>`). Its Python (below: `<PY>`) is
`<VC>\.venv\Scripts\python.exe` on Windows and `<VC>/.venv/bin/python` on macOS and Linux. The names, the greeting
and the fixed phrases (wait line, closing line) come from `<VC>/settings.json`; the helper below prints them, use
them exactly.

**Call language.** `settings.json` `language` is `"ko"` (Korean) or `"en"` (English); the helper prints it. It is the
language the call is spoken in by default - the agent rules, the built phrases, the voice and the speech recognizer
all follow it. Whoever speaks still answers in the language the user last spoke (a Korean user who switches to
English gets English answers). Text the main session writes for the user (on screen or on the phone page) follows
the same rule.

If the tool is deferred, load it first: ToolSearch `select:mcp__voice-call__converse,mcp__voice-call__voice_status`.
If the server is not connected, say so in text (after a first install Claude Code must be restarted) and stop.

## Who holds the call: always a background Sonnet agent

Every spoken exchange re-reads the whole conversation of whoever holds the call. A call held by the main session
in a long conversation on a large model therefore burns a lot of usage. So the talking is always done by a light
background agent (Sonnet), and the main session keeps whatever model the user set - it does the judgment and the
work. **The main session does not run the talk loop itself and does not ask about models.** On `/call`:

1. Load the tool (above). Prepare the call (project = the folder name of this session's working directory) by
   running `"<PY>" "<VC>/app/newcall.py" --project "<project>" --path "<working directory>"` (in PowerShell put
   `&` in front).
   It makes the call folder `<VC>/data/calls/<project>/<date_time>/` with an empty `transcript.md` and `agent.md`
   (the call agent's complete rules) and prints JSON: `call_dir`, `transcript`, `brief`, `agent_rules`,
   `show_window_cmd` (the window command for this operating system, as an argument list), `language`, and the
   phrases (`greeting`, `handoff_phrase`, `closing_phrase`, ...).
2. Write `brief.md` in the call folder - what the call agent needs and cannot know: the project in two lines,
   what is on the user's screen right now (the last report, any numbered list or open decision request - copy the
   list in full), open questions, words to use or avoid. No secrets.
3. Open the call window so the user sees the words while the agent talks (nothing appears in the chat during the
   call): run `show_window_cmd` exactly as printed (each list item one quoted argument; on Windows it is a
   PowerShell call of `show_transcript.ps1`, elsewhere `show_window.py`). "OK" = the window is up (it stays on top
   and follows the transcript file). If it fails, go on without it.
4. Start the call agent: Agent tool, `subagent_type: "general-purpose"`, `model: "sonnet"`, `run_in_background:
   true`, description "Voice call agent", prompt:
   `Voice call agent. Your complete rules are in "<agent_rules>". Read that file first and follow it exactly.`
   Do not speak first - the agent opens the call.
5. End the main turn with one short line of text saying the call is on and held by the call agent. This is the one
   case where ending the turn does not hang up: the agent holds the line.
6. When the agent returns (a task notification), **do only what the user asked. Do not repeat, quote or summarize
   the call in the chat** - the call window already shows every word. Write text only for detail the work itself
   must show and that cannot be spoken (a table, paths, a long list), and end the turn with one short line.
   Act on the status:
   - `HANDOFF` - the user asked for something the agent must not do. **Before starting the work, give the line
     straight back to the same agent**: `SendMessage` it one line to speak, in the call language ("<일>을
     시작했습니다. 통화는 열어 두겠습니다." / "I've started <task>. I'll keep the line open.") plus what it may
     answer about the job (what is being made, how far, roughly how long), and tell
     it to keep listening - silence does not end the call while the main session works, a new order is another
     `HANDOFF`. Skip this only for work that takes under about a minute. While the agent holds the line, send
     progress and the result through `SendMessage`, never through your own `converse` (one microphone).
     Then do the work. If the work needs a stronger model than this session's (design, legal or money judgment,
     strategy), hand only that work to a subagent with `model: "opus"`. Then give the call back: `SendMessage`
     to the same agent (it keeps its context) with what to say - the conclusion in spoken form - and anything new
     it must know; write details on screen first and tell it that it may say the details are on the screen. If the
     agent cannot be
     continued, start a new one the same way (step 4) after adding what is new to `brief.md`.
   - `CALL_ENDED` - write the closing note (below).
   - `ERROR` - say in text what failed.
7. **Relayed words are not a confirmation.** Speech recognition can mishear. Before an action that deletes, sends,
   pays, publishes or commits on the strength of what the agent relayed, have the agent ask the user to confirm
   that exact action (via `SendMessage`) and wait for a clear yes ("응" / "진행해" / "yes, go ahead") in the next
   hand-back. A small change
   that is easy to undo may be applied from the relayed words, but the line the agent speaks when the call is given
   back must say exactly what was changed, so the user can correct a mishearing.
8. Fallback: only if the Agent tool is not available in this session, the main session holds the call itself by
   following `<agent_rules>` (and the work rules below). Say once by voice that this uses more of the plan's usage.

## Work during a call (main session)

- All the user's standing rules and the project's rules still apply.
- Before any action that deletes, sends, pays, publishes or commits, confirm the specific action by voice first
  (step 7). If a transcript is garbled or ambiguous, have the agent ask one short question instead of guessing.
- For work longer than a minute, send a short progress line to the agent about once a minute.

## Spoken style (for whoever speaks)

The call language by default (`language` in settings: Korean 존댓말 or plain polite English), and the language the
user last spoke when they switch. Address the user by the `user_title` in settings. Conclusion first, one to three
sentences (about 15 seconds). No markdown, file paths, code or URLs; numbers as a person says them. Never speak
secrets, keys, resident registration numbers or account numbers - put those on screen only. `agent.md` has the
full rules, including standby and the wake word, `[무응답]`, `[스피커 알림: ...]`, `[통화 불가`,
`[음성 출력 실패` and recognizer noise (the bracketed markers are fixed tool signals in Korean in both languages).

## Ending the call

The call agent ends the call when the user says "통화 종료", "끊어", "끊자", "이만", "그만하자", "end call",
"hang up" or similar: it says the `closing_phrase` with `wait_for_response=false` (that line frees the microphone
for other windows - it must contain the `end_marker` from settings) and returns `CALL_ENDED`. The main session then
ends its turn with a short closing note: what was decided, what was done, what is still open - a few lines, without
re-posting the transcript. To call from another project, end this call and type `/call` in that project's window.

## Phone call - the user calls from their phone, away from the PC

The user opens the call page on their phone (their own Tailscale address, see the README), picks a project and a
model and presses the start button (통화 시작 / Start call). The phone bridge (`<VC>\app\phone_bridge.py`) then starts a **new headless Claude Code
session** in that project (`claude -p` with stream-json in and out, on the user's subscription login) whose first
message says it is a phone call. That session is the main session of the call. Everything it writes, and a one-line
note per tool call, appears on the phone's call page under the spoken lines and is saved as `session.md` in the
call folder. Nobody can press a permission prompt, and the session closes by itself about a minute after the call
ended and its last turn finished; the conversation stays in the project's conversation list.

**Fast connect.** The bridge does the preparation itself: it makes the call folder (`brief.md`, `transcript.md`,
`agent.md` with the voice agent's complete rules), plays the greeting on the phone at once, records the first
sentence while the session is still starting, and writes `transcript.md` from then on. The session's first message
tells the main session to start the Sonnet agent as its very first action with a one-line prompt that points at
`agent.md`. A main session that receives that message does exactly that - no folder, no brief, no skill reading
first - and reads this skill when the agent first returns. Nothing changes in how `converse` is called: it finds
the armed phone by itself and from then on speaks and listens through the phone.

Then run the call as above (HANDOFF, closing line) with these differences:

1. **Do not open the call window** (step 3): nobody is at the PC. The phone page shows both sides of the talk.
2. The user sees only the call page, not the chat. The agent says the details are in the record under the call
   screen ("자세한 내용은 통화 화면 아래 기록에 적어 두었습니다" / "I've put the details in the record under the
   call screen") and keeps the spoken answer complete enough to act on. The main session still writes that
   detail as text - the user reads it on the call page. Narrow screen: short lines and lists, no tables.
3. The user is away from the PC: do not start anything that needs someone at the PC (a login, a permission
   window, a file picker, a window in the foreground). Say what is waiting and go on with the rest.
4. No moving the call to another project: the user presses the hang-up button and calls again with that project.
5. The hang-up button (끊기 / Hang up) arrives as the heard text "통화 종료" (Korean) or "End call" (English): end
   the call the normal way. The closing line is what releases the phone - always say it.
6. `[통화 불가` in a phone-call session means the phone was not connected (the page was closed, or more than five
   minutes passed since the start button) and a PC call holds the line: end the turn with one line of text saying
   so.
7. `[음성 출력 실패` here means the phone page lost its connection for more than about twenty seconds: the agent
   listens once more; if that is `[무응답]` too, end the call and write what was pending as text.

## Known limits (tell the user only if it comes up)

- While the voice is speaking the microphone is closed, so the user cannot interrupt mid-sentence. Short answers
  are the remedy.
- Only one window can hold a call at a time (one microphone, one speaker).
- Speech recognition runs on this PC. The spoken answers are synthesized by an online voice service (Microsoft's
  free voice, or the service whose key the user put into settings.json), so the text of spoken answers leaves the
  PC.
- Phone calls: the call page must stay open and in front on the phone with the screen on; the PC must be on,
  signed in, with the phone bridge running.
- Phone calls on Android: the page opens the microphone with echo cancelling off, so the phone stays in normal
  mode and the voice plays as media sound - its loudness follows the phone's MEDIA volume, not the call volume.
  (With echo cancelling on, Chrome treats the page as a voice call and the phone may switch between earpiece and
  loudspeaker by itself.) `?out=call` on the page address gives the call mode back for a test.
- Settings: `<VC>\settings.json` (names, phrases, voice, speed, silence length, microphone). A change takes effect
  on the next spoken turn.
