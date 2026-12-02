# Changelog

## Unreleased

- Phone page: the project list can follow a folder. With `"auto_projects": {"root": ..., "marker": "CLAUDE.md",
  "exclude": [...]}` in `bridge_projects.json`, every folder directly under the root that contains the marker file
  is offered under its folder name, after the written `projects` entries; computed on each page load, so a new or
  removed project folder needs no edit and no restart. Without the key nothing changes.
- Linux, first real run (WSL2, Ubuntu 24.04): `install.sh` no longer reuses a half-made `.venv` left by a failed
  first attempt (no `python3.12-venv`), and now says which system package is actually missing and when no sound
  device is visible; `uninstall.sh` counts and removes the model weights kept in the shared Hugging Face store;
  the pip CUDA libraries are preloaded on Linux so recognition on the graphics card does not depend on
  `LD_LIBRARY_PATH` (library loading checked, no model run). Results and open points: CHECKLIST.md "Linux run".
- One-line install: `get.ps1` (Windows) and `get.sh` (macOS, Linux) fetch the latest release from GitHub, check the
  zip against `SHA256SUMS`, unpack it into `Voice-call` in the user's home folder (refused when that folder is not
  empty) and start the normal installer. They contact GitHub only, send no token and nothing about the user or the
  PC. They cannot work before the repository is public.
- Documents: a new English `README.md` is the first page and `README_KO.md` is its Korean counterpart with the same
  sections; the reference material (install details, phone calls, settings, voices, troubleshooting, macOS and
  Linux, update, uninstall) moved to `docs/en` and `docs/ko`. The messages and example files that pointed at old
  guide sections now point at these files.
- Update command: `README.md`, `docs/`, `get.ps1` and `get.sh` are now among the files an update replaces. An update
  started from 0.1.1 or older runs the old updater and does not bring `README.md` and `docs/`.

## 0.1.1

- Phone calls on Android: the voice now plays as ordinary media sound through the phone's speakers (microphone
  opened with echo cancelling off), so the phone no longer switches between earpiece and loudspeaker during a call;
  its loudness follows the media volume. `?out=call`, `?spk=0` and `?pan=l|r` on the page address for tests. The
  phone page also reloads itself when the PC serves a newer version of it.
- PC calls: when Windows' default playback device is a monitor at the start of a call (or becomes one), the voice
  goes to the built-in speakers (`fallback_speaker`) instead of into silence; the call window and the call agent
  are told.
- Speech recognition: a text made only of recognizer stock phrases ("감사합니다", "Thanks for watching" and the like)
  is treated as noise however long the sound was.
- CHECKLIST.md: the row about repository, author and licence corrected to the published state.

## 0.1.0

First public version.

- Hands-free voice call with Claude Code on Windows (`/call`): local speech recognition (faster-whisper, NVIDIA GPU
  when available, otherwise the processor), spoken answers through the free Microsoft online voice, a background
  Sonnet agent that does the talking while the main session does the work, standby and wake word, a call window with
  the live transcript.
- Optional calls from the phone over the user's own Tailscale network: phone page with call history and a small
  settings view (language, assistant name, form of address).
- Korean and English: one `language` setting for the phrases, the recognizer, the default voice and all screen text.
- The user names the assistant and chooses how it addresses them; the spoken phrases are built from that.
- Other voices with the user's own API key: Typecast, OpenAI-compatible speech servers, ElevenLabs, or any HTTP
  service described in settings; any failure falls back to the free Microsoft voice.
- Sessions run on the user's Claude subscription login only.
- macOS and Linux prepared (install / uninstall shell scripts, platform layer) but never run.
- User-started update command that installs a newer GitHub release after a SHA-256 check.
