# Troubleshooting

English | [한국어](../ko/troubleshooting.md) · [Back to the README](../../README.md)

The log files are in the `data` folder of the install folder: `data\voice-call.log` for calls and `data\voice-call-bridge.log` for the phone bridge. Call records are in `data\calls\<project>\<date_time>\transcript.md`.

## 1. `/call` says the voice-call server is not connected, or nothing happens

- Check that you closed Claude Code completely and opened it again.
- Run `claude mcp list` in PowerShell and check that `voice-call` shows as connected. If it is not there, run `install.cmd` again.
- If Claude Code says `/call` does not exist, the call skill was not installed. Run `install.cmd` again and answer yes.

## 2. It does not understand what you say

- Check the Windows microphone permission ("Good to know" under [First call](../../README.md#first-call)).
- In the Windows sound settings, check that the default microphone is the device you want. If not, set `input_device` ([Settings](settings.md#devices)).
- After ending the call, type "Check the call devices with the voice_status tool" in the Claude Code chat. It tells you which microphone, speaker, recognition model and voice are in use.
- Log: `data\voice-call.log`

## 3. No voice, or the first syllable is cut off

- Check the Windows default speaker. For a Bluetooth speaker, raise `wake_lead_ms`.
- If the internet connection drops or the free voice service is blocked, "음성 출력 실패" (voice output failed) appears ([Known limitations](../../README.md#known-limitations)). This message is in Korean in both languages.

## 4. Recognition takes too long

- The graphics card may be short of memory. While the phone bridge is running, all Claude Code windows share one recognition model; without it, every window that holds a call loads its own. Keep the bridge running, or close Claude Code windows that have been open a long time and open them again.
- With a small graphics card (4 GB or less), change `stt_model_gpu` to `"small"` or `"medium"`. If the graphics card does not work at all, set `stt_device` to `"cpu"`.
- If the graphics-card packages were not installed, recognition runs on the processor. "on CPU" in `data\voice-call.log` means that is the case.

## 5. "[통화 불가: 다른 창에서 통화가 진행 중입니다]" (a call is on in another window)

- Another Claude Code window holds a call. Say "end call" in that window to finish it. If that window was simply closed, the call is released by itself within a few minutes. This message is in Korean in both languages.

## 6. The phone keeps showing "Disconnected · reconnecting", or the address does not open

- Check that the PC is on and signed in and that the phone bridge is running (pythonw.exe in Task Manager > Details). If it is not running, start it as in [phone call setup, step 2](phone-calls.md#2-start-the-phone-bridge).
- Check that Tailscale is on on both the PC and the phone, with the same account.
- On the PC, run `tailscale serve status` to check that the way in is open. If it is not, run the command from [phone call setup, step 3](phone-calls.md#3-open-the-way-in-from-the-phone-once) again.
- If the page says "forbidden", check that your login e-mail is written correctly in `phone_allowed_logins`.
- Bridge log: `data\voice-call-bridge.log`. If it shows a port conflict, change `bridge_port` ([Settings](settings.md#phone-calls)).

## 7. A phone call stops with "An API key was detected, so the session was stopped"

- Phone calls run only on the subscription login, so if Claude Code tries to run on an API key, the session stops before starting any work. The tool removes the `ANTHROPIC_API_KEY` environment variable by itself, but it still stops if an API key is in a Claude Code settings file or in the login details.
- Start Claude Code and check the sign-in method with `/status`. If it is not your subscription account, sign in to your subscription account again with `/login`.

## 8. The phone says "The Claude Code session did not start" or "Project folder or model not found"

- Check that the paths in `bridge_projects.json` are real folders and that every backslash is written twice.
- Your plan may not allow the model you picked. Call again with Sonnet.
- Check that Claude Code is signed in (run `claude` once on the PC).
- If the permission mode is the problem, change `phone_permission_mode` to `"acceptEdits"`.
- If it says Claude Code was not found, write the full path of `claude.exe` into `claude_path`.
- The detailed cause is in `data\voice-call-bridge.log`.

## 9. Saving does not work in the phone's settings view

- "Settings cannot be changed during a call. Hang up first." means a call is running on the phone or the PC. Hang up and save again.
- "Saving is not allowed from here." means the page was opened from an address other than the Tailscale address (`...ts.net`), or your login is not in `phone_allowed_logins`.
