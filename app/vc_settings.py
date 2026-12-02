r"""Paths, settings and the two languages (Korean / English) of the voice-call tool.

Folder layout (the install folder is wherever the user unpacked the tool):

    <install>\app\            program files (this file)
    <install>\settings.json   the user's settings (created by install.ps1 from settings.example.json)
    <install>\bridge_projects.json   projects and models offered on the phone page
    <install>\data\           everything the tool writes: call records, logs, bridge token, call lock, state
    <install>\.venv\          the Python environment made by install.ps1

settings.json is read again on every call, so a change takes effect on the next spoken turn. Missing or empty keys
fall back to DEFAULTS and to the defaults of the chosen language. The file may be saved with or without a
byte-order mark (Notepad does either).

`language` ("ko" or "en") decides, together: the default name and form of address, the spoken phrases built from
them, the recognizer's language, the default voice, the phone page's and the call window's text, and the language
the call agent speaks by default (it still answers in the language the user last spoke).
"""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import time
import unicodedata
from pathlib import Path

import vc_platform

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
DATA_DIR = ROOT_DIR / "data"
CALLS_DIR = DATA_DIR / "calls"
SETTINGS_FILE = ROOT_DIR / "settings.json"
SETTINGS_EXAMPLE = ROOT_DIR / "settings.example.json"
PROJECTS_FILE = ROOT_DIR / "bridge_projects.json"
PROJECTS_EXAMPLE = ROOT_DIR / "bridge_projects.example.json"
TOKEN_FILE = DATA_DIR / "bridge_token.txt"
LOCK_FILE = DATA_DIR / "call.lock"

log = logging.getLogger("voice-call")

LANGS = ("ko", "en")

