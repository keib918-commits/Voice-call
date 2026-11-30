"""Voice providers: one sentence of text in, audio bytes out (any format PyAV can decode: wav, mp3, ...).

settings.json "tts" picks the provider:
  edge               the free Microsoft online voice (default, no key) - spoken by engine.py itself
  typecast           Typecast with the user's own key
  openai_compatible  POST {base_url}/audio/speech (OpenAI's speech API and the many servers that copy its shape)
  elevenlabs         ElevenLabs text-to-speech with the user's own key
  custom_http        any other HTTP service, described entirely in settings (url, method, headers, JSON body template,
                     optional JSON path of a base64 audio field) - no code execution, no shell, no eval

Every provider is called for one sentence in one language ("ko" / "en"); engine.py falls back to the free Microsoft
voice of that language when a provider is not set up for it or fails in any way.

Keys come from settings.json or from an environment variable whose name is in settings.json. A key is sent only in
the request to the configured service, never logged (error texts are scrubbed of it), never shown on the phone.
URLs must be https, or plain http to this PC itself (127.0.0.1 / localhost / ::1) for local voice servers.
"""
from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request

PROVIDERS = ("edge", "typecast", "openai_compatible", "elevenlabs", "custom_http")
LOOPBACK = ("127.0.0.1", "localhost", "::1")


class VoiceError(Exception):
    """A provider could not produce audio; the message never contains a key."""


# ----------------------------------------------------------------------------- settings helpers
def provider(cfg: dict) -> str:
    p = str(cfg.get("tts") or "edge").strip().lower()
    return p if p in PROVIDERS else "edge"


def _key(cfg: dict, prefix: str) -> str:
    """<prefix>_api_key from settings.json, else the environment variable named in <prefix>_api_key_env."""
    k = str(cfg.get(prefix + "_api_key") or "").strip()
    if k:
        return k
    env = str(cfg.get(prefix + "_api_key_env") or "").strip()
    return os.environ.get(env, "").strip() if env else ""


def _voice(cfg: dict, prefix: str, lang: str) -> str:
    return str(cfg.get(f"{prefix}_{'korean' if lang == 'ko' else 'english'}") or "").strip()


def check_url(url: str) -> str:
    """Only https, or http to this PC itself. Returns the URL or raises VoiceError."""
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        raise VoiceError("invalid URL") from None
    host = (u.hostname or "").lower()
    if u.scheme == "https" and host:
        return url
    if u.scheme == "http" and host in LOOPBACK:
        return url
    raise VoiceError("URL must be https, or http to 127.0.0.1 / localhost")


def ready(cfg: dict, lang: str) -> tuple[bool, str]:
    """Is the chosen provider set up for sentences in `lang`? (False, reason) means: use the Microsoft voice."""
    p = provider(cfg)
    try:
        if p == "edge":
            return False, "edge"
        if p == "typecast":
            if not _key(cfg, "typecast"):
                return False, "typecast: no key"
            if not _voice(cfg, "typecast_voice_id", lang):
                return False, f"typecast: no voice id for {lang}"
            check_url(str(cfg.get("typecast_url") or ""))
            return True, ""
        if p == "openai_compatible":
            check_url(str(cfg.get("openai_base_url") or "").rstrip("/") + "/audio/speech")
            if not str(cfg.get("openai_model") or "").strip():
                return False, "openai_compatible: no model"
            if not _voice(cfg, "openai_voice", lang):
                return False, f"openai_compatible: no voice for {lang}"
            return True, ""
        if p == "elevenlabs":
            if not _key(cfg, "elevenlabs"):
                return False, "elevenlabs: no key"
            if not _voice(cfg, "elevenlabs_voice_id", lang):
                return False, f"elevenlabs: no voice id for {lang}"
            check_url(str(cfg.get("elevenlabs_base_url") or ""))
            return True, ""
        if p == "custom_http":
            check_url(str(cfg.get("custom_url") or ""))
            uses_voice = "{voice}" in json.dumps(cfg.get("custom_body"), ensure_ascii=False) + str(cfg.get("custom_url"))
            if uses_voice and not _voice(cfg, "custom_voice", lang):
                return False, f"custom_http: no voice for {lang}"
            if "{key}" in json.dumps(cfg.get("custom_headers") or {}) + str(cfg.get("custom_url")) and not _key(cfg, "custom"):
                return False, "custom_http: no key"
            return True, ""
    except VoiceError as e:
        return False, f"{p}: {e}"
    return False, "unknown provider"


