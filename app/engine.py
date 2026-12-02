"""Audio engine for the voice-call MCP server: speak, listen, transcribe, one conversational turn.

server.py reloads this module whenever the file changes, and settings.json is re-read on every call,
so tuning does not need a new Claude Code session.

  TTS : Microsoft Edge neural voice (edge-tts, online, free) by default; Typecast when the user set up their own
        key (settings.json). Decoded with PyAV and played through the Windows sound system.
  STT : faster-whisper, on an NVIDIA GPU when one works, otherwise on the CPU with a smaller model. The model is
        shared through the phone bridge when it runs, otherwise held by server.py (kept across reloads).
  VAD : webrtcvad; an utterance ends after `silence_ms` of trailing silence.
"""
from __future__ import annotations

import asyncio
import collections
import io
import json
import logging
import os
import re
import sys
import time
from pathlib import Path

import av
import edge_tts
import numpy as np
import sounddevice as sd
import webrtcvad

import vc_platform
import vc_settings
import voices

HERE = Path(__file__).resolve().parent
DATA = vc_settings.DATA_DIR
log = logging.getLogger("voice-call")

SR = 16000
FRAME_MS = 30
FRAME = SR * FRAME_MS // 1000


def load_config() -> dict:
    return vc_settings.load()


# ----------------------------------------------------------------------------- speech recognition model
def add_nvidia_dll_dirs() -> None:
    vc_platform.add_nvidia_dll_dirs()


def load_whisper(cfg: dict, label: str = ""):
    """Load the recognizer. stt_device "auto": the GPU model when an NVIDIA GPU and the CUDA libraries work,
    otherwise the smaller CPU model. "cuda" / "cpu" force one (a forced GPU that fails still falls back to CPU,
    so a call never stays deaf). Returns (model, description)."""
    from faster_whisper import WhisperModel

    device = str(cfg.get("stt_device") or "auto").lower()
    if device in ("auto", "cuda", "gpu"):
        try:
            add_nvidia_dll_dirs()
            import ctranslate2

            if ctranslate2.get_cuda_device_count() < 1:
                raise RuntimeError("no CUDA device")
            # "auto" on a PC with an NVIDIA card but without the CUDA libraries (the installer's graphics-card
            # question answered "no"): stop here, before the large GPU model is downloaded only to fail to load.
            if device == "auto" and not vc_platform.cuda_libraries_visible():
                raise RuntimeError("CUDA libraries not installed")
            m = WhisperModel(cfg["stt_model_gpu"], device="cuda", compute_type="float16")
            # a tiny run now, so missing CUDA libraries fail here and not in the middle of a call
            list(m.transcribe(np.zeros(16000, dtype=np.float32), language=cfg.get("language") or "ko")[0])
            return m, f'{cfg["stt_model_gpu"]} on GPU{label}'
        except Exception as e:  # noqa: BLE001
            log.warning("GPU speech recognition unavailable (%s); using CPU", e)
    m = WhisperModel(cfg["stt_model_cpu"], device="cpu", compute_type="int8")
    return m, f'{cfg["stt_model_cpu"]} on CPU{label}'


# ----------------------------------------------------------------------------- call state for the call window
# The call window (transcript_viewer.pyw) draws an animation that reacts while someone speaks. It reads this
# small file: {"state": idle|speaking|listening|hearing|thinking|standby, "ts": ..., and for speaking the
# loudness envelope of the sentence being played}. Only PC calls write it.
STATE_FILE = DATA / "call_state.json"


def _set_state(state: str | None = None, **extra) -> None:
    """Write the call state for the call window. state=None repeats the last one (used when only the
    speaker alert changed)."""
    try:
        st = _state()
        if state is None:
            state, extra = st.get("last_state", ("idle", {}))
        else:
            st["last_state"] = (state, extra)
        d = {"state": state, "ts": time.time(), "pid": os.getpid(), "alert": st.get("spk_alert", "")}
        d.update(extra)
        vc_settings.ensure_data_dir()
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), encoding="utf-8")
        os.replace(tmp, STATE_FILE)
    except Exception:  # noqa: BLE001
        pass