DEFAULTS: dict = {
    # --- language and who is talking ------------------------------------------------------------------------------
    "language": "ko",                    # "ko" or "en" - see the module text above
    "assistant_name": "",                # empty = the language's default ("비서" / "Assistant")
    "user_title": "",                    # how the assistant addresses the user; empty = "대표님" / "boss"
    "wake_words": [],                    # words that wake a call from standby; the assistant's name always does too
    # The phrases below are built from the language, assistant_name, user_title and the first wake word when they are
    # empty (see PHRASES), so changing only the name or the language keeps the speech consistent. A non-empty value
    # is used as written.
    "greeting": "",                      # first sentence of every call
    "wake_reply": "",                    # answer to the wake word said alone
    "standby_announce": "",
    "handoff_phrase": "",                # said before the main session does the work
    "closing_phrase": "",
    "idle_closing_phrase": "",
    # A spoken line said WITHOUT waiting for an answer that contains this text ends the call and frees the one-window
    # call lock. "통화를 종료" and "Ending the call" are always accepted as well; empty = the language's marker.
    "end_marker": "",
    # --- voice (speech output) - see voices.py ---------------------------------------------------------------------
    # Every sentence is spoken in the voice of its own language (Korean or English, decided from its letters).
    # A provider that is not set up for that language, or whose request fails, is replaced for that sentence by the
    # free Microsoft voice of that language. Keys: <provider>_api_key, or the environment variable named in
    # <provider>_api_key_env. Keys are never logged and never reach the phone.
    "tts": "edge",                       # edge | typecast | openai_compatible | elevenlabs | custom_http
    "tts_timeout_s": 20,                 # how long one sentence may take before the Microsoft voice takes over
    "edge_voice_korean": "",             # empty = ko-KR-InJoonNeural (see EDGE_VOICES)
    "edge_voice_english": "",            # empty = en-US-GuyNeural
    "edge_rate": "+8%",
    # typecast
    "typecast_api_key": "",
    "typecast_api_key_env": "TYPECAST_API_KEY",
    "typecast_voice_id_korean": "",      # tc_... id of the voice for Korean sentences
    "typecast_voice_id_english": "",     # tc_... id of the voice for English sentences
    "typecast_model": "ssfm-v30",
    "typecast_tempo": 1.0,               # 0.5 .. 2.0
    "typecast_pitch": 0,                 # -12 .. +12 semitones
    "typecast_emotion": "smart",         # "smart" or a preset: normal, happy, sad, angry, whisper, toneup, tonedown
    "typecast_url": "https://api.typecast.ai/v1/text-to-speech",
    # openai_compatible: OpenAI's speech API, or any server with the same shape (often a local one, often keyless)
    "openai_base_url": "https://api.openai.com/v1",
    "openai_api_key": "",
    "openai_api_key_env": "",            # e.g. "OPENAI_API_KEY"; empty on purpose, so no key goes to a local server by accident
    "openai_model": "tts-1",
    "openai_voice_korean": "onyx",
    "openai_voice_english": "onyx",
    "openai_format": "mp3",
    # elevenlabs
    "elevenlabs_base_url": "https://api.elevenlabs.io",
    "elevenlabs_api_key": "",
    "elevenlabs_api_key_env": "ELEVENLABS_API_KEY",
    "elevenlabs_model": "eleven_multilingual_v2",
    "elevenlabs_voice_id_korean": "",
    "elevenlabs_voice_id_english": "",
    # custom_http: any other service, described here (see docs/en/voices.md for a worked example)
    "custom_url": "",                    # may contain {text} {language} {voice} {key} (URL-encoded)
    "custom_method": "POST",             # GET, POST or PUT
    "custom_headers": {},                # values may contain {key}
    "custom_body": {},                   # JSON template; {text} {language} {voice} are filled in, JSON-escaped
    "custom_audio_json_path": "",        # empty = the answer is the audio; else e.g. "data.audio" (base64 in JSON)
    "custom_api_key": "",
    "custom_api_key_env": "",
    "custom_voice_korean": "",
    "custom_voice_english": "",
    # --- speech recognition ---------------------------------------------------------------------------------------
    "stt_language": "",                  # empty = same as language; "auto" = detect the language of every sentence
    "stt_device": "auto",                # "auto" = NVIDIA GPU when it works, otherwise CPU; or force "cuda" / "cpu"
    "stt_model_gpu": "large-v3-turbo",
    "stt_model_cpu": "small",
    "stt_extra_words": [],               # names and terms the recognizer should expect (project names, people)
    # --- listening ------------------------------------------------------------------------------------------------
    "silence_ms": 900,                   # trailing silence that ends a sentence
    "min_speech_ms": 200,                # shorter sounds are ignored
    "listen_timeout_s": 45,              # silence before the call goes to standby
    "standby_minutes": 15,               # standby length on a PC call before the assistant is told [무응답]
    "standby_minutes_phone": 10,
    "max_utterance_s": 120,
    "vad_aggressiveness": 2,             # 0..3, higher ignores more background noise
    "post_speech_discard_ms": 350,       # microphone audio ignored right after the voice stops (echo tail)
    "lead_silence_ms": 150,              # silence played before the voice
    "wake_lead_ms": 900,                 # longer silence before the first sentence (wakes a Bluetooth speaker)
    "tail_silence_ms": 400,
    "beep": False,                       # a short tone before listening
    "input_device": None,                # None = Windows default microphone; or a device number / name
    "output_device": None,               # None = Windows default speaker
    "speaker_watch": True,               # during a PC call, notice when a speaker (e.g. Bluetooth) disconnects
    "fallback_speaker": "Realtek",       # part of the name of the built-in speaker used when that happens
    # --- phone bridge ---------------------------------------------------------------------------------------------
    "bridge_port": 3791,
    "phone_permission_mode": "auto",     # permission mode of the Claude Code session a phone call starts
    "phone_allowed_logins": [],          # Tailscale login names allowed to use the phone page; empty = anyone in your tailnet
    "phone_extra_hosts": [],             # extra host names allowed besides 127.0.0.1, localhost and *.ts.net
    "claude_path": "",                   # full path of claude.exe if it is not found automatically
}

# Defaults that depend on the language (used when the setting is empty).
LANG_DEFAULTS = {
    "ko": {"assistant_name": "비서", "user_title": "대표님", "end_marker": "통화를 종료"},
    "en": {"assistant_name": "Assistant", "user_title": "boss", "end_marker": "Ending the call"},
}

# Free Microsoft online voices (edge-tts), one male voice per language. en-US-GuyNeural is a long-standing en-US
# neural voice; the current voice list could not be fetched when this was written (no network), see docs/en/settings.md.
EDGE_VOICES = {"ko": "ko-KR-InJoonNeural", "en": "en-US-GuyNeural"}
_EDGE_KEYS = {"ko": "edge_voice_korean", "en": "edge_voice_english"}