def signature(cfg: dict, lang: str) -> str:
    """Which voice would speak a sentence in `lang` (for caches). Never contains a key."""
    p = provider(cfg)
    if p == "typecast":
        return (f'typecast:{_voice(cfg, "typecast_voice_id", lang)}:{cfg.get("typecast_model")}:{cfg.get("typecast_tempo")}:'
                f'{cfg.get("typecast_pitch")}:{cfg.get("typecast_emotion")}')
    if p == "openai_compatible":
        return f'openai:{cfg.get("openai_base_url")}:{cfg.get("openai_model")}:{_voice(cfg, "openai_voice", lang)}'
    if p == "elevenlabs":
        return f'elevenlabs:{_voice(cfg, "elevenlabs_voice_id", lang)}:{cfg.get("elevenlabs_model")}'
    if p == "custom_http":
        u = urllib.parse.urlsplit(str(cfg.get("custom_url") or ""))   # without the query: it could hold a key
        return (f'custom:{u.scheme}://{u.netloc}{u.path}:{_voice(cfg, "custom_voice", lang)}:'
                f'{json.dumps(cfg.get("custom_body"), sort_keys=True)}')
    return "edge"


# ----------------------------------------------------------------------------- HTTP
def _scrub(text: str, *secrets: str) -> str:
    for s in secrets:
        if s and len(s) >= 4:
            text = text.replace(s, "***")
    return text