def _envelope(pcm: np.ndarray, rate: int, step: float = 0.05) -> list:
    """Loudness of the sentence in 50 ms steps, 0..1, so the window can pulse with the voice."""
    n = int(rate * step)
    if pcm.size < n:
        return []
    frames = pcm[: pcm.size // n * n].reshape(-1, n)
    rms = np.sqrt((frames.astype(np.float32) ** 2).mean(axis=1))
    top = float(rms.max()) or 1.0
    return [round(float(x / top), 2) for x in rms]


# ----------------------------------------------------------------------------- speak
def _out_rate(cfg: dict) -> int:
    try:
        return int(sd.query_devices(cfg["output_device"], "output")["default_samplerate"])
    except Exception:  # noqa: BLE001
        return 48000


def _decode(data: bytes, rate: int) -> np.ndarray:
    rs = av.AudioResampler(format="flt", layout="mono", rate=rate)
    chunks = []
    with av.open(io.BytesIO(data)) as c:
        for fr in c.decode(audio=0):
            for o in rs.resample(fr):
                chunks.append(o.to_ndarray().reshape(-1))
        for o in rs.resample(None):
            chunks.append(o.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.float32) if chunks else np.zeros(0, dtype=np.float32)


def _trim(pcm: np.ndarray, rate: int, thr: float = 0.004, keep_ms: int = 60) -> np.ndarray:
    """Cut the silence the synthesizer pads at both ends."""
    if pcm.size == 0:
        return pcm
    loud = np.flatnonzero(np.abs(pcm) > thr)
    if loud.size == 0:
        return pcm
    keep = rate * keep_ms // 1000
    return pcm[max(0, loud[0] - keep): min(pcm.size, loud[-1] + keep)]


def _play_wav(pcm: np.ndarray, rate: int) -> None:
    """Play one sentence on the PC (Windows: the system wave player; elsewhere sounddevice)."""
    vc_platform.play_pcm(pcm, rate)


# ----------------------------------------------------------------------------- speaker watch
# When a Bluetooth speaker drops, Windows moves the default output to whatever is left - that can be a monitor
# without speakers - so the voice goes nowhere and nothing says so. During a PC call a small thread reads the
# playback endpoints from the registry (read only) every few seconds. If a speaker that was there at the start of
# the call disappears, the voice is sent to the built-in speakers (settings: fallback_speaker), the call window
# shows a warning, and the next tool result starts with a "[스피커 알림: ...]" note. settings: speaker_watch.
# The same happens when Windows' default playback device is already a monitor as the call begins (the usual speaker
# was not connected yet): _default_output_check looks at the default device at the start, every 20 s and before
# speaking.
def _render_endpoints() -> dict:
    """Playback endpoints connected right now (Windows only; {} on other systems: no speaker watch there)."""
    return vc_platform.render_endpoints(log)


def _is_laptop_speaker(name: str, cfg: dict) -> bool:
    return str(cfg.get("fallback_speaker", "Realtek")).lower() in name.lower()


def _speaker_alert(cfg: dict, st: dict) -> str:
    """The warning for the PC call window, in the configured language: a disconnected speaker first, otherwise a
    monitor as the default output, otherwise none. (The [스피커 알림: ...] notes go to the call agent as tool-result
    markers and stay fixed.)"""
    lost = st.get("spk_lost") or {}
    if lost:
        return vc_settings.text(cfg, "speaker_alert", names=", ".join(lost.values()))
    return vc_settings.text(cfg, "speaker_alert_default") if st.get("spk_bad_default") else ""


def _default_output_check(cfg: dict) -> None:
    """The speaker-drop watch only notices a speaker that disappears during a call. When the usual speaker is not
    connected as the call begins, Windows may already have made a monitor without speakers the default playback
    device, and the voice would go into it unheard. So: when the default device is one of the ignored outputs
    (vc_platform.is_ignored_output), speak through the built-in speakers (fallback_speaker), show it in the call
    window and tell the call agent; and say so again when the default is a speaker once more."""
    st = _state()
    st["spk_default_ts"] = time.time()
    if not cfg.get("speaker_watch", True):
        return
    name = vc_platform.default_output_name(log)
    bad = bool(name) and vc_platform.is_ignored_output(name)
    if bad == bool(st.get("spk_bad_default")):
        return
    st["spk_bad_default"] = name if bad else ""
    if bad:
        st.setdefault("spk_notes", []).append(f"[스피커 알림: Windows 기본 출력이 모니터({name})입니다. 노트북 스피커로 말합니다] ")
        log.warning("default output is %s: using the built-in speakers", name)
    else:
        st.setdefault("spk_notes", []).append("[스피커 알림: 기본 출력이 스피커로 돌아왔습니다] ")
        log.info("default output is a speaker again: %s", name)
    st["spk_alert"] = _speaker_alert(cfg, st)
    st["ka_stale"] = True   # the keep-alive stream must be reopened on the device that plays now
    _set_state()


def _speaker_check(cfg: dict | None = None) -> None:
    """Compare the connected speakers with those seen at the start of the call; record what dropped or came back."""
    st = _state()
    cfg = cfg or load_config()
    if not cfg.get("speaker_watch", True):
        return
    now = _render_endpoints()
    if not now and "spk_base" not in st:
        return
    if "spk_base" not in st:
        st["spk_base"], st["spk_lost"], st["spk_notes"], st["spk_alert"] = dict(now), {}, [], ""
        st["spk_bad_default"] = ""      # judged afresh for every call, so a new call is told again
        log.info("speakers at call start: %s", ", ".join(now.values()) or "none")
        _default_output_check(cfg)
        return
    if time.time() - st.get("spk_default_ts", 0) > 20:      # the default device can change without any speaker dropping
        _default_output_check(cfg)
    base, lost = st["spk_base"], st["spk_lost"]
    changed = False
    for eid, name in list(base.items()):
        if eid not in now and eid not in lost and not _is_laptop_speaker(name, cfg):
            lost[eid] = name
            st["spk_notes"].append(f"[스피커 알림: {name} 연결이 끊겼습니다. 노트북 스피커로 말합니다] ")
            log.warning("speaker lost: %s", name)
            changed = True
    for eid, name in list(lost.items()):
        if eid in now:
            del lost[eid]
            st["spk_notes"].append(f"[스피커 알림: {name} 다시 연결됐습니다] ")
            log.info("speaker back: %s", name)
            changed = True
    for eid, name in now.items():       # a speaker connected after the call began is watched from now on
        base.setdefault(eid, name)
    if changed:
        _default_output_check(cfg)      # a speaker that dropped or came back usually moves the default device too
        st["ka_stale"] = True   # the keep-alive stream must be reopened on the speaker that is there now
        # shown in the PC call window, in the configured language (the [스피커 알림: ...] notes above go to the
        # call agent as tool-result markers and stay fixed)
        st["spk_alert"] = _speaker_alert(cfg, st)
        _set_state()


def _speaker_watch_start() -> None:
    """One watcher thread per call. A reload of this module starts a new one; the old one sees the new token and stops."""
    import threading

    st = _state()
    token = object()
    st["spk_token"] = token
    if not vc_platform.SPEAKER_WATCH_SUPPORTED or not load_config().get("speaker_watch", True):
        return

    def run() -> None:
        while st.get("spk_token") is token and st.get("pc_call"):
            try:
                _speaker_check()
            except Exception as e:  # noqa: BLE001
                log.warning("speaker watch: %s", e)
            time.sleep(3)

    threading.Thread(target=run, daemon=True, name="speaker-watch").start()


def _speaker_notes() -> str:
    st = _state()
    notes, st["spk_notes"] = st.get("spk_notes") or [], []
    return "".join(notes)


def _play_fallback(pcm: np.ndarray, rate: int, cfg: dict) -> bool:
    """Play on the laptop's own speakers by name (used while the usual speaker is disconnected)."""
    want = str(cfg.get("fallback_speaker", "Realtek")).lower()
    try:
        for i, d in enumerate(sd.query_devices()):
            n = d["name"].lower()
            if d["max_output_channels"] > 0 and want in n and ("스피커" in n or "speaker" in n):
                sd.play(pcm, rate, device=i, blocking=True)
                return True
    except Exception as e:  # noqa: BLE001
        log.warning("fallback speaker: %s", e)
    return False


def provider_ready(cfg: dict, lang: str) -> bool:
    """The voice provider chosen in settings (other than the free Microsoft voice) is set up for `lang`."""
    return voices.ready(cfg, lang)[0]


def voice_signature(cfg: dict, text: str) -> str:
    """Which voice would speak `text` (used to know when a cached recording is out of date). Never contains a key."""
    lang = vc_settings.sentence_lang(text, cfg.get("language", "ko"))
    if provider_ready(cfg, lang):
        return voices.signature(cfg, lang)
    return f'edge:{vc_settings.edge_voice(cfg, lang)}:{cfg.get("edge_rate")}'


async def _synth(text: str, cfg: dict) -> bytes:
    """The one place where a sentence becomes audio (any format PyAV can decode). The providers are in voices.py.
    Each sentence uses the voice of its own language: the chosen provider when it is set up for that language,
    otherwise - or when its request fails or times out - the free Microsoft voice of that language."""
    lang = vc_settings.sentence_lang(text, cfg.get("language", "ko"))
    ok, why = voices.ready(cfg, lang)
    if ok:
        try:
            return await asyncio.to_thread(voices.synth, text, cfg, lang)
        except voices.VoiceError as e:
            log.warning("voice %s failed (%s); Microsoft voice for this sentence", voices.provider(cfg), e)
        except Exception as e:  # noqa: BLE001 - details are not logged (they could contain a key)
            log.warning("voice %s failed (%s); Microsoft voice for this sentence", voices.provider(cfg), type(e).__name__)
    elif why != "edge":
        log.info("voice %s not used for %s (%s)", voices.provider(cfg), lang, why)
    return await _synth_edge(text, cfg, lang)


async def _synth_edge(text: str, cfg: dict, lang: str | None = None) -> bytes:
    lang = lang or vc_settings.sentence_lang(text, cfg.get("language", "ko"))
    buf = bytearray()
    async for chunk in edge_tts.Communicate(text, vc_settings.edge_voice(cfg, lang), rate=cfg["edge_rate"]).stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)