def sentence_lang(sentence: str, default: str = "ko") -> str:
    """"ko" when at least a third of the letters are Hangul, "en" when there are letters but fewer Hangul;
    a sentence without letters (numbers only) keeps the call's language."""
    letters = sum(ch.isalpha() for ch in sentence or "")
    if not letters:
        return default if default in LANGS else "ko"
    return "ko" if sum("가" <= ch <= "힣" for ch in sentence) * 3 >= letters else "en"


def edge_voice(cfg: dict, lang: str) -> str:
    """The free Microsoft voice for sentences in `lang`: the user's setting, else the default."""
    return str(cfg.get(_EDGE_KEYS[lang]) or "").strip() or EDGE_VOICES[lang]


# Always accepted as "this line closes the call", whatever the language and end_marker.
BUILTIN_END_MARKERS = ("통화를 종료", "ending the call")


def _quote_particle(word: str) -> str:
    """Korean quotation ending for a name: "비서라고", but "자비슨이라고" after a final consonant."""
    last = (word or " ")[-1]
    if "가" <= last <= "힣" and (ord(last) - 0xAC00) % 28:
        return "이라고"
    return "라고"


# Built when the setting is empty. {name} = assistant_name, {title} = user_title, {wake} = first wake word,
# {wake_q} = the wake word with its Korean quotation ending, {end} = end_marker. The closing lines always contain a
# built-in end marker, so they always free the call lock.
PHRASES = {
    "ko": {
        "greeting": "네, {title}. 말씀하십시오.",
        "wake_reply": "네, {title}.",
        "standby_announce": "대기하겠습니다. 부르실 때는 {wake_q} 하십시오.",
        "handoff_phrase": "확인하겠습니다, {title}. 잠시만 기다려 주십시오.",
        "closing_phrase": "알겠습니다, {title}. 통화를 종료합니다.",
        "idle_closing_phrase": "말씀이 없어 통화를 종료하겠습니다. 다시 부르시려면 통화를 켜 주십시오.",
    },
    "en": {
        "greeting": "Yes, {title}. Go ahead.",
        "wake_reply": "Yes, {title}.",
        "standby_announce": "I'll stand by. Say {wake} when you need me.",
        "handoff_phrase": "Let me check, {title}. One moment, please.",
        "closing_phrase": "Got it, {title}. Ending the call.",
        "idle_closing_phrase": "I haven't heard anything, so I'm ending the call. Start a new call whenever you need me.",
    },
}

# Per-language pieces of the call agent's rules (agent templates) - instructions in English, spoken examples in
# the call language.
AGENT_RULES = {
    "ko": {
        "language_name": "Korean",
        "speak_style": "Speak Korean by default - spoken Korean, 존댓말. If the user speaks another language, answer in "
                       "the language they last spoke.",
        "number_example": '"이억 사천만 원", "십이월 이십팔일"',
        "tool_names_rule": "Say tool names in Korean sound (브이에스 코드, 쏘넷, 오퍼스). No spelled-out English letters.",
        "detail_phone": "자세한 내용은 통화 화면 아래 기록에 적어 두었습니다",
        "detail_pc": "자세한 내용은 화면에 적었습니다",
        "hangup_text": "통화 종료",
    },
    "en": {
        "language_name": "English",
        "speak_style": "Speak English by default - plain, polite spoken English. If the user speaks another language "
                       "(for example Korean), answer in the language they last spoke.",
        "number_example": '"two hundred forty million won", "December twenty-eighth"',
        "tool_names_rule": "Say product names the way people say them (VS Code, Sonnet, Opus); do not spell out codes.",
        "detail_phone": "I've put the details in the record under the call screen",
        "detail_pc": "I've written the details on the screen",
        "hangup_text": "End call",
    },
}