def _request(method: str, url: str, headers: dict, body: bytes | None, timeout: float, key: str = "") -> tuple[bytes, str]:
    """One HTTP request; returns (body, content type). Raises VoiceError with a message free of the key."""
    url = check_url(url)
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    handlers = [urllib.request.ProxyHandler({})] if host in LOOPBACK else []   # a local server: never via a proxy
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.read(), str(r.headers.get("Content-Type") or "")
    except urllib.error.HTTPError as e:
        raise VoiceError(f"HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise VoiceError(_scrub(f"connection failed: {e.reason}", key)) from None
    except TimeoutError:
        raise VoiceError("timed out") from None
    except OSError as e:
        raise VoiceError(_scrub(f"connection failed: {e}", key)) from None


def _audio(data: bytes, ctype: str) -> bytes:
    if not data:
        raise VoiceError("empty answer")
    if "json" in ctype.lower() or data[:1] in (b"{", b"["):
        raise VoiceError("the service answered with JSON, not audio (set custom_audio_json_path?)")
    return data


def _timeout(cfg: dict) -> float:
    try:
        return max(2.0, float(cfg.get("tts_timeout_s") or 20))
    except (TypeError, ValueError):
        return 20.0


# ----------------------------------------------------------------------------- providers
def _typecast(text: str, cfg: dict, lang: str) -> bytes:
    key = _key(cfg, "typecast")
    emotion = str(cfg.get("typecast_emotion") or "smart")
    prompt = ({"emotion_type": "smart"} if emotion == "smart"
              else {"emotion_type": "preset", "emotion_preset": emotion, "emotion_intensity": 1.0})
    body = {
        "voice_id": _voice(cfg, "typecast_voice_id", lang), "text": text, "model": cfg.get("typecast_model") or "ssfm-v30",
        "language": "kor" if lang == "ko" else "eng", "prompt": prompt,
        "output": {"audio_format": "wav", "audio_tempo": float(cfg.get("typecast_tempo") or 1.0),
                   "audio_pitch": int(cfg.get("typecast_pitch") or 0)},
    }
    data, ctype = _request("POST", str(cfg.get("typecast_url")), {"X-API-KEY": key, "Content-Type": "application/json"},
                           json.dumps(body).encode("utf-8"), _timeout(cfg), key)
    return _audio(data, ctype)


def _openai(text: str, cfg: dict, lang: str) -> bytes:
    key = _key(cfg, "openai")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    body = {"model": str(cfg.get("openai_model")), "voice": _voice(cfg, "openai_voice", lang), "input": text,
            "response_format": str(cfg.get("openai_format") or "mp3")}
    url = str(cfg.get("openai_base_url") or "").rstrip("/") + "/audio/speech"
    data, ctype = _request("POST", url, headers, json.dumps(body).encode("utf-8"), _timeout(cfg), key)
    return _audio(data, ctype)


def _elevenlabs(text: str, cfg: dict, lang: str) -> bytes:
    key = _key(cfg, "elevenlabs")
    voice = urllib.parse.quote(_voice(cfg, "elevenlabs_voice_id", lang), safe="")
    url = str(cfg.get("elevenlabs_base_url") or "").rstrip("/") + f"/v1/text-to-speech/{voice}"
    body = {"text": text, "model_id": str(cfg.get("elevenlabs_model") or "eleven_multilingual_v2")}
    data, ctype = _request("POST", url, {"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
                           json.dumps(body).encode("utf-8"), _timeout(cfg), key)
    return _audio(data, ctype)


def _fill(value, values: dict):
    """Put {text}, {language}, {voice} (and {key}) into every string of a JSON template. The template stays a JSON
    value and is serialized afterwards, so quotes and newlines in the text are always escaped correctly."""
    if isinstance(value, str):
        for k, v in values.items():
            value = value.replace("{" + k + "}", v)
        return value
    if isinstance(value, list):
        return [_fill(x, values) for x in value]
    if isinstance(value, dict):
        return {k: _fill(v, values) for k, v in value.items()}
    return value


def json_path(doc, path: str):
    """'data.audio' or 'results.0.audioContent': dots between keys, numbers index lists."""
    cur = doc
    for part in [p for p in path.split(".") if p]:
        if isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        elif isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            raise VoiceError(f"'{path}' not found in the answer")
    return cur


def _custom(text: str, cfg: dict, lang: str) -> bytes:
    key = _key(cfg, "custom")
    voice = _voice(cfg, "custom_voice", lang)
    language = "ko" if lang == "ko" else "en"
    method = str(cfg.get("custom_method") or "POST").upper()
    if method not in ("GET", "POST", "PUT"):
        raise VoiceError("custom_method must be GET, POST or PUT")
    q = urllib.parse.quote
    url = (str(cfg.get("custom_url") or "").replace("{text}", q(text, safe="")).replace("{language}", q(language, safe=""))
           .replace("{voice}", q(voice, safe="")).replace("{key}", q(key, safe="")))
    headers = {}
    for name, val in (cfg.get("custom_headers") or {}).items():
        val = str(val).replace("{key}", key)
        if any(ch in str(name) + val for ch in "\r\n"):
            raise VoiceError("a header contains a line break")
        headers[str(name)] = val
    body = None
    template = cfg.get("custom_body")
    if method != "GET" and template not in (None, "", {}):
        values = {"text": text, "language": language, "voice": voice}
        if isinstance(template, str):          # a template written as text: placeholders get JSON-escaped content
            filled = template
            for k, v in values.items():
                filled = filled.replace("{" + k + "}", json.dumps(v, ensure_ascii=False)[1:-1])
            try:
                json.loads(filled)
            except ValueError:
                raise VoiceError("custom_body is not valid JSON after filling it in") from None
            body = filled.encode("utf-8")
        else:
            body = json.dumps(_fill(template, values), ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    data, ctype = _request(method, url, headers, body, _timeout(cfg), key)
    path = str(cfg.get("custom_audio_json_path") or "").strip()
    if not path:
        return _audio(data, ctype)
    try:
        doc = json.loads(data.decode("utf-8"))
    except ValueError:
        raise VoiceError("the answer is not JSON") from None
    b64 = json_path(doc, path)
    if not isinstance(b64, str) or not b64:
        raise VoiceError(f"'{path}' is not a base64 text")
    if b64.startswith("data:") and "," in b64:
        b64 = b64.split(",", 1)[1]             # data:audio/mp3;base64,....
    try:
        audio = base64.b64decode(b64 + "=" * (-len(b64) % 4), altchars=b"-_" if ("-" in b64 or "_" in b64) else None)
    except ValueError:
        raise VoiceError(f"'{path}' is not valid base64") from None
    return _audio(audio, "")


_CALL = {"typecast": _typecast, "openai_compatible": _openai, "elevenlabs": _elevenlabs, "custom_http": _custom}


def synth(text: str, cfg: dict, lang: str) -> bytes:
    """Audio for one sentence from the configured provider. Raises VoiceError (never with a key in it) when the
    provider is not set up for `lang` or fails; engine.py then uses the free Microsoft voice."""
    ok, why = ready(cfg, lang)
    if not ok:
        raise VoiceError(why)
    try:
        return _CALL[provider(cfg)](text, cfg, lang)
    except VoiceError:
        raise
    except Exception as e:  # noqa: BLE001 - anything unexpected, without its details (they could hold a key)
        raise VoiceError(f"{provider(cfg)}: {type(e).__name__}") from None