def _state() -> dict:
    """Process-wide state that survives a reload of this module."""
    import sys

    return sys.__dict__.setdefault("_voice_call_state", {})


def keepalive(cfg: dict, on: bool = True) -> bool:
    """Hold an inaudible output stream open for the whole call. A Bluetooth speaker suspends its link when
    nothing plays and then swallows the first second of the next sentence; with a stream always open the
    link never sleeps. Returns True when the stream had to be started just now."""
    st = _state()
    stream = st.get("keepalive")
    if not on:
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001
                pass
            st["keepalive"] = None
        return False
    # The stream counts as alive only while its callback is really being called: after the Bluetooth speaker
    # drops and comes back, the old stream still says "active" but plays into nothing, the speaker falls asleep
    # between sentences and swallows the first and last syllables.
    if stream is not None and stream.active and time.time() - st.get("ka_beat", 0.0) < 1.5 and not st.get("ka_stale"):
        return False
    if stream is not None:
        try:
            stream.abort()
            stream.close()
        except Exception:  # noqa: BLE001
            pass
        st["keepalive"] = None
        try:   # the device list is cached by PortAudio; refresh it so the stream opens on today's default speaker
            sd._terminate()
            sd._initialize()
        except Exception as e:  # noqa: BLE001
            log.warning("audio refresh: %s", e)
    st["ka_stale"] = False

    def _cb(outdata, frames, _t, _status):
        st["ka_beat"] = time.time()
        outdata[:] = (np.random.randn(frames, 1) * 2e-5).astype(np.float32)  # about -94 dB, inaudible

    try:
        stream = sd.OutputStream(samplerate=_out_rate(cfg), channels=1, dtype="float32", callback=_cb,
                                 device=cfg["output_device"], latency="high")
        st["ka_beat"] = time.time()
        stream.start()
        st["keepalive"] = stream
        log.info("keep-alive stream started")
        return True
    except Exception as e:  # noqa: BLE001
        log.warning("keep-alive stream failed: %s", e)
        st["keepalive"] = None
        return True


