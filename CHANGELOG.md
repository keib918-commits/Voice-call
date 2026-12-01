# Changelog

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