# Text the PC programs show (bridge notes on the phone page, session notes, the PC call window).
TEXT = {
    "ko": {
        "connecting": "연결 중입니다.",
        "already_in_call": "이미 통화 중입니다.",
        "hanging_up": "통화를 끝내는 중입니다.",
        "project_not_found": "프로젝트 폴더 또는 모델을 찾지 못했습니다. bridge_projects.json을 확인하십시오.",
        "claude_missing": "Claude Code 프로그램을 찾지 못했습니다. settings.json의 claude_path를 확인하십시오.",
        "session_start_failed": "세션을 시작하지 못했습니다.",
        "first_message_failed": "세션에 첫 메시지를 보내지 못했습니다.",
        "api_key_stop": "API 키가 잡혀 세션을 멈췄습니다(구독 로그인으로만 돌게 돼 있음). PC에서 docs/ko/troubleshooting.md의 7번 항목을 확인하십시오.",
        "session_error": "세션 오류: ",
        "never_started": "Claude Code 세션이 시작되지 못했습니다. PC의 data 폴더에 있는 voice-call-bridge.log를 확인하십시오.",
        "note_agent": "보조 에이전트 시작: ",
        "note_send": "통화 에이전트에 전달",
        "note_cmd": "명령 실행: ",
        "note_no_desc": "(설명 없음)",
        "note_read": "파일 읽기: ",
        "note_edit": "파일 고치기: ",
        "note_write": "파일 쓰기: ",
        "note_find": "찾기: ",
        "note_skill": "스킬: ",
        "note_tool": "도구: ",
        "record_title": "# 폰 통화 세션 기록 - {when}",
        "record_id": "세션 ID: {sid} (Claude Code 대화 목록에서 이어서 열 수 있음)",
        "session_name": "폰 통화 {when}",
        "speaker_alert": "스피커 연결 끊김 · {names} · 노트북 스피커 사용 중",
        "speaker_alert_default": "기본 출력이 모니터 · 노트북 스피커 사용 중",
        "cap_speaking": "말하는 중", "cap_listening": "듣는 중", "cap_hearing": "듣고 있습니다",
        "cap_thinking": "생각하는 중", "cap_standby": "대기 중 · \"{wake}\"{q} 부르십시오", "cap_idle": "통화 대기",
        "window_call": "통화",
    },
    "en": {
        "connecting": "Connecting.",
        "already_in_call": "A call is already on.",
        "hanging_up": "Ending the call.",
        "project_not_found": "Project folder or model not found. Check bridge_projects.json.",
        "claude_missing": "Claude Code was not found. Check claude_path in settings.json.",
        "session_start_failed": "The session could not be started.",
        "first_message_failed": "The first message could not be sent to the session.",
        "api_key_stop": "An API key was detected, so the session was stopped (it only runs on the subscription "
                        "login). See item 7 of docs/en/troubleshooting.md on the PC.",
        "session_error": "Session error: ",
        "never_started": "The Claude Code session did not start. Check voice-call-bridge.log in the data folder on "
                         "the PC.",
        "note_agent": "Started helper agent: ",
        "note_send": "Passed to the call agent",
        "note_cmd": "Ran a command: ",
        "note_no_desc": "(no description)",
        "note_read": "Read file: ",
        "note_edit": "Edited file: ",
        "note_write": "Wrote file: ",
        "note_find": "Search: ",
        "note_skill": "Skill: ",
        "note_tool": "Tool: ",
        "record_title": "# Phone call session record - {when}",
        "record_id": "Session ID: {sid} (can be reopened from Claude Code's conversation list)",
        "session_name": "phone call {when}",
        "speaker_alert": "Speaker disconnected · {names} · using the built-in speaker",
        "speaker_alert_default": "Default output is a monitor · using the built-in speaker",
        "cap_speaking": "Speaking", "cap_listening": "Listening", "cap_hearing": "Hearing you",
        "cap_thinking": "Thinking", "cap_standby": "Standing by · say \"{wake}\"", "cap_idle": "Call idle",
        "window_call": "call",
    },
}


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lang_of(cfg: dict) -> str:
    v = str(cfg.get("language") or "ko").strip().lower()
    return v if v in LANGS else "ko"


def text(cfg: dict, key: str, **kw) -> str:
    """A text the PC programs show, in the configured language."""
    s = TEXT[lang_of(cfg)].get(key) or TEXT["ko"].get(key, key)
    return s.format(**kw) if kw else s