def _split_sentences(text: str) -> list[str]:
    """Sentence pieces for streaming playback; very short pieces are merged with the next one."""
    import re

    parts = [x.strip() for x in re.split(r"(?<=[.!?。?!])\s+", text) if x.strip()]
    out: list[str] = []
    carry = ""
    for part in parts:
        carry = (carry + " " + part).strip() if carry else part
        if len(carry) >= 14:
            out.append(carry)
            carry = ""
    if carry:
        if out:
            out[-1] = out[-1] + " " + carry
        else:
            out.append(carry)
    return out or [text]


async def speak(text: str, cfg: dict | None = None, phone: bool = False) -> str:
    """Speak sentence by sentence: all sentences are synthesized at once, and each one is played as soon
    as it is ready, so the voice starts after the first sentence only. Returns 'neural' or 'failed'.
    phone=True plays on the user's phone through the phone bridge instead of the PC speaker."""
    cfg = cfg or load_config()
    text = (text or "").strip()
    if not text:
        return "neural"
    t0 = time.time()
    rate = 24000  # the voice's native rate; Windows resamples for the speaker
    if phone:
        lead_ms = 80
        await asyncio.to_thread(_bridge_json, "/api/text", {"who": "ai", "text": text})
    else:
        just_woken = keepalive(cfg, True)
        lead_ms = int(cfg["wake_lead_ms"]) if just_woken else int(cfg["lead_silence_ms"])
    pieces = _split_sentences(text)

    async def one(piece: str) -> bytes:
        for attempt in (1, 2):
            try:
                return await asyncio.wait_for(_synth(piece, cfg), timeout=30)
            except Exception as e:  # noqa: BLE001
                log.warning("neural voice attempt %d failed: %s", attempt, e)
        return b""

    tasks = [asyncio.create_task(one(x)) for x in pieces]
    first_ready = None
    played = 0.0
    ok = False
    gap = np.zeros(rate * 110 // 1000, dtype=np.float32)
    for i, task in enumerate(tasks):
        data = await task
        if first_ready is None:
            first_ready = time.time() - t0
        if not data:
            continue
        pcm = _trim(_decode(data, rate), rate)
        if i == 0:
            pcm = np.concatenate([np.zeros(rate * lead_ms // 1000, dtype=np.float32), pcm])
        tail_ms = 150 if phone else int(cfg.get("tail_silence_ms", 400))   # a Bluetooth speaker cuts a short tail
        pcm = np.concatenate([pcm, np.zeros(rate * tail_ms // 1000, dtype=np.float32) if i == len(tasks) - 1 else gap])
        if phone:
            if not await asyncio.to_thread(_play_phone, pcm, rate):
                log.warning("phone playback failed for piece %d", i)
                continue
        else:
            if time.time() - _state().get("spk_default_ts", 0) > 20:     # where would Windows play this? (monitor = silence)
                await asyncio.to_thread(_default_output_check, cfg)
            _set_state("speaking", t0=time.time() + 0.12, step=0.05, env=_envelope(pcm, rate))
            if not ((_state().get("spk_lost") or _state().get("spk_bad_default"))
                    and await asyncio.to_thread(_play_fallback, pcm, rate, cfg)):
                await asyncio.to_thread(_play_wav, pcm, rate)
        played += pcm.size / rate
        ok = True
    if not phone:
        _set_state("thinking")
    log.info("spoke %d chars in %d piece(s): first sound after %.1fs, total %.1fs (audio %.1fs)",
             len(text), len(pieces), first_ready or 0.0, time.time() - t0, played)
    return "neural" if ok else "failed"


def _beep(cfg: dict) -> None:
    try:
        rate = _out_rate(cfg)
        t = np.arange(int(0.25 * rate)) / rate
        tone = (0.35 * np.sin(2 * np.pi * 880 * t) * np.hanning(t.size)).astype(np.float32)
        sd.play(tone, rate, blocking=True, device=cfg["output_device"])
    except Exception as e:  # noqa: BLE001
        log.warning("beep failed: %s", e)


# ----------------------------------------------------------------------------- listen
def listen(cfg: dict, timeout_s: float, discard_ms: int = 0, beep: bool = False, state: str = "listening"):
    """Record one utterance. Returns float32 audio at 16 kHz, or None on timeout."""
    try:
        return _listen(cfg, timeout_s, discard_ms, beep, state)
    finally:
        _set_state("thinking" if state == "listening" else state)


def _listen(cfg: dict, timeout_s: float, discard_ms: int, beep: bool, state: str):
    vad = webrtcvad.Vad(int(cfg["vad_aggressiveness"]))
    silence_frames = max(1, int(cfg["silence_ms"] / FRAME_MS))
    min_speech_frames = max(1, int(cfg["min_speech_ms"] / FRAME_MS))
    max_frames = int(cfg["max_utterance_s"] * 1000 / FRAME_MS)
    pre = collections.deque(maxlen=20)  # 600 ms kept from before speech starts
    voiced: list[bytes] = []
    started = False
    speech_run = 0
    silent_run = 0

    if beep and cfg["beep"]:
        _beep(cfg)
    with sd.RawInputStream(samplerate=SR, blocksize=FRAME, dtype="int16", channels=1,
                           device=cfg["input_device"]) as stream:
        for _ in range(max(2, discard_ms // FRAME_MS)):
            stream.read(FRAME)
        _set_state(state)
        t0 = time.time()
        while True:
            data, _ = stream.read(FRAME)
            frame = bytes(data)
            if len(frame) < FRAME * 2:
                continue
            is_speech = vad.is_speech(frame, SR)
            if not started:
                pre.append(frame)
                speech_run = speech_run + 1 if is_speech else 0
                if speech_run >= min_speech_frames:
                    started = True
                    voiced.extend(pre)
                    silent_run = 0
                    _set_state("hearing")
                elif time.time() - t0 > timeout_s:
                    return None
            else:
                voiced.append(frame)
                silent_run = 0 if is_speech else silent_run + 1
                if silent_run >= silence_frames or len(voiced) >= max_frames:
                    break
    return np.frombuffer(b"".join(voiced), dtype=np.int16).astype(np.float32) / 32768.0


# ----------------------------------------------------------------------------- transcribe
# what the recognizer tends to "hear" in noise or silence (subtitle boilerplate from its training data)
_HALLUCINATIONS = (
    "시청해주셔서 감사합니다", "시청해 주셔서 감사합니다", "구독과 좋아요", "구독 좋아요",
    "다음 영상에서 만나요", "MBC 뉴스", "한글자막", "자막 제공",
    "thanks for watching", "thank you for watching", "please subscribe", "subtitles by",
)
_SHORT_NOISE = ("감사합니다.", "감사합니다", "네.", "네", "thank you.", "thank you", "you", "you.", "bye.", "bye")
# In room noise the recognizer also produces these stock phrases from sounds longer than the limits above. A text
# that, without spaces and punctuation, is nothing but such phrases is noise however long the sound was.
_STOCK_ONLY = re.compile(
    r"^(?:감사합니다|고맙습니다|시청해주셔서감사합니다|다음영상에서만나요|구독과좋아요(?:부탁드립니다|눌러주세요)?|구독좋아요"
    r"|한글자막\w*|자막제공\w*|MBC뉴스\w*"
    r"|thankyou|thanksforwatching|thankyouforwatching|pleasesubscribe|subtitlesby\w*)+$", re.I)
_SPACE_PUNCT = re.compile(r"[\s.,!?~…·\"'“”‘’\-]")


def is_noise(text: str, seconds: float) -> bool:
    t = text.strip()
    if len(t) <= 1:
        return True
    low = t.lower()
    if seconds < 4 and any(h.lower() in low for h in _HALLUCINATIONS):
        return True
    if _STOCK_ONLY.match(_SPACE_PUNCT.sub("", t)):
        return True
    return seconds < 1.2 and low in _SHORT_NOISE


def transcribe(model, audio: np.ndarray, cfg: dict, keep_hint_echo: bool = False) -> str:
    segments, _ = model.transcribe(
        audio,
        language=cfg.get("stt_language"),   # the call language; None = detect the language of every sentence
        beam_size=5,
        vad_filter=True,
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
        initial_prompt=cfg.get("stt_hint") or None,
    )
    text = " ".join(s.text.strip() for s in segments).strip()
    hint = (cfg.get("stt_hint") or "").strip()
    if hint and text and text in hint and not keep_hint_echo:  # the recognizer echoed its own hint on noise
        return ""                                               # (standby keeps it: the wake word is in the hint)
    return text


# ----------------------------------------------------------------------------- one turn
LOCK = DATA / "call.lock"
LOCK_FRESH_S = 240  # a call with no activity for this long no longer blocks other windows


def _pid_alive(pid: int) -> bool:
    return vc_platform.pid_alive(pid)


def _other_call_active() -> bool:
    """One microphone and one speaker: only one Claude Code window may hold a call at a time."""
    import os

    try:
        d = json.loads(LOCK.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    return d.get("pid") != os.getpid() and time.time() - float(d.get("ts", 0)) < LOCK_FRESH_S and _pid_alive(d.get("pid", 0))


def _touch_lock(release: bool = False) -> None:
    import os

    try:
        if release:
            LOCK.unlink(missing_ok=True)
        else:
            vc_settings.ensure_data_dir()
            LOCK.write_text(json.dumps({"pid": os.getpid(), "ts": time.time()}), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        log.warning("call lock: %s", e)


# ----------------------------------------------------------------------------- phone bridge
# A call can run on the user's PHONE instead of the PC's microphone and speaker. The phone opens the call page
# served by phone_bridge.py and presses 통화 시작, which arms it; the next call that is not already a PC call
# claims the phone, and from then on that process speaks and listens through the bridge. PC calls are untouched:
# a process that holds the PC call never claims the phone.
HANGUP = "__hangup__"
_NO_PROXY = None


def _bridge_url() -> str:
    try:
        port = int(load_config().get("bridge_port") or 3791)
    except (TypeError, ValueError):
        port = 3791
    return f"http://127.0.0.1:{port}"


def _bridge_request(path: str, data: bytes | None, ctype: str, timeout: float):
    import urllib.request

    global _NO_PROXY
    if _NO_PROXY is None:   # the bridge is on this PC: never send these requests through a system proxy
        _NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    token = vc_settings.TOKEN_FILE.read_text(encoding="utf-8").strip()
    req = urllib.request.Request(_bridge_url() + path, data=data, method="POST" if data is not None else "GET",
                                 headers={"X-Bridge-Token": token, "Content-Type": ctype})
    return _NO_PROXY.open(req, timeout=timeout)


def _bridge_json(path: str, payload: dict | None = None, timeout: float = 3.0) -> dict:
    """Small JSON call to the bridge. Any failure (bridge not running, no token) reads as {'ok': False}."""
    try:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        with _bridge_request(path, body, "application/json", timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return {"ok": False}


def _lock_is_mine() -> bool:
    import os

    try:
        d = json.loads(LOCK.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    return d.get("pid") == os.getpid() and time.time() - float(d.get("ts", 0)) < LOCK_FRESH_S


def _phone_claim() -> bool:
    """True when this process's call runs on the phone (already claimed, or claimed just now)."""
    import os

    if _state().get("pc_call") or _lock_is_mine():
        return False
    return bool(_bridge_json("/api/claim", {"pid": os.getpid()}, timeout=1.5).get("ok"))


def _play_phone(pcm: np.ndarray, rate: int) -> bool:
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(pcm, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
    try:
        with _bridge_request("/api/play", buf.getvalue(), "audio/wav", pcm.size / rate + 40) as r:
            return r.status == 200
    except Exception as e:  # noqa: BLE001
        log.warning("phone play: %s", e)
        return False


def listen_phone(cfg: dict, timeout_s: float, discard_ms: int = 0):
    """One utterance from the phone: float32 audio at 16 kHz, None on timeout, HANGUP when the user pressed 끊기."""
    payload = {"timeout_s": timeout_s, "discard_ms": discard_ms, "silence_ms": cfg["silence_ms"],
               "min_speech_ms": cfg["min_speech_ms"], "max_utterance_s": cfg["max_utterance_s"],
               "vad": cfg["vad_aggressiveness"]}
    try:
        with _bridge_request("/api/listen", json.dumps(payload).encode("utf-8"), "application/json",
                             timeout_s + float(cfg["max_utterance_s"]) + 30) as r:
            if r.headers.get("X-Result") == "hangup":
                return HANGUP
            if r.status != 200:
                return None
            data = r.read()
    except Exception as e:  # noqa: BLE001
        log.warning("phone listen: %s", e)
        return None
    if len(data) < 2:
        return None
    return np.frombuffer(data[: len(data) // 2 * 2], dtype=np.int16).astype(np.float32) / 32768.0


def _stt(get_model, model_info, audio: np.ndarray, cfg: dict, raw: bool = False) -> str:
    """Speech to text. A model this process already holds is used as before. Otherwise the shared model in
    the phone bridge does it (one copy on the GPU for every session); only if the bridge cannot, this process
    loads its own. raw=True keeps a result that only repeats a hint word (used for the wake word)."""
    if not str(model_info()).startswith(("loading", "not loaded")):
        return transcribe(get_model(), audio, cfg, keep_hint_echo=raw)
    try:
        pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16).tobytes()
        with _bridge_request("/api/transcribe" + ("?raw=1" if raw else ""), pcm, "application/octet-stream", 90) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d.get("ok"):
            return str(d.get("text", ""))
    except Exception as e:  # noqa: BLE001
        log.warning("shared STT unavailable (%s); loading a local model", e)
    return transcribe(get_model(), audio, cfg, keep_hint_echo=raw)


# ----------------------------------------------------------------------------- standby and the wake word
# When nobody speaks before the listen timeout, the call does not go back to the model with [무응답] every few
# minutes (each round trip would leave the microphone closed for a few seconds and cost a model turn). The
# microphone stays open here, every sound that looks like speech is transcribed locally, and only an utterance
# that contains a wake word (settings: wake_words) wakes the call.
def wake_rest(text: str, cfg: dict | None = None):
    """None when the wake word is not in the text; otherwise the words that follow it ('' when it stood alone)."""
    m = vc_settings.wake_regex(cfg or load_config()).search(text or "")
    if not m:
        return None
    rest = text[m.end():].strip()
    return rest if len(rest) >= 2 else ""


async def _standby(get_model, model_info, cfg: dict, phone: bool):
    """Wait for the wake word. Returns the words after it, '' for the wake word alone, HANGUP, or None when
    the standby time ran out."""
    st = _state()
    if not st.get("standby_announced"):
        st["standby_announced"] = True
        await speak(cfg["standby_announce"], cfg, phone=phone)
    if phone:
        await asyncio.to_thread(_bridge_json, "/api/standby", {"on": True})
    until = time.time() + float(cfg.get("standby_minutes_phone" if phone else "standby_minutes", 10 if phone else 15)) * 60
    log.info("standby%s", " [phone]" if phone else "")
    try:
        while True:
            remaining = until - time.time()
            if remaining <= 1:
                return None
            if phone:
                audio = await asyncio.to_thread(listen_phone, cfg, min(120.0, remaining), 0)
                if isinstance(audio, str):
                    return HANGUP
            else:
                _touch_lock()  # a long standby must keep the one-window call lock fresh
                audio = await asyncio.to_thread(listen, cfg, min(120.0, remaining), 0, False, "standby")
            if audio is None:
                continue
            text = await asyncio.to_thread(_stt, get_model, model_info, audio, cfg, True)
            rest = wake_rest(text, cfg)
            if rest is None:
                if text:
                    log.info("standby: ignored %d chars (no wake word)", len(text))
                continue
            log.info("standby: woken (%d chars follow)", len(rest))
            return rest
    finally:
        if phone:
            await asyncio.to_thread(_bridge_json, "/api/standby", {"on": False})


def _ending(message: str, wait_for_response: bool) -> bool:
    """A closing line said without waiting for an answer ends the call and frees the call lock (settings:
    end_marker, closing_phrase, idle_closing_phrase)."""
    return (not wait_for_response) and vc_settings.is_end_line(message, load_config())


async def converse(get_model, model_info, message: str, wait_for_response: bool, listen_timeout_s: int) -> str:
    import os

    if await asyncio.to_thread(_phone_claim):
        try:
            return await _converse(get_model, model_info, message, wait_for_response, listen_timeout_s, phone=True)
        finally:
            if _ending(message, wait_for_response):
                _state()["standby_announced"] = False
                await asyncio.to_thread(_bridge_json, "/api/release", {"pid": os.getpid()})
    if _other_call_active():
        return "[통화 불가: 다른 창에서 통화가 진행 중입니다. 그 통화를 끝낸 뒤 다시 켜야 합니다.]"
    st = _state()
    if not st.get("pc_call") or "spk_base" not in st or st.get("spk_token") is None:
        st["pc_call"] = True
        st.pop("spk_base", None)
        _speaker_check()          # which speakers are there as the call starts
        _speaker_watch_start()    # and keep watching them for the whole call
    _touch_lock()
    try:
        _speaker_check()
        result = await _converse(get_model, model_info, message, wait_for_response, listen_timeout_s)
        result = _speaker_notes() + result
    finally:
        ending = _ending(message, wait_for_response)
        _touch_lock(release=ending)
        if ending:
            _state()["pc_call"] = False
            _state()["standby_announced"] = False
            _state()["spk_token"] = None
            _state()["spk_alert"] = ""
            keepalive(load_config(), False)
            _set_state("idle")
    return result


async def _converse(get_model, model_info, message: str, wait_for_response: bool, listen_timeout_s: int,
                    phone: bool = False) -> str:
    cfg = load_config()
    note = ""
    spoke = bool(message.strip())
    if spoke and await speak(message, cfg, phone=phone) == "failed":
        note = "[음성 출력 실패: 방금 말은 사용자에게 들리지 않았음] "
    if not wait_for_response:
        return note + "[말함]"
    deadline = time.time() + float(listen_timeout_s or cfg["listen_timeout_s"])
    first = True
    while True:
        remaining = deadline - time.time()
        if remaining <= 1:
            return note + "[무응답]"
        discard = int(cfg["post_speech_discard_ms"]) if (first and spoke) else 0
        if phone:
            audio = await asyncio.to_thread(listen_phone, cfg, remaining, discard)
            if isinstance(audio, str):  # the user pressed 끊기 on the phone page
                hang = vc_settings.AGENT_RULES[cfg["language"]]["hangup_text"]
                await asyncio.to_thread(_bridge_json, "/api/text", {"who": "user", "text": hang})
                return note + hang
        else:
            audio = await asyncio.to_thread(listen, cfg, remaining, discard, first)
        first = False
        if audio is None:
            # nobody spoke: stand by with the microphone open until the wake word is said
            woke = await _standby(get_model, model_info, cfg, phone)
            if woke is None:
                return note + "[무응답]"
            if woke == HANGUP:
                hang = vc_settings.AGENT_RULES[cfg["language"]]["hangup_text"]
                await asyncio.to_thread(_bridge_json, "/api/text", {"who": "user", "text": hang})
                return note + hang
            if woke:
                if phone:
                    await asyncio.to_thread(_bridge_json, "/api/text", {"who": "user", "text": woke})
                return note + woke
            await speak(cfg["wake_reply"], cfg, phone=phone)   # the wake word alone: answer, then hear the sentence
            deadline = time.time() + float(cfg["listen_timeout_s"])
            first, spoke = True, True
            continue
        t0 = time.time()
        text = await asyncio.to_thread(_stt, get_model, model_info, audio, cfg)
        secs = audio.size / SR
        log.info("heard %.1fs audio -> %d chars in %.1fs (%s)%s", secs, len(text), time.time() - t0, model_info(),
                 " [phone]" if phone else "")
        if text and not is_noise(text, secs):
            if phone:
                await asyncio.to_thread(_bridge_json, "/api/text", {"who": "user", "text": text})
            return note + text
        # noise or a cough: keep listening inside the same call instead of costing a turn


def status(model_info) -> str:
    cfg = load_config()
    try:
        mic = sd.query_devices(cfg["input_device"], "input")["name"]
    except Exception as e:  # noqa: BLE001
        mic = f"error: {e}"
    try:
        spk = sd.query_devices(cfg["output_device"], "output")["name"]
    except Exception as e:  # noqa: BLE001
        spk = f"error: {e}"
    return json.dumps({"microphone": mic, "speaker": spk, "stt": model_info(),
                       "language": cfg["language"],
                       "voice": {x: voices.signature(cfg, x) if provider_ready(cfg, x)
                                 else "edge:" + vc_settings.edge_voice(cfg, x) for x in vc_settings.LANGS},
                       "os": vc_platform.NAME},
                      ensure_ascii=False)
