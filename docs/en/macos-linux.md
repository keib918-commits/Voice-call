# macOS and Linux

English | [한국어](../ko/macos-linux.md) · [Back to the README](../../README.md)

Windows is the main system, and it is the only one the author has made real calls on. macOS and Linux have been prepared so that the same program can run there. **Nothing has ever been run on macOS.** Linux has had one test run in WSL2 (Ubuntu 24.04), and no real call was made then either (see "What was tried on Linux" below). If you get stuck, start with "The three most likely sticking points" below.

## What has been prepared

- `install.sh` / `uninstall.sh`: shell scripts that do the same as the Windows installer and uninstaller (language question first, a check for Python 3.12 or newer, `.venv`, packages, the setup questions, the token, the Claude Code registration or the command for it, copying the call skill). Run `sh install.sh` in the folder (or run `chmod +x install.sh uninstall.sh` once, then `./install.sh`).
- System packages are listed, not installed. Linux: PortAudio (Debian and Ubuntu `libportaudio2`, Fedora `portaudio`) and tkinter for the call window (`python3-tk` / `python3-tkinter`). On Ubuntu, install `python3.12-venv`, which creates the virtual environment, first as well. If no sound device shows up at all (as on WSL), install `libasound2-plugins`. macOS: nothing extra with the Python from python.org; with Homebrew's Python, `python-tk@3.12`. The FFmpeg libraries come inside the PyAV package, so usually nothing else is needed.
- The installer does not set up the phone bridge to start at sign-in. It prints text you can use as it is instead: a systemd user service file on Linux, a launchd plist file on macOS, together with the commands to save and register it. It also shows the command to start the bridge once, right now, and asks whether to start it.
- Everything that differs between operating systems is in one place, `app\vc_platform.py`: sound playback (Windows' own playback on Windows, sounddevice elsewhere), watching for a disconnected speaker (Windows only, off on other systems), starting programs without a window, finding Claude Code, and the call window's font and title bar. The call window is opened by `app/show_window.py`.
- Update with `sh update.sh` and uninstall with `sh uninstall.sh` ([Update](update.md), [Uninstall](uninstall.md)).

## The three most likely sticking points

1. The macOS microphone permission: on the first call, macOS asks whether the app that runs Claude Code (Terminal or VS Code) may use the microphone. Click "Allow". If you already refused, turn that app on under System Settings > Privacy & Security > Microphone, and restart the app.
2. PortAudio/ALSA on Linux: `sounddevice` may not find the PortAudio library (install the packages above), or the microphone and speaker may be picked up as the wrong devices. List the devices with `.venv/bin/python -m sounddevice` and put the numbers into `input_device` / `output_device` in `settings.json`. On systems that use PulseAudio or PipeWire, the `pulse` or `default` device is usually the right one.
3. A Mac has no CUDA: speech recognition always runs on the processor with the small model (`small`). A sentence can take a few seconds; if it is slow, change `stt_model_cpu` to `"base"`. To use an NVIDIA graphics card on Linux, install the graphics-card packages. The program loads the CUDA libraries installed by pip itself, so you usually do not need to touch `LD_LIBRARY_PATH`. Only the library loading has been checked; recognition on a graphics card has not been run. If the graphics card is still not used, try adding the pip CUDA library folders (`.venv/lib/python3.12/site-packages/nvidia/*/lib`) to `LD_LIBRARY_PATH`.

## What was tried on Linux

One run on 1 December 2026, in WSL2 on a fresh Ubuntu 24.04 (Python 3.12, a normal user, no Claude Code login). Sound and windows came only through WSLg.

- Worked: `sh install.sh` from start to finish (the problem where a half-made `.venv`, left by a first attempt that failed without `python3.12-venv`, was reused is fixed); loading the whole program after installing `libportaudio2` and `python3-tk`; the basic answers of the voice-call server that Claude Code talks to; the phone bridge (the page and the project list served, unknown addresses and requests without the token refused); the systemd user service the installer printed (it passed the check and came back by itself after the distribution restarted); one sentence from the free voice; speech recognition on the processor (the `tiny` model wrote that sentence back word for word); `update.sh` refusing while the bridge ran, and stopping with the installation unchanged without a network and on HTTP 404; `uninstall.sh` removing the skill, `data`, the settings and `.venv`.
- Seen only through WSLg: sound devices showed up only after installing `libasound2-plugins`, as one PulseAudio device. The call window opened, but the minimal image had no Korean font. This was not a test of a real sound card.
- Not tried: a real call (`/call`, which needs a Claude Code login); a real sound card, microphone and speakers (ALSA hardware devices, native PipeWire, Bluetooth); speech recognition on a graphics card; phone calls through Tailscale; the systemd service across a real desktop sign-out and sign-in; the call window and Korean text on a GNOME or KDE desktop; Fedora package names; Python 3.13 / 3.14.

## Known open issues

- `uninstall.sh` does not stop a systemd service you registered yourself; it only shows the commands that remove it. If you do not run them, the service keeps trying to start again.
- Three installer messages still mention "PowerShell", Notepad and `install.ps1` on Linux. Read them as your terminal, your text editor and `install.sh`.
- When GitHub answers with 404, the update command says it could not connect.
- `bridge_projects.example.json` contains only Windows example paths.