def load() -> dict:
    """DEFAULTS overlaid with settings.json, then the language defaults and the phrases built from the names.
    Never raises: a broken file is logged and ignored."""
    cfg = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        try:
            user = _read_json(SETTINGS_FILE)
            if isinstance(user, dict):
                cfg.update({k: v for k, v in user.items() if not str(k).startswith("_")})
        except Exception as e:  # noqa: BLE001
            log.warning("settings.json ignored (%s)", e)
    lang = lang_of(cfg)
    cfg["language"] = lang
    for k, v in LANG_DEFAULTS[lang].items():
        if not str(cfg.get(k) or "").strip():
            cfg[k] = v
        cfg[k] = str(cfg[k]).strip()
    stt = str(cfg.get("stt_language") or "").strip().lower()
    cfg["stt_language"] = None if stt == "auto" else (stt or lang)   # None = the recognizer detects the language
    raw = cfg.get("wake_words")
    if isinstance(raw, str):
        raw = [raw]
    words = [str(w).strip() for w in (raw or []) if str(w).strip()]
    if cfg["assistant_name"] not in words:
        words.append(cfg["assistant_name"])                          # the assistant's own name always wakes it
    cfg["wake_words"] = words
    values = {"name": cfg["assistant_name"], "title": cfg["user_title"], "wake": words[0],
              "wake_q": words[0] + _quote_particle(words[0]), "end": cfg["end_marker"]}
    for key, pattern in PHRASES[lang].items():
        if not str(cfg.get(key) or "").strip():
            cfg[key] = pattern.format(**values)
        else:
            cfg[key] = str(cfg[key]).strip()
    # recognition hint: the names the recognizer should expect, so it spells them right
    hint = []
    extra = cfg.get("stt_extra_words") or []
    if isinstance(extra, str):
        extra = [extra]
    # the first wake word must be in the hint: the wake-word check keeps a result that only repeats the hint
    for w in [cfg.get("assistant_name"), cfg.get("user_title"), words[0], *extra]:
        w = str(w or "").strip()
        if w and w not in hint:
            hint.append(w)
    cfg["stt_hint"] = (", ".join(hint) + ".") if hint else ""
    return cfg


_WAKE_CACHE: dict = {}


def wake_regex(cfg: dict):
    """One pattern for all wake words; spaces between the letters are allowed ("비 서"), case does not matter,
    and a Korean vocative ending (야/아/님) after it is swallowed."""
    key = tuple(cfg["wake_words"])
    rx = _WAKE_CACHE.get(key)
    if rx is None:
        alts = [r"\s*".join(re.escape(ch) for ch in w.strip() if not ch.isspace()) for w in key]
        rx = re.compile("(" + "|".join(a for a in alts if a) + r")\s*(야|아|님)?[\s,.!?~]*", re.I)
        _WAKE_CACHE[key] = rx
    return rx


def projects() -> dict:
    for p in (PROJECTS_FILE, PROJECTS_EXAMPLE):
        if p.exists():
            try:
                d = _read_json(p)
                if isinstance(d, dict):
                    return d
            except Exception as e:  # noqa: BLE001
                log.warning("%s ignored (%s)", p.name, e)
    return {"projects": [], "models": []}


def project_list(data: dict | None = None) -> list[dict]:
    """The projects offered on the phone page, as [{"name": ..., "path": ...}].

    The entries written under "projects" come first and are passed on as they are. When bridge_projects.json also
    has  "auto_projects": {"root": "<folder>", "marker": "CLAUDE.md", "exclude": ["<folder name>", ...]}
    every folder directly under the root (one folder, or a list of folders) that contains the marker file is
    offered too, under its folder name - so a new project folder appears on the phone the next time the page
    loads and a removed one is gone, with nothing to edit or restart. A folder already written under "projects"
    (same path, or same name) is not repeated; folders starting with "_" or "." are never added by themselves.
    Without the "auto_projects" key the list is exactly the written entries.
    """
    if data is None:
        data = projects()
    out: list[dict] = []
    paths: set[str] = set()
    names: set[str] = set()

    def key(path: str) -> str:
        return os.path.normcase(os.path.normpath(str(path)))

    for p in data.get("projects", []) or []:
        if not isinstance(p, dict) or not p.get("name"):
            continue
        out.append(p)
        names.add(str(p["name"]).lower())
        if p.get("path"):
            paths.add(key(p["path"]))
    auto = data.get("auto_projects")
    if isinstance(auto, dict) and auto.get("root"):
        roots = auto["root"] if isinstance(auto["root"], list) else [auto["root"]]
        marker = str(auto.get("marker") or "CLAUDE.md")
        exclude = {str(x).strip().lower() for x in (auto.get("exclude") or [])}
        found: list[tuple[str, str]] = []
        for root in roots:
            try:
                entries = list(os.scandir(os.path.expanduser(str(root))))
            except OSError as e:
                log.warning("auto_projects root %s not readable (%s)", root, type(e).__name__)
                continue
            for e in entries:
                if e.name.startswith(("_", ".")) or e.name.lower() in exclude:
                    continue
                try:
                    if e.is_dir() and os.path.isfile(os.path.join(e.path, marker)):
                        found.append((e.name, e.path))
                except OSError:
                    continue
        for name, path in sorted(found, key=lambda t: t[0].lower()):
            if key(path) in paths or name.lower() in names:
                continue
            paths.add(key(path))
            names.add(name.lower())
            out.append({"name": name, "path": path})
    return out


