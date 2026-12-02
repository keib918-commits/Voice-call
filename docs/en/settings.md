# Settings (settings.json)

English | [한국어](../ko/settings.md) · [Back to the README](../../README.md)

Open `settings.json` in the install folder with Notepad, change it and save it (encoding: UTF-8). Most changes take effect from the next sentence. If the format is broken, the whole file is ignored and the defaults come back, so take care not to delete quotation marks or commas. The original values are in `settings.example.json`.

The language, the assistant's name and the form of address can also be changed under Settings on the phone call page ([phone call setup, step 7](phone-calls.md#7-change-settings-from-the-phone)).

## Language

- `language` — `"ko"` (Korean, the default) or `"en"` (English). This one value changes all of the following together: the defaults for an empty name and form of address, the phrases the assistant speaks, the speech recognition language, the default voice (Korean `ko-KR-InJoonNeural` / English `en-US-GuyNeural`, both male), the text on the phone call page and in the PC call window, and the language the call agent uses by default. If you speak another language during a call, the assistant answers in the language you used last. It can also be changed under Settings on the phone call page.
- `stt_language` — usually left empty (= `language`). If you often mix Korean and English in one call, try `"auto"` (the language is detected for each sentence). With short sentences it may pick the wrong language.

## Names and phrases

These contain the values you chose when installing.

- `assistant_name` — the assistant's name. Only this name is used for the phone page title, the browser tab title, the home-screen app name, the PC call window title and the call records. Empty means "비서" in Korean / "Assistant" in English.
- `user_title` — how the assistant addresses you. Empty means "대표님" in Korean / "boss" in English.
- `wake_words` — the list of words that wake the call from standby, for example `["Jarvis", "Hey Jarvis", "Jervis"]`. The first one is used in the standby announcement and on screen. If speech recognition keeps writing the name differently (for example "Jervis" for "Jarvis"), add that spelling to the list. The assistant's name always works as a wake word, even when it is not in the list.
- The six spoken phrases — `greeting` (start of the call), `wake_reply` (the answer to the wake word alone), `standby_announce` (going on standby), `handoff_phrase` (passing work on), `closing_phrase` (ending the call), `idle_closing_phrase` (ending because nothing was said). Left empty (`""`), they are built from the language, the name, the form of address and the wake word. In English (`"en"`, form of address "boss", wake word "Assistant") they are, in that order: "Yes, boss. Go ahead." / "Yes, boss." / "I'll stand by. Say Assistant when you need me." / "Let me check, boss. One moment, please." / "Got it, boss. Ending the call." / "I haven't heard anything, so I'm ending the call. Start a new call whenever you need me." In Korean, with the form of address "사장님" and the wake word "자비스", they are:
  - start of the call: "네, 사장님. 말씀하십시오."
  - answer to the wake word alone: "네, 사장님."
  - going on standby: "대기하겠습니다. 부르실 때는 자비스라고 하십시오."
  - passing work on: "확인하겠습니다, 사장님. 잠시만 기다려 주십시오."
  - ending the call: "알겠습니다, 사장님. 통화를 종료합니다."
  - ending because nothing was said: "말씀이 없어 통화를 종료하겠습니다. 다시 부르시려면 통화를 켜 주십시오."

  So changing only the name or the form of address keeps every phrase consistent. A phrase you write yourself is spoken exactly as written.
- `end_marker` — the text a closing line must contain (empty means "통화를 종료" in Korean / "Ending the call" in English). Only a closing line that contains it releases the microphone for other windows. "통화를 종료" and "Ending the call" always work, whatever the language, and the closing lines built automatically always contain one of them, so usually leave this alone. When you write `closing_phrase` yourself, it is safest to include one of the two (without it the call still ends when that exact phrase is spoken).

## Voice

The details are in [Your own voice](voices.md).

- `tts` — the service that makes the voice: one of `"edge"` (the default, the free Microsoft online voice), `"typecast"`, `"openai_compatible"`, `"elevenlabs"` and `"custom_http"`. Everything except `edge` needs your own key ([Your own voice](voices.md)).
- Each sentence is spoken with the voice for that sentence's language (Korean if it is mostly Hangul, otherwise English).
- `edge_voice_korean`, `edge_voice_english` — the free voice to use. Empty means `ko-KR-InJoonNeural` (male) / `en-US-GuyNeural` (male). Other examples: Korean `ko-KR-SunHiNeural` (female), `ko-KR-HyunsuMultilingualNeural`. List the available voices with `& "<install folder>\.venv\Scripts\edge-tts.exe" --list-voices` (needs the internet). Both default voices were confirmed in the real list on 1 December 2026. If a voice stops playing later, switch to another name from the list.
- `edge_rate` — the speed of the free voice, for example `"+0%"` or `"+15%"`.

## Speech recognition

- `stt_device` — `"auto"` (the graphics card if it works, otherwise the processor), `"cuda"` (the graphics card) or `"cpu"`.
- `stt_model_gpu`, `stt_model_cpu` — the size of the recognition model. The defaults are `large-v3-turbo` on a graphics card and `small` on the processor. If the processor is slow, use `base`; if accuracy is not good enough, use `medium`.
- `stt_extra_words` — names you use often (project names, people's names); listing them makes recognition write them correctly more often. Example: `["Hong Gildong", "Alpha Project"]`
- `silence_ms` — after you stop talking, this many milliseconds of silence end a sentence. Raise it (for example to 1500) if you get cut off mid-sentence; lower it if answers start late.
- `listen_timeout_s`, `standby_minutes`, `standby_minutes_phone` — the time until the call goes on standby (seconds), and the standby time (minutes).
- `vad_aggressiveness` — 0 to 3. Raise it if background noise is taken for speech.

## Devices

- `input_device`, `output_device` — `null` means the Windows default microphone and speaker. To use another device, enter its number. List the numbers in PowerShell with `& "<install folder>\.venv\Scripts\python.exe" -m sounddevice`.
- `speaker_watch`, `fallback_speaker` — if a Bluetooth speaker drops out during a PC call, you are told and the assistant speaks through the laptop's built-in speaker (the device whose name contains the `fallback_speaker` text, "Realtek" by default). If Windows' default playback device is a monitor when a call starts (or becomes one during the call), the voice also goes to the built-in speaker instead of into silence, and the call window says so. If you do not need this, set `speaker_watch` to `false`.
- `wake_lead_ms` — raise it (for example to 1500) if a Bluetooth speaker swallows the first syllable.

## Phone calls

- `bridge_port` — the phone bridge port (3791 by default). Change it only if another program uses this number. After changing it, restart the bridge and use the same number in the `tailscale serve` command.
- `phone_permission_mode` — the permission mode of the Claude Code conversation opened for a phone call. The default is `"auto"`. If your account cannot use auto and calls do not start, change it to `"acceptEdits"` (file edits are approved automatically, running commands is blocked).
- `phone_allowed_logins` — the Tailscale login e-mails allowed to open the phone call page. Empty means anyone in your tailnet.
- `phone_extra_hosts` — usually left empty (`*.ts.net` addresses and the PC itself are always allowed).
- `claude_path` — the full path of `claude.exe`, if Claude Code is not found automatically.
