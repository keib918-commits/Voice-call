# Install in detail

English | [한국어](../ko/install.md) · [Back to the README](../../README.md)

## What you need

- **Windows 10 or 11, 64-bit (tested on Windows 11).** The install and usage steps in these documents are written for Windows. For macOS and Linux, see [macOS and Linux](macos-linux.md).
- **Python 3.12 or newer.** Download the "Windows installer (64-bit)" from https://www.python.org/downloads/ and tick "Add python.exe to PATH" on the first screen of the Python installer.
- **Claude Code and your own Claude subscription** (Pro, Max or similar). After installing Claude Code, run it once and sign in with your own account. Voice-call needs no Anthropic API key: calls run on Claude Code's sign-in, so sign in with your subscription. Phone calls stop before any work if Claude Code would run on an API key.
- **A microphone and a speaker.** A laptop's built-in ones, earphones or a headset all work.
- **An internet connection**, to make the spoken answers, and once at the first call to download the speech recognition model.
- **Nice to have: an NVIDIA graphics card.** Speech recognition gets much faster. Without one it runs on the processor and takes a few seconds longer per sentence.
- **For phone calls only:** a Tailscale account (there is a free personal plan) and the Tailscale app on both the PC and the phone.

## Installing

Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1 | iex
```

macOS or Linux, in a terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh | sh
```

The one-line command asks GitHub for the latest release, checks the zip against its SHA-256, unpacks it into `%USERPROFILE%\Voice-call` (`~/Voice-call` on macOS and Linux) and starts the installer below. If that folder already exists and is not empty, it stops without changing anything. To use another folder, set the environment variable `VOICE_CALL_GET_DEST` first. On macOS and Linux it needs `curl`, `unzip`, and `sha256sum` or `shasum`.

To install by hand, download the latest zip from the [Releases page](https://github.com/keib918-commits/Voice-call/releases/latest) and unzip it into a folder that will stay where it is, for example `C:\voice-call`. Double-click `install.cmd` in that folder. If you prefer PowerShell, `powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1` in the folder does the same. Do not move the folder after installing; if you do, run the installer again.

## What the installer asks

1. **The language, first:** `1` = Korean, `2` = English (Enter alone = Korean). This sets the installer text, the text on the phone call page and the PC call window, the assistant's voice (a Korean male or a US English male voice), speech recognition and the phrases the assistant speaks. You can change it later under Settings on the phone call page or with `language` in `settings.json`.
2. **Python and Claude Code.** If Python 3.12 or newer is missing, it tells you what to install and stops; install it and run the installer again. If Claude Code is missing, it shows the command that installs it and asks whether to continue without it; if you continue, it shows at the end the registration command to run yourself.
3. It installs the packages it needs into `.venv` inside the folder. This takes a few minutes.
4. With an NVIDIA graphics card, it asks whether to install the extra graphics-card packages (about 1 GB). Enter alone means no; yes is recommended if you have an NVIDIA card.
5. **Names:** the assistant's name, how it addresses you, and the wake word that wakes a call on standby. The defaults of the chosen language are shown in square brackets (English: "Assistant" and "boss"; Korean: "비서" and "대표님"; the wake word defaults to the name), and Enter alone keeps them. If you name it "Jarvis" and choose "sir", the phone page title and the home-screen app name become "Jarvis", and calls begin with "Yes, sir. Go ahead." The language and these three questions come only on the first install. To change them later, use Settings on the phone call page ([phone call setup, step 7](phone-calls.md#7-change-settings-from-the-phone)) or [`settings.json`](settings.md).
6. If a `voice-call` server is already registered in Claude Code, it asks whether to register it again so that it points to this folder.
7. Whether to install the call skill (`/call`). Answer yes. If a skill with the same name already exists, it asks separately and moves the existing folder aside under a new name instead of deleting it.
8. Whether to start the phone bridge automatically when you sign in to Windows: yes if you will call from your phone, no if you will only call from the PC. It may then offer to start the bridge right away.
9. At the end it prints the Tailscale command for phone calls. It does not run it.

## After installing

Close every open Claude Code window (VS Code too) and open it again. The voice-call server the installer registered appears only after that restart.

You can run the installer as often as you like. It keeps the settings and records that already exist, and replaces an existing Claude Code registration or call skill only if you answer yes.

## What has been tested

Two isolated installs have been run so far, both on Python 3.14.3; the installer warns that it was tested with Python 3.12 and carries on. The first, on 1 December 2026, ran in a separate folder with a temporary user folder on the author's PC, took about three minutes and ended with exit code 0: the packages, the settings files, the Claude Code registration and the skill copy were all in place, the program loaded, and the free voice made one sentence. The second ran on 2 December 2026 on the current, unreleased files through `install.ps1` in a clean user profile and ended with exit code 0 after 208 seconds: the call server answered the MCP handshake with its two tools (`converse`, `voice_status`), and the phone bridge served its page on a non-default port. Neither install included the graphics-card packages, the second had no Claude Code login, and no real call has been made with an installed copy. Phone calls have not been tested with this package. The full record is in [CHECKLIST.md](../../CHECKLIST.md).