def fill_template(template: str, cfg: dict, extra: dict) -> str:
    """Put the user's names, phrases and language into an agent rules template ({assistant_name}, {greeting}, ...)."""
    values = {
        "assistant_name": cfg["assistant_name"], "user_title": cfg["user_title"], "wake_word": cfg["wake_words"][0],
        "greeting": cfg["greeting"], "wake_reply": cfg["wake_reply"], "standby_announce": cfg["standby_announce"],
        "handoff_phrase": cfg["handoff_phrase"], "closing_phrase": cfg["closing_phrase"],
        "idle_closing_phrase": cfg["idle_closing_phrase"], "end_marker": cfg["end_marker"],
        "calls_dir": str(CALLS_DIR), **AGENT_RULES[lang_of(cfg)], **extra,
    }
    for k, v in values.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def safe_name(name: str) -> str:
    """A folder name made of letters, digits, '.', '_' and '-' only (call folders are listed by the phone page)."""
    s = "".join(ch if (ch.isalnum() or ch in "._-") else "-" for ch in str(name or "")).strip(".-_")
    return s or "project"


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def is_end_line(message: str, cfg: dict) -> bool:
    """True when a spoken line (said without waiting for an answer) closes the call."""
    m = (message or "").strip()
    if not m:
        return False
    low = m.lower()
    for marker in (str(cfg.get("end_marker") or "").strip(), *BUILTIN_END_MARKERS):
        if marker and marker.lower() in low:
            return True
    return m in (str(cfg.get("closing_phrase") or "").strip(), str(cfg.get("idle_closing_phrase") or "").strip())


# ----------------------------------------------------------------------------- settings changed from the phone page
PHONE_EDITABLE = ("language", "assistant_name", "user_title")
NAME_MAX = 20


def _clean_label(value) -> str | None:
    """A name or form of address: 1..20 characters after trimming, no control or format characters."""
    if not isinstance(value, str):
        return None
    v = value.strip()
    if not v or len(v) > NAME_MAX:
        return None
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp") for ch in v):
        return None
    return v


def validate_phone_settings(data) -> tuple[dict | None, str]:
    """Check what the phone page sent. Returns (clean values, "") or (None, error code)."""
    if not isinstance(data, dict):
        return None, "bad_request"
    if set(data) - set(PHONE_EDITABLE):
        return None, "bad_request"                 # nothing else may be changed from the phone
    lang = data.get("language")
    if lang not in LANGS:
        return None, "bad_language"
    name = _clean_label(data.get("assistant_name"))
    if name is None:
        return None, "bad_name"
    title = _clean_label(data.get("user_title"))
    if title is None:
        return None, "bad_title"
    return {"language": lang, "assistant_name": name, "user_title": title}, ""


def write_phone_settings(values: dict) -> None:
    """Write language / assistant_name / user_title into settings.json and nothing else - except that a wake word
    that was just the old name follows the new name. Atomic: a temporary file in the same folder, then a rename."""
    try:
        raw = _read_json(SETTINGS_FILE) if SETTINGS_FILE.exists() else {}
        if not isinstance(raw, dict):
            raw = {}
    except Exception:  # noqa: BLE001
        raise ValueError("settings.json is not valid JSON") from None
    old_name = load()["assistant_name"]
    for k in PHONE_EDITABLE:
        raw[k] = values[k]
    words = raw.get("wake_words")
    if isinstance(words, list) and words and str(words[0]).strip() == old_name:
        raw["wake_words"] = [values["assistant_name"], *words[1:]]
    body = json.dumps(raw, ensure_ascii=False, indent=2) + "\n"
    fd, tmp = tempfile.mkstemp(prefix="settings.", suffix=".tmp", dir=str(SETTINGS_FILE.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, SETTINGS_FILE)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _pid_alive(pid: int) -> bool:
    return vc_platform.pid_alive(pid)


def pc_call_active(lock_fresh_s: int = 240) -> bool:
    """A PC call holds the call lock (written by engine.py while a PC call is on, removed when it ends)."""
    try:
        d = json.loads(LOCK_FILE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    return time.time() - float(d.get("ts", 0)) < lock_fresh_s and _pid_alive(d.get("pid", 0))
