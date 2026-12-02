# Your own voice (API keys)

English | [한국어](../ko/voices.md) · [Back to the README](../../README.md)

The default voice is the free Microsoft online voice. If you put the key (API key) of a voice service you signed up for into `settings.json`, that service's voice is used instead. The steps are the same for every service.

## Steps

1. Put the service name into `"tts"` (see the table below).
2. Enter the key: either write it directly into the `<service>_api_key` field, or leave that field empty and write the name of an environment variable that holds the key into `<service>_api_key_env`. On Windows, create the environment variable from the Start menu: "Edit the system environment variables" > Environment Variables > User variables > New. After creating it, restart Claude Code and the phone bridge.
3. Choose the voices: you can set one for Korean sentences (`..._korean`) and one for English sentences (`..._english`). The assistant speaks each sentence with the voice for that sentence's language.
4. Save, and listen to the greeting with `/call`. The recorded greeting used for phone calls is made again by itself when the voice changes. If you still hear the Microsoft voice, look in `data\voice-call.log` for a line with "voice ... failed" or "not used" (a wrong key or voice ID, a usage limit reached, or an empty field). These lines never contain the key.

A sentence with a missing field, a failed request, or no answer within `tts_timeout_s` (20 seconds by default) is spoken by the free Microsoft voice of that language instead, so the call does not break off.

## What each service needs

| `tts` value | Service | Required | Used if present |
|---|---|---|---|
| `edge` (default) | the free Microsoft online voice | nothing | `edge_voice_korean`, `edge_voice_english`, `edge_rate` |
| `typecast` | Typecast | the key (`typecast_api_key` or `typecast_api_key_env`, default environment variable name `TYPECAST_API_KEY`), `typecast_voice_id_korean` or `typecast_voice_id_english` | `typecast_model`, `typecast_tempo`, `typecast_pitch`, `typecast_emotion` |
| `openai_compatible` | OpenAI's speech API, and the many servers that copy its request shape (including a voice server running on your own PC) | `openai_base_url` (default `https://api.openai.com/v1`), `openai_model` (default `tts-1`), `openai_voice_korean` / `openai_voice_english` (default `onyx`) | the key (`openai_api_key` or `openai_api_key_env`; leave both empty for a server on your PC that needs no key), `openai_format` (default `mp3`) |
| `elevenlabs` | ElevenLabs | the key (`elevenlabs_api_key` or `elevenlabs_api_key_env`, default `ELEVENLABS_API_KEY`), `elevenlabs_voice_id_korean` or `elevenlabs_voice_id_english` | `elevenlabs_model` (default `eleven_multilingual_v2`) |
| `custom_http` | any other HTTP voice service | `custom_url` | `custom_method`, `custom_headers`, `custom_body`, `custom_audio_json_path`, `custom_voice_korean` / `custom_voice_english`, the key (`custom_api_key` or `custom_api_key_env`) |

## Address rule

Every service address must start with `https://`. The only exception is a voice server running on your PC itself (`http://127.0.0.1`, `http://localhost`). `openai_api_key_env` is left empty on purpose, so that an OpenAI key cannot be sent by mistake to a voice server on your PC.

## Example: Typecast

Sign up at Typecast (https://typecast.ai) and issue an API key on your account page. In the API guide, find the ID (starting with `tc_`) of the voice you want. Check Typecast's own information for whether API use is included in your plan and what it costs. Then fill in three things: `"tts": "typecast"`, `"typecast_api_key": "the key you received"` and `"typecast_voice_id_korean": "tc_..."`. To have English sentences spoken by Typecast too, fill in `typecast_voice_id_english` as well.

## Example: `custom_http`

Suppose a service at `https://tts.example.com/v1/speak` accepts JSON like this:

```
{"input": "<sentence to speak>", "lang": "ko", "speaker": "<voice name>"}
```

It answers with `{"result": {"audio": "<mp3 in base64>"}}` and takes the key in an `Authorization: Bearer <key>` header. In `settings.json` you would write:

```
"tts": "custom_http",
"custom_url": "https://tts.example.com/v1/speak",
"custom_method": "POST",
"custom_headers": {"Authorization": "Bearer {key}"},
"custom_body": {"input": "{text}", "lang": "{language}", "speaker": "{voice}"},
"custom_audio_json_path": "result.audio",
"custom_api_key_env": "EXAMPLE_TTS_KEY",
"custom_voice_korean": "minjun",
"custom_voice_english": "james",
```

- `{text}` (the sentence to speak), `{language}` (`ko` or `en`) and `{voice}` (the voice for that language) are filled into the text inside `custom_body`. Quotation marks and line breaks in the sentence are escaped safely by JSON rules. The same names used in `custom_url` are filled in as well, encoded for an address.
- `{key}` is filled in only in `custom_headers` and `custom_url`.
- If the service returns the sound file itself (mp3, wav and so on), leave `custom_audio_json_path` empty. If it returns base64 inside JSON, write the position joined with dots (`result.audio`, or `items.0.audio` for a list).
- Nothing here runs a program or evaluates an expression. The fields above are filled in as plain text and sent.

## Keeping the key safe

The key lives only in `settings.json` on your PC (or in an environment variable). It is sent nowhere except to that service when a voice is requested, and it is never written to a log (it is removed from error messages too). The settings view on the phone call page can neither accept nor show a key. Do not send a `settings.json` that contains a key to anyone.

## Which services have actually been heard

The author has heard real sound only from `edge` (the free Microsoft voice) and `typecast`, and that was with the original tool, before it was generalized into this package. `openai_compatible`, `elevenlabs` and `custom_http` were built from each service's published request shape. They were tested only against a fake server running on the author's PC: the request shape, the fallback to the Microsoft voice on failure, and that the key is not written to a log. Nobody has entered a key for the real services and listened.

## Adding another voice service in code

The requests for each service are in one file, `app\voices.py`. The single entry point that turns one sentence into sound is the `_synth` function in `app\engine.py`.

## A voice that runs on your own computer (optional, not recommended)

You could attach Qwen3-TTS, an open model that makes the voice on the PC itself instead of an online service. On a mid-range laptop graphics card, though, a 3-second sentence took about 9 seconds to make (about three times slower than the speech itself), which felt sluggish in a call. It is worth trying only with a much faster graphics card. This package does not contain that code.
