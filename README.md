**English** | [한국어](README_KO.md)

# Voice-call

**Talk to Claude Code hands-free. Type `/call`, then just speak.**

![Windows 10 | 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6)
[![License: FSL-1.1-MIT, source-available](https://img.shields.io/badge/license-FSL--1.1--MIT%20%28source--available%29-blue)](LICENSE.md)
![requires Claude Code](https://img.shields.io/badge/requires-Claude%20Code-555)

[Install](#install) · [First call](#first-call) · [Phone calls](#phone-calls) · [Privacy](#what-leaves-your-pc) · [Docs](#docs) · [FAQ](#faq)

Voice-call is an independent, hands-free voice add-on for Claude Code on Windows: you speak, your Claude Code conversation works, and the answer comes back aloud. Korean and English.

## Why Voice-call

- **Hands-free.** After `/call` you just talk, with no button to press, until you say "end call".
- **Call in from your phone.** Your phone becomes the microphone and speaker for Claude Code on your PC.
- **Talk while it works.** A light Sonnet helper holds the line while your Claude Code conversation does the work on its own model.
- **No API key needed.** Calls run on your Claude Code sign-in (use your subscription); phone calls stop if an API key is detected.
- **Speech recognition on your PC.** Your voice becomes text on your own PC; an online voice service gets only the assistant's replies.

## Why not just use a voice mode?

A chat app's voice mode answers you, and the work is still yours to do. Dictation types your prompt, and you are still at the keyboard reading and steering. Voice-call puts a call on the Claude Code conversation in your project folder: you say it, it gets done, you hear the result.

- **A voice mode talks. A call gets the work done.** A chat app's voice mode lives in the app's own chat, outside your project folder, so you carry the answer back to the keyboard yourself. A call here is attached to your own Claude Code conversation in your project folder. Say "run the tests and fix what fails" and that conversation edits the files, runs the commands and uses the tools and MCP servers it already has. The result comes back aloud. Tables and paths appear in the Claude Code chat.
- **Dictation types your prompt. A call keeps going.** Push-to-talk dictation goes one way: you press, it types, then you read the screen and steer by hand. Voice-call is a two-way call with no key to press from `/call` until you say "end call". Hands full, or across the room from the keyboard, you ask how far the long job has got and give the next order while it still runs. Go quiet and the call stands by; say the assistant's name and it resumes.
- **Your desk answers the phone.** On the way home and want the test run started? Call your PC from your phone, pick the project and say what to run. A Claude Code session starts in that project on your PC, and what it writes shows in the record under the call screen.

| | Chat-app voice mode | Push-to-talk dictation | Voice-call |
|---|---|---|---|
| Where the work happens | In the app's own chat, outside your project folder | In your coding tool, after you check the text and send it | In your Claude Code conversation, in your project folder |
| What comes back | A spoken answer | Your own words as typed text | The work itself: files edited, commands run, the result read aloud |
| Hands on keyboard | Back at the keyboard to act on the answer | Needed to press, read and steer | No key to press from `/call` until "end call" |
| While a long job runs | No job is running in your project | You watch the screen | Keep talking: ask how far it has got or give the next order |
| From your phone | Reaches the app's chat, away from the project on your PC | Used at the keyboard | Your phone is the microphone and speaker for Claude Code on your PC, over your own private network |
| Where your voice is processed | Depends on the app | Depends on the tool | On your own PC; an online voice service gets only the assistant's replies |
| What you pay for | The app's plan | The tool's plan | Voice-call itself is free; calls use your Claude Code subscription's usage, with no API key |

## How it works

Type `/call` in Claude Code: a call window shows both sides live, a Sonnet helper talks with you, and your conversation does the work (tables and paths appear in the Claude Code chat).

```mermaid
flowchart LR
    mic["Microphone<br/>PC or phone"] --> stt["Speech recognition<br/>on your PC"]
    stt --> helper["Call helper<br/>Sonnet, at Anthropic"]
    helper -- "work request" --> main["Claude Code conversation<br/>models at Anthropic"]
    main -- "result" --> helper
    helper --> tts["Online voice service"]
    tts --> spk["Speaker<br/>PC or phone"]
```

## Install

You need:

- Windows 10 or 11, 64-bit (tested on Windows 11), with a microphone and a speaker
- Python 3.12 or newer
- Claude Code, signed in with your own Claude subscription
- Optional: an NVIDIA graphics card, for much faster recognition

Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1 | iex
```

macOS or Linux, in a terminal (experimental: never run on macOS, one Linux test run, no real call yet):

```sh
curl -fsSL https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh | sh
```

It installs into `%USERPROFILE%\Voice-call` (`~/Voice-call` on macOS and Linux) and then runs the installer. Or unzip the latest zip from the [Releases page](https://github.com/keib918-commits/Voice-call/releases/latest) into a folder that will stay put (for example `C:\voice-call`) and double-click `install.cmd`. If you move the folder later, run the installer again.

<details>
<summary>What the installer asks</summary>

The language (Enter alone = Korean), the graphics-card packages (Enter alone = no; yes is recommended with an NVIDIA card), names, the `/call` skill, and starting the phone bridge at sign-in: [all questions](docs/en/install.md).

</details>

When it finishes, close every Claude Code window (VS Code too) and open it again.

## First call

1. In Claude Code, open your project folder and type `/call`.
2. A call window opens and you hear the greeting, by default "Yes, boss. Go ahead." (in Korean, "네, 대표님. 말씀하십시오.").
3. Speak, then pause for about a second. The first answer is slow while the recognition model downloads, once (about 1.6 GB with a graphics card, 0.5 GB without).
4. Try "What files are in this folder?" After a short hold line, you hear the result.
5. Say "end call" or "hang up" to finish.

It works when you hear the greeting and the call window shows both sides.

Good to know:

- Nothing heard? Turn on "Microphone access" and "Let desktop apps access your microphone" under Windows Settings > Privacy & security > Microphone.
- After 45 seconds of silence the call stands by; the wake word (by default the assistant's name) resumes it. About 45 minutes on standby ends the call.
- Before deleting, sending, paying, publishing or committing, Claude is told to ask you by voice and wait for a clear yes. This is an instruction to the model, not a lock; set Claude Code's permissions as you want them.

## Phone calls

Away from your desk, call your PC from your phone. You need Tailscale on both devices (same account), the phone bridge running, and the PC on and signed in. Each call starts a background Claude Code session in that project in `auto` permission mode (`phone_permission_mode`), since nobody is there to approve prompts. Setup: [Phone call setup](docs/en/phone-calls.md).

Anyone in your Tailscale network (tailnet) can open the call page and give your PC's Claude Code work. If you share your tailnet, list only your own login in `phone_allowed_logins` and keep the address private.

## What leaves your PC

- **Your voice:** nothing. Only the recognition model is downloaded, once, from Hugging Face.
- **The assistant's words:** go as text to the Microsoft online voice service (or the one whose key you entered), so the assistant is instructed not to say passwords, keys, ID numbers or account numbers aloud.
- **Your conversation:** goes to Anthropic through Claude Code, as when you type. Apart from the spoken replies above, Voice-call sends it nowhere else.
- **Phone calls:** travel over Tailscale's encrypted network. Records stay on the PC (the phone only reads them); its settings view sends only language, name and form of address.
- **The microphone:** open only during a call and on standby; standby speech is checked locally for the wake word and discarded.
- **Install and update:** packages come from PyPI, GitHub only when you run the one-line install or the update command. Voice-call itself sends no usage statistics or error reports.

Full list and how to check it: [SECURITY.md](SECURITY.md).

## Known limitations

- It has been used only on Windows so far ([macOS and Linux](docs/en/macos-linux.md)).
- The microphone is closed while the assistant speaks, so you cannot interrupt it.
- One window holds a call at a time; to switch projects, end it and type `/call` in the other window.
- The free voice reaches Microsoft Edge's read-aloud service through an unofficial library (edge-tts). If Microsoft changes or blocks it, no voice plays and "음성 출력 실패" (voice output failed) appears.
- Recognition makes mistakes, especially with names ([`stt_extra_words`](docs/en/settings.md#speech-recognition) helps).
- Calls use your subscription's usage: Sonnet talks, your conversation's model works, and heavy judgment calls may go to an Opus subagent.
- Phone calls need the call page open in front, and nobody can approve permission prompts, so some work gets stuck ([more](docs/en/phone-calls.md#good-to-know)).

## Docs

| Goal | Start here |
|---|---|
| Every install step and question | [Install in detail](docs/en/install.md) |
| Calls from your phone | [Phone call setup](docs/en/phone-calls.md) |
| Names, language, voice speed, microphone | [Settings](docs/en/settings.md) |
| Your own voice service (API key) | [Your own voice](docs/en/voices.md) |
| Something does not work | [Troubleshooting](docs/en/troubleshooting.md) |
| macOS or Linux | [macOS and Linux](docs/en/macos-linux.md) |
| What is sent where | [SECURITY.md](SECURITY.md) |

## Update and uninstall

**Update.** Voice-call never checks for updates itself. Close Claude Code, the call window and the phone bridge, then double-click `update.cmd` (macOS and Linux: `sh update.sh`); it asks first. [Details](docs/en/update.md)

**Uninstall.** Close Claude Code and the call window, double-click `uninstall.cmd` (it asks at every step), run `tailscale serve --https=8443 off` if you used phone calls, and delete the folder. [Details](docs/en/uninstall.md)

## FAQ

<details>
<summary>Do I need an API key?</summary>

No. Sign Claude Code in with your subscription; only another voice service needs a key ([Your own voice](docs/en/voices.md)). If a phone call stops over an API key, see [the fix](docs/en/troubleshooting.md#7-a-phone-call-stops-with-an-api-key-was-detected-so-the-session-was-stopped).

</details>

<details>
<summary>What does it cost?</summary>

Voice-call itself is free. Calls use your subscription's usage; the default voice is free, and Tailscale has a free personal plan.

</details>

<details>
<summary>Is my voice recorded?</summary>

No sound is saved. Each call's words are kept as text on your PC in `data\calls\<project>\<date_time>\transcript.md`; delete them any time.

</details>

<details>
<summary>Does it work on macOS or Linux?</summary>

Not proven yet: nothing has run on macOS, and Linux has had one test run without a real call ([details](docs/en/macos-linux.md)).

</details>

<details>
<summary>Why Tailscale?</summary>

So the phone bridge never faces the internet: it listens only on 127.0.0.1 and is reached only through your own Tailscale Serve address, inside your tailnet. No port forwarding, no public URL.

</details>

## License

Voice-call is source-available under the Functional Source License 1.1, MIT Future License (FSL-1.1-MIT): [LICENSE.md](LICENSE.md).
Anyone, companies included, may use, modify and share it at no cost for any purpose except offering it, as is or modified, in a commercial product or service that competes with Voice-call.
Each version also becomes available under the MIT license two years after its release. Third-party licenses: [THIRD_PARTY.md](THIRD_PARTY.md).

Voice-call is an independent project. It is not made, endorsed or supported by Anthropic. Claude and Claude Code are trademarks of Anthropic; other product names belong to their owners.

## Status and feedback

Voice-call is early software. The tool it was made from is in daily use on the author's Windows PC. This package has been [installed from start to finish](docs/en/install.md#what-has-been-tested) in a clean user profile on Python 3.14, with the call server answering and the phone bridge serving its page; no call has been made with an installed copy yet.

Report problems on the [Issues page](https://github.com/keib918-commits/Voice-call/issues) with matching lines from `data\voice-call.log` or `data\voice-call-bridge.log`, without keys or personal information. Changes per version: [CHANGELOG.md](CHANGELOG.md). Test record: [CHECKLIST.md](CHECKLIST.md).
