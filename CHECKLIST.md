# Verification checklist

Built from the working installation on the author's Windows PC. Everything below was checked on that PC without
installing, registering or starting anything of the tool; nothing was run against the live tool. The only servers
started were fakes inside the test processes on random loopback ports: a voice server (voice providers) and a GitHub
API / release server (update command).

**Nothing was executed on macOS.** Linux was run once, on 2026-12-01, in WSL2 (Ubuntu 24.04, sound and window
through WSLg only) - see "Linux run" below. Before that the macOS/Linux parts were only syntax-checked, imported
with `sys.platform` set to "linux" / "darwin" on Windows, and their generated texts parsed.

Rounds: 1 = first build, 2 = user-chosen names and neutral defaults, phone page brought up to the live drawing,
3 = Korean / English language setting and the phone settings view, 4 = voice providers with the user's own key,
macOS / Linux preparation, 5 = user-started update command, network check, SECURITY.md / CHANGELOG.md / .gitignore.
The numbers below are the final state (all rounds together). GitHub was never contacted: the update command was
tested only against a fake release served from the test process on a random loopback port.

## Verified, and how

| Check | How | Result |
|---|---|---|
| Python files compile | `python -W error -m py_compile` on every `.py` / `.pyw` of the package (`app\`, `installer\`, `tests\`), Python 3.12 | 13 of 13 |
| Program modules import | from `app\`: `python -c "import engine, own_session"` (no audio, no server) | OK |
| **Round-3 suite** (`vc_functest3.py`, kept outside the distribution) | functions and aiohttp handlers called directly (mocked requests, no socket) on a copy of the distribution | **135 / 135** |
| - Korean and English phrase sets | all six phrases in both languages from the defaults; English closing lines contain "Ending the call"; both languages' closing lines free the call lock, the hand-back line does not; a Korean closing line still works in an English call; recognizer language per setting, "auto" = detect | pass |
| - names and wake words | renaming rebuilds every phrase; Korean quotation ending after a final consonant; a second wake word; the assistant's name always wakes; English wake word with "hey" in front | pass |
| - voices per sentence language | sentence language from its letters (digits keep the call language); default Microsoft voices ko / en; provider used only for a language it has a voice for; failure falls back to the Microsoft voice of that language | pass |
| - agent rules in both languages | no placeholder left; default call language named; "answer in the language they last spoke"; the language's phrases inside | pass |
| - phone settings route | valid save (language, name, address written, a wake word that was the old name follows, every other key - a voice key, the permission mode - unchanged, no temporary file left, new language in effect); refused with the right error and the file untouched for: unknown language, empty name, 21 characters, a line break, an invisible format character, empty address, a number, an extra key (a voice key), a list, broken JSON; 20 characters accepted; refused for a wrong Origin, no Origin, an unknown tailnet login when the login list is set, a foreign host; refused while a phone call is on, while one is starting, while a PC call holds the lock; a stale lock of a dead process does not block | pass |
| - page and bridge text | page settings injected with the language; heading / title / home-screen name = assistant name in both languages; manifest and theme colour page black; bridge status texts per language; session notes per language; the server-side text tables have the same keys in both languages | pass |
| - earlier checks kept | host / Origin / login guard, history, phone call folder, `/api/*` token rule, subscription-only rule, PC call window captions in both languages and its backdrop | pass |
| **Round-4 suite** (`vc_functest4.py`) | a fake HTTP voice server on a random loopback port inside the test process | **60 / 60** |
| - provider request shapes | typecast (path, X-API-KEY, voice id, text, language, wav); openai_compatible (`/audio/speech`, Bearer key, model / voice / input / response_format; no Authorization header to a keyless local server; no OpenAI key taken from the environment by default); elevenlabs (`/v1/text-to-speech/<voice, URL-encoded>`, xi-api-key, text / model_id); custom_http (object template and text template filled with quotes, a newline, a backslash and Korean - JSON stays valid and the server receives the exact text; `{key}` only in headers / URL; GET with URL-encoded placeholders; base64 audio at a JSON path with a list index; a data: URL with url-safe base64) | pass |
| - provider refusals | wrong JSON path, JSON answer without a path, a line break in a header, method DELETE; URL rule (https, or http only to 127.0.0.1 / localhost / ::1; plain http to another host and ftp refused); a template that needs a voice or a key without one is "not ready" | pass |
| - fallback to the Microsoft voice | HTTP 500 (openai_compatible and typecast), a 4-second answer with a 2-second limit, a missing key (no request sent at all), a refused connection; a working provider is used without fallback | pass |
| - no key in any log line | every log record of the whole run captured; the test key appears in none; failures were logged; the voice signature (cache tag) and `voice_status` output contain no key and no URL query | pass |
| - platform layer | static check: winreg / winsound / msvcrt imports and `windll` uses exist only in `vc_platform.py`, none at module level, each inside a function that tests `IS_WIN`; no PowerShell call in the Python program except the Windows window command in newcall.py | pass |
| - import as another system | every module (`vc_platform`, `vc_settings`, `voices`, `engine`, `own_session`, `newcall`, `show_window`, `phone_bridge`, `server`) imported in a child process with `sys.platform` set to "linux", then "darwin", and stub `winreg` / `winsound` / `msvcrt` modules that raise on import placed first on the path; the non-Windows answers of the platform functions checked | pass (both) |
| - macOS / Linux helper | language codes; messages; systemd unit for a path with a space, `%` and quotes (sections, quoted ExecStart, `%%`, escaped quotes); launchd plist parsed back with `plistlib` (label, program arguments, RunAtLoad); settings from the example (never overwritten, same keys); token made once; skill text with the install folder | pass |
| - requirement markers | every line of both requirement files parsed with `packaging`; markers evaluated for win32 / linux / darwin: pywin32 and colorama on Windows only, GPU packages on Windows and Linux only | pass |
| **Round-5 suite** (`vc_functest5.py`) | the update command against a fake GitHub API and release served from the test process on a random loopback port (the API base comes from the test-only environment variable named in `installer/updater.py`); each case on a fresh copy of the package with a user's settings.json (with a key), bridge_projects.json, update_source.json, call records and token | **45 / 45** |
| - newer version, good checksum | exit 0; VERSION, a changed file and a new file in place; a file that is no longer in the package removed; the old versions of all replaced / removed files in `data/backup/0.1.0/`; settings.json, bridge_projects.json, update_source.json and every file under data/ byte-identical; the zip's own settings.json, update_source.json and data/ entries NOT copied; no temporary file left; terminal control codes stripped from the release notes; exactly three requests (API, SHA256SUMS, zip) with only Host / User-Agent "voice-call-updater" / Accept / Accept-Encoding / Connection headers, no token; the user's key in no request; running it again says "same version" | pass |
| - refusals, installation byte-identical afterwards | checksum mismatch, missing SHA256SUMS, missing zip, `..` entry, nested `a/../../..` entry, drive-letter entry (nothing written outside the temporary folder), VERSION inside the zip differing from the release, a redirect to a non-GitHub host and a download URL outside GitHub (the foreign host never contacted); a redirect between allowed addresses is followed | pass |
| - nothing to do | same version, older version, the user answering no (exit 2, no download); the placeholder `OWNER/NAME` (explained, exit 2, **no request at all**); an invalid repo value (no request) | pass |
| - busy | a fresh call lock of a running process, a listener on the bridge port: exit 3, nothing changed | pass |
| - failure while replacing | a read-only package file makes the swap fail half way: exit 1, every replaced file put back, the backup folder removed again, installation byte-identical | pass |
| - helpers | URL rule outside test mode (only https to api.github.com, github.com and GitHub's download hosts; loopback http, look-alike hosts and file: refused); version parsing and ordering; SHA256SUMS parsing; the test-only override is labelled in the code; the never-touched list | pass |
| - `update.ps1` end to end | with a bare `.venv` in the copy: updated, exit 0, the installer not run (answer "no" / end of input, no package installed); refuses with exit 3 while a process whose command line contains the copy's `app` folder runs | pass |
| Network check (`tests/check_network.py`, shipped) | scans every code file and the message / example JSON files for network primitives, URLs and telemetry names; allowed: own bridge on 127.0.0.1, the configured voice service, the faster-whisper model download, GitHub only in the updater, the phone page's own origin, PyPI only through pip in the installers, plus four URLs only printed as install instructions | clean on the package; **13 / 13** planted violations caught (urllib call in server.py, page fetch to another site, protocol-relative `//host`, external script tag, a telemetry name, Invoke-WebRequest, curl, plain-http GitHub, a GitHub URL outside the updater, a socket outside the updater, the bridge on 0.0.0.0, `import requests`, an unknown URL in a message file) |
| Installer language branch (Windows) | `ConvertTo-LangCode`, `Get-SettingsLang`, `New-SettingsText`, the JSON helpers and `Read-Messages` extracted from install.ps1 by the PowerShell parser and run (nothing else of the installer ran): 8 answers mapped, both message files same keys, English defaults, settings written for both languages and read back by the program (English / Korean greeting, wake word = name, all keys kept) | 15 / 15 and 2 / 2 |
| Phone page string tables | node: the Korean and English tables have the same 63 keys, no empty text, every key the page uses exists, no Hangul in the English table except the deliberately bilingual settings label | pass |
| Phone page script | page script extracted and checked with `node --check`; every element id used by the script exists | exit 0; 27 ids, 0 missing |
| PowerShell scripts | `[System.Management.Automation.Language.Parser]::ParseFile` on install.ps1, uninstall.ps1, update.ps1, show_transcript.ps1 (Windows PowerShell 5.1) | 0 errors each |
| Shell scripts | `sh -n` and `dash -n` on install.sh, uninstall.sh and update.sh (Git Bash on this PC); grep for common bashisms; LF line endings | OK; 0 CR bytes |
| ASCII-only Windows scripts | byte scan of the 7 `.ps1` / `.cmd` files; `.cmd` files CRLF; update.cmd keeps its whole command on one line (cmd.exe reads batch files line by line while the update may replace it) | 0 non-ASCII bytes |
| Installer messages | both files 128 keys (130 after the Linux run of 2026-12-01); every key used by install.ps1 / uninstall.ps1 / update.ps1 / install.sh / uninstall.sh / update.sh / installer/updater.py exists in both; no unused key; every message formats | pass |
| JSON files | settings.example.json, bridge_projects.example.json, update_source.json, messages.ko.json, messages.en.json | all parse (76 / 5 / 2 / 128 / 128 keys; 130 / 130 after the Linux run) |
| No owner data | grep of the whole folder for the owner's user name, drive path, Tailscale host name, project names, account mail, phone serial, the old launcher's name, the old persona names, the old system-bar colour, `sk-`, `tc_` + 20 hex, 32+ character key-like runs; e-mail addresses; IPv4 addresses | only harmless hits: comment separator lines, a Windows property GUID, long identifiers, a systemd unit path in the messages, `float32` containing "t3", placeholder example paths, this table's own list of search terms; **no e-mail address**; the only IPv4 address is 127.0.0.1 (the two other four-part numbers, 12.9.2.10 and 9.28.1.4, are the version pins of the NVIDIA packages) |
| Repository, author and licence (published state) | `update_source.json` names the GitHub repository the releases come from (its OWNER/NAME value is the only place an account name appears); `LICENSE.md` holds FSL-1.1-MIT with the notice "Copyright 2026 Voice-call authors"; no personal name, e-mail or repository URL anywhere | confirmed by grep and listing |
| Nothing secret shipped | no `bridge_token.txt`, no `data\`, no logs, no call records, no settings.json, no keys; `.gitignore` lists settings.json, bridge_projects.json, data/, .venv/, `__pycache__/`, `*.log` and editor / OS clutter | confirmed by listing and grep |

## Linux run (2026-12-01, after 0.1.1 - WSL2, fresh Ubuntu 24.04, Python 3.12, a normal user, no Claude Code login)

Run on the 0.1.1 tree; the fixes it led to are in the working tree after 0.1.1 (CHANGELOG "Unreleased").

| What | Result |
|---|---|
| `sh install.sh` on a fresh Ubuntu | **failed as shipped**: without `python3.12-venv` the venv step fails and leaves a half-made `.venv` that every later run reused ("No module named pip"). Fixed (pip check before reuse, `venv --clear`); with the fix: exit 0 in 23 s, also over a broken `.venv` |
| Line endings / modes | `.sh` files LF; not executable in git (README says `sh install.sh`) |
| Imports on real Linux | all 10 modules, after `libportaudio2` and `python3-tk` |
| MCP server over stdio | `initialize`, `tools/list`, `voice_status` answered; `converse` not called |
| Phone bridge | `/projects`, the page, the manifest served on a test port; foreign Host and missing token refused (403); the printed systemd user unit passes `systemd-analyze --user verify`, runs, and came back by itself after a restart of the distro |
| Free voice, no key | one sentence synthesized (2.45 s) |
| Recognition on the processor | `tiny`: the synthesized sentence came back word for word |
| Sound devices | **WSLg only**: no device until `libasound2-plugins` was installed, then one PulseAudio device; silent playback and a 1 s capture opened. Not a test of a real sound card |
| Call window | **WSLg only**: the tkinter window started and was viewable; no Korean font on the minimal image (glyphs not looked at) |
| GPU libraries | discovery only, no model loaded: the pip CUDA wheels are not found without `LD_LIBRARY_PATH`; `add_nvidia_dll_dirs()` now preloads them on Linux and `dlopen` then succeeds |
| `update.sh` | refuses while the bridge runs; clear failure without network and on HTTP 404; installation byte-identical afterwards |
| `uninstall.sh` | removes skill, data, settings, `.venv`; left the model weights (about 73 MB in the shared Hugging Face store, announced as 3 MB) - fixed for stores that keep a `.refs` file (that condition was tightened after the run and not run again) |

Open after this run: the uninstaller leaves an enabled systemd unit that then restart-loops (it only prints the
removal command); three installer messages still say "PowerShell", "메모장" and `install.ps1` on Linux; an HTTP 404
from GitHub is worded as "could not connect"; `bridge_projects.example.json` has only Windows example paths.

## NOT verified (could not be done here)

- **Anything on macOS.** The shell installer there, the launchd plist, CPU-only recognition on a Mac, the
  microphone permission.
- **Linux beyond the run above.** A real sound card, microphone and speakers (ALSA hardware devices, native
  PipeWire, Bluetooth); a real call (`claude mcp add`, `/call`, the skill flow - needs a Claude Code login);
  recognition on the graphics card (no model was loaded); the phone path through Tailscale; the systemd unit
  across a real desktop sign-out and sign-in; the window on a native GNOME / KDE desktop and Korean glyphs;
  Fedora package names; Python 3.13 / 3.14.
- **A clean install on another Windows PC.** install.ps1 was not run; the language and name questions (Read-Host
  with Korean input) were not answered for real.
- **The pinned versions installing on a fresh Python from PyPI** (they come from a working environment built with
  uv). Python 3.13+ not tried.
- **A real voice call with the distribution copy** (no audio was started), including how well the recognizer hears a
  short default wake word ("비서", "Assistant").
- **Real voice services.** Only `edge` and `typecast` ever produced sound for the author, and that in the original
  tool. `openai_compatible`, `elevenlabs` and `custom_http` were built from their published request shapes and tested
  only against the fake loopback server. `en-US-GuyNeural` was chosen as a long-standing English voice; the current
  edge-tts voice list could not be fetched offline.
- **The phone path end to end**, including the settings view on a real phone and the page reload after saving.
- **Permission mode `auto` and the model aliases on other Claude plans.**
- **The PC call window on screen** (rendered to memory only).
- **edge-tts** availability over time (it uses an unofficial Microsoft endpoint).
- **The update command against real GitHub.** The repository is private and GitHub was not contacted by the update command: the real API answer,
  GitHub's actual redirect from the release page to its download host (the host list in `installer/updater.py` is
  from GitHub's documented behaviour, not observed here), rate limits for unauthenticated requests, proxies and
  corporate TLS inspection were not tried. `update.cmd` was not double-clicked (it pauses); `update.sh` was only
  syntax-checked. Re-running the installer after an update was not exercised (the test answered "no").


## 추가 확인 (2026-12-01, 배포 직전 - 만든 사람 쪽 검수)

- 설치 시험 1회: 배포판을 임시 폴더에 복사하고 사용자 폴더를 임시 폴더로 바꾼 상태에서 `install.ps1` 을 처음부터 끝까지 실행(답: 한국어, 그래픽 카드용 패키지 아니오, 이름·호칭·호출어 기본값, 스킬 예, 자동 시작 아니오). 약 3분, 종료 코드 0, Python 3.14.3, 패키지 63개, settings.json·토큰·Claude Code 등록·스킬 복사 완료, 설치본에서 모든 모듈 불러오기와 무료 음성 한 문장 합성 성공.
- 그 시험에서 찾아 고친 것: 시작프로그램 폴더를 찾지 못하면 7단계에서 오류가 나던 것(건너뛰도록 수정). 수정 뒤에는 문법 검사만 했고 설치를 다시 돌리지는 않았음.
- 두 기본 목소리 이름(`ko-KR-InJoonNeural`, `en-US-GuyNeural`)이 edge-tts의 실제 목록에 있음을 확인.
- 안내서 전체를 읽고, 안내서가 말하는 화면 문구·설정 이름·기록 파일 이름 20개가 코드에 실제로 있는지 대조(전부 있음). 고친 곳: `tts` 설명, 목소리 목록 확인 문장, 안드로이드 홈 화면 추가 메뉴 이름, 설치 시험 사실, 새 판을 받는 방법.
- 여전히 하지 못한 것: 설치본으로 하는 실제 통화, 그래픽 카드용 패키지 설치, 이 배포판으로 하는 폰 통화, 다른 PC, macOS·Linux 전부, 무료 음성과 Typecast 외 서비스의 실제 호출.


## 0.1.1

Only the checks below were run for this version (on the same Windows PC; Python 3.14, and 3.12 for the engine
import; Node 24). No call was made, no server was started and the installer was not run again.

| Check | How | Result |
|---|---|---|
| Python files compile | `python -W error -m py_compile` on the changed files `app\engine.py`, `app\vc_platform.py`, `app\vc_settings.py` | 3 of 3 |
| Default playback device query | `vc_platform.default_output_name()` on this PC, from the main thread and from a worker thread | a device name came back in both; 11 to 25 ms per call in-process, 0.19 s for the whole command including Python start-up |
| Default-output check (state walk-through) | `engine` imported in a Python environment with the program's packages (no audio started); the Windows query, the endpoint list and the state-file writer replaced by stand-ins; in Korean and English: monitor default at call start (flag, agent note, window alert), no repeat while unchanged, a speaker lost while the default is a monitor (lost-speaker alert shown), the default back to a speaker with the speaker still lost (note, lost-speaker alert kept, flag cleared), the speaker back (alert cleared), a monitor default carried into the next call (reported again), `speaker_watch` false (nothing judged) | 22 / 22 |
| Noise filter | `is_noise` taken from `app\engine.py` and run on 14 cases: Korean and English stock phrases of 5 to 8 seconds are noise ("감사합니다. 감사합니다.", "Thank you. Thanks for watching!", "Subtitles by the Amara.org community", ...); a stock phrase followed by a request is not ("감사합니다 그런데 파일 좀 열어줘", "thank you, now open the file"); ordinary short requests are not | 14 / 14 |
| Phone page script | inline script extracted and checked with `node --check` | exit 0 |
| Phone page string tables | node: the Korean and English tables have the same 69 keys (6 new: sound-output notes), no empty text, every key the page uses exists, every new note goes through the tables, no Hangul in the English table except the bilingual settings label; 27 element ids, 0 missing | pass |
| Network check | `python tests/check_network.py` (the page's new reload check reads `/` of its own origin) | clean, exit 0 |

NOT verified for 0.1.1:

- **A real phone call with the changed page**: where the voice comes out on an Android phone (media sound, media
  volume), earphones connected or removed during a call, `?out=call`, `?spk=0`, `?pan=l|r`, the page reloading
  itself after an update, and that iPhone / Safari behaves as before.
- **A real PC call with a monitor as Windows' default playback device** (the built-in speakers taking over, the call
  window warning, the note to the call agent) - only the stand-in walk-through above.
- **The noise filter on real recordings.**
- **macOS and Linux** (`default_output_name()` returns "" there without doing anything; not run).
- **The installer with this version.**


## After 0.1.1 (2026-12-02) - one-line install, second isolated install

Checks actually run:
- **`get.ps1` / `get.sh` against a fake GitHub on 127.0.0.1** (the scripts' test hook, the real 0.1.1 zip and
  `SHA256SUMS`), with the installer NOT started (`VOICE_CALL_GET_NO_INSTALL=1`), under Windows PowerShell 5.1
  (`irm ... | iex`), Git Bash `sh`, and dash in a fresh WSL2 Ubuntu 24.04: success (45 files and 5 folders
  byte-identical to the zip, temporary folder gone); wrong hash, missing `SHA256SUMS`, tag and `VERSION` mismatch,
  `..` path in the zip, redirect to a non-GitHub address - all stop with exit 1, nothing installed; non-empty
  folder - exit 2, nothing changed, no request sent; closed port and 404 - clear message; a test-hook value other
  than `http://127.0.0.1:<port>` is ignored. Launching the installer was checked with a stub `install.ps1` /
  `install.sh` only (exit code passed through; on Linux the stub got a terminal on stdin under `curl | sh`).
- **`tests/check_network.py`** allows the network commands of `get.ps1` / `get.sh` for GitHub only; 19 forbidden
  changes made to scratch copies all fail it.
- **Second isolated install** of the current files: `install.ps1` from start to finish in a copy of the package with
  the user profile redirected to an empty folder (answers: Korean, no graphics-card packages, default name, form of
  address and wake word, skill yes). 208 s, exit code 0, Python 3.14.3 (the installer warns it was tested with 3.12
  and goes on), 63 packages. Then: `pip check` clean, all program modules import, the MCP server answers a stdio
  handshake (tools `converse`, `voice_status`), `claude mcp list` shows it connected, the `/call` skill is in the
  redirected profile, the bridge serves its page and project list on a non-default port. No Startup shortcut (the
  redirected profile has no Startup folder).
- **Recognizer choice without CUDA libraries** (2026-12-02, after the commit of the items above): in the isolated
  install on a PC with an NVIDIA card and no graphics-card packages, `load_whisper` with `stt_device: "auto"`
  loaded `small on CPU` and the model store held only that model (464 MB) - the large GPU model was not
  downloaded. The same check returns true in an environment that has the CUDA wheels (after
  `add_nvidia_dll_dirs`). Not run: Linux, and a system-wide CUDA install found through `PATH`.

NOT verified:
- The two one-line commands against real GitHub (the repository is private): the real `releases/latest` answer, the
  host GitHub redirects downloads to, raw.githubusercontent.com serving the scripts, the 403 rate-limit message.
- The one-line route followed by the real installer on a clean machine; PowerShell 7; macOS; a host without a
  console (PowerShell ISE); BusyBox `unzip`. In WSL the unzip step used a stand-in because the stock image has no
  `unzip` (the script stops there and names the missing tool).
- A call with an installed copy: no login was done in the redirected profile, so no `/call` was made.
- The installer's "Startup folder not found" warning is printed in English during a Korean install.

## 0.1.2 (2026-12-03) - first real call of an installed copy

Checks actually run:
- **First call of an installed copy (Windows 11, isolated install, Claude Code signed in with a subscription).** The
  0.1.1 files hung at the first tool call; reproduced with a plain MCP stdio client (`voice_status` did not return
  in 25 s) and located with a stack dump (numpy import under a blocked stdin read). With the fix the call returns
  (3 of 3 runs), `tests/check_mcp_first_call.py` passes, and a model load under the same conditions works.
- **Whole calls with the installed copy** (`/call` typed in Claude Code, English settings): greeting, question and
  answer, a spoken order that the main session carried out (a typo fixed in a file), "End call." - the call window
  showed every line. Recognition on the graphics card (large-v3-turbo) after the graphics-card packages were added.

NOT verified:
- Recognition of English spoken across a room into a laptop microphone was poor in these calls ("files" heard as
  "fire is", a first sentence lost while the CPU model loaded). A headset, or the graphics-card model, is the
  practical answer; the package does nothing about it yet.
- A short Windows sound plays about a second after a call starts on the test PC; its source was not found.
- `tests/check_mcp_first_call.py` on macOS and Linux (the hang was Windows-only; not run there).
- The installer run again with the 0.1.2 files; phone calls with 0.1.2.
