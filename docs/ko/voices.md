# 내 목소리로 바꾸기 (API 키)

[English](../en/voices.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

기본 목소리는 무료 Microsoft 온라인 음성입니다. 본인이 가입한 음성 서비스의 키(API 키)를 settings.json에 넣으면 그 목소리로 바꿀 수 있습니다. 어느 서비스든 순서는 같습니다.

## 순서

1. `"tts"`에 쓸 서비스 이름을 넣습니다(아래 표).
2. 키를 넣습니다: `<서비스>_api_key` 칸에 키를 직접 쓰거나, 그 칸은 비워 두고 키를 담은 환경 변수의 이름을 `<서비스>_api_key_env`에 씁니다. Windows의 환경 변수는 시작 메뉴 "시스템 환경 변수 편집" > 환경 변수 > 사용자 변수 > 새로 만들기에서 만듭니다. 만든 뒤에는 Claude Code와 중계 서버를 다시 켭니다.
3. 목소리를 고릅니다: 한국어 문장용(`..._korean`)과 영어 문장용(`..._english`)을 따로 넣을 수 있습니다. 비서는 문장마다 그 문장의 언어에 맞는 목소리로 말합니다.
4. 저장하고 `/call`로 첫 인사말을 들어 봅니다. 폰 통화의 첫 인사말 녹음은 목소리가 바뀌면 저절로 새로 만들어집니다. 그대로 Microsoft 목소리가 나오면 `data\voice-call.log`에서 "voice ... failed" 또는 "not used" 줄을 찾아 봅니다(키·목소리 ID가 틀렸거나, 사용 한도를 넘었거나, 칸이 비어 있는 경우). 이 줄에는 키가 적히지 않습니다.

빠진 칸이 있거나, 요청이 실패하거나, `tts_timeout_s`(기본 20초) 안에 답이 없는 문장은 그 언어의 무료 Microsoft 목소리가 대신 말합니다. 그래서 통화가 끊기지는 않습니다.

## 서비스별로 넣을 것

| `tts` 값 | 서비스 | 꼭 넣을 것 | 있으면 쓰는 것 |
|---|---|---|---|
| `edge` (기본) | 무료 Microsoft 온라인 음성 | 없음 | `edge_voice_korean`, `edge_voice_english`, `edge_rate` |
| `typecast` | Typecast | 키(`typecast_api_key` 또는 `typecast_api_key_env`, 기본 환경 변수 이름 `TYPECAST_API_KEY`), `typecast_voice_id_korean` 또는 `typecast_voice_id_english` | `typecast_model`, `typecast_tempo`, `typecast_pitch`, `typecast_emotion` |
| `openai_compatible` | OpenAI의 음성 API, 그리고 같은 모양을 흉내 낸 여러 서버(내 PC에서 도는 음성 서버 포함) | `openai_base_url`(기본 `https://api.openai.com/v1`), `openai_model`(기본 `tts-1`), `openai_voice_korean` / `openai_voice_english`(기본 `onyx`) | 키(`openai_api_key` 또는 `openai_api_key_env`; 키가 필요 없는 내 PC 서버면 비워 둠), `openai_format`(기본 `mp3`) |
| `elevenlabs` | ElevenLabs | 키(`elevenlabs_api_key` 또는 `elevenlabs_api_key_env`, 기본 `ELEVENLABS_API_KEY`), `elevenlabs_voice_id_korean` 또는 `elevenlabs_voice_id_english` | `elevenlabs_model`(기본 `eleven_multilingual_v2`) |
| `custom_http` | 그 밖의 어떤 HTTP 음성 서비스든 | `custom_url` | `custom_method`, `custom_headers`, `custom_body`, `custom_audio_json_path`, `custom_voice_korean` / `custom_voice_english`, 키(`custom_api_key` 또는 `custom_api_key_env`) |

## 주소 규칙

모든 서비스 주소는 `https://`로 시작해야 합니다. 예외는 내 PC 자신(`http://127.0.0.1`, `http://localhost`)에서 도는 음성 서버뿐입니다. `openai_api_key_env`는 일부러 비워 두었습니다. 내 PC의 음성 서버를 쓰다가 OpenAI 키가 그 서버로 잘못 가는 일을 막기 위해서입니다.

## Typecast 예

Typecast(https://typecast.ai)에 가입해 계정 화면에서 API 키를 발급받습니다. API 안내에서 쓰고 싶은 목소리의 ID(`tc_`로 시작)를 찾습니다. API 사용이 요금제에 들어 있는지, 얼마인지는 Typecast 안내를 직접 확인하십시오. 그다음 `"tts": "typecast"`, `"typecast_api_key": "발급받은 키"`, `"typecast_voice_id_korean": "tc_..."` 세 가지를 채웁니다. 영어 문장도 Typecast로 하려면 `typecast_voice_id_english`도 채웁니다.

## `custom_http` 예

어떤 서비스가 `https://tts.example.com/v1/speak`로 다음과 같은 JSON을 받는다고 합시다.

```
{"input": "<말할 문장>", "lang": "ko", "speaker": "<목소리 이름>"}
```

이 서비스는 `{"result": {"audio": "<base64로 된 mp3>"}}`를 돌려주며 키는 `Authorization: Bearer <키>` 머리글로 받습니다. settings.json에는 이렇게 씁니다.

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

- `{text}`(말할 문장), `{language}`(`ko` 또는 `en`), `{voice}`(그 언어의 목소리)는 `custom_body` 안의 글자에 채워집니다. 문장 속 따옴표나 줄바꿈은 JSON 규칙대로 안전하게 바뀝니다. 같은 이름을 `custom_url`에 쓰면 주소에 맞게 바뀌어 들어갑니다.
- `{key}`는 `custom_headers`와 `custom_url`에만 채워집니다.
- 서비스가 소리 파일(mp3, wav 등)을 그대로 돌려주면 `custom_audio_json_path`를 비워 둡니다. JSON 안에 base64로 넣어 주면 그 위치를 점으로 이어 씁니다(`result.audio`, 목록이면 `items.0.audio`).
- 프로그램을 실행하거나 계산식을 돌리는 기능은 없습니다. 위 칸들을 글자 그대로 채워 보내기만 합니다.

## 키의 안전

키는 내 PC의 settings.json(또는 환경 변수)에만 있습니다. 그 서비스에 목소리를 요청할 때 말고는 어디로도 보내지 않으며 기록에도 남기지 않습니다(오류 문구에서도 지웁니다). 폰 통화 화면의 설정에서는 키를 넣을 수도, 볼 수도 없습니다. 키를 넣은 settings.json을 다른 사람에게 보내지 마십시오.

## 실제로 소리를 내 본 서비스

만든 사람이 실제로 소리를 내 본 것은 `edge`(무료 Microsoft 음성)와 `typecast` 둘뿐입니다(이 배포판을 일반화하기 전의 원래 도구에서). `openai_compatible`, `elevenlabs`, `custom_http`는 각 서비스의 공개된 요청 모양대로 만들었습니다. 시험은 만든 사람의 PC 안에 띄운 가짜 서버로 요청 모양, 실패 시 Microsoft 목소리로 넘어가는 동작, 키가 기록에 남지 않는지만 했습니다. 실제 서비스에 키를 넣고 들어 본 적은 없습니다.

## 다른 음성 서비스를 코드로 붙이려면

서비스별 요청은 `app\voices.py` 한 파일에 있습니다. 문장 하나를 소리로 바꾸는 입구는 `app\engine.py`의 `_synth` 함수 한 곳입니다.

## 내 컴퓨터에서 도는 목소리 (선택, 권하지 않음)

인터넷 음성 대신 PC에서 직접 목소리를 만드는 공개 모델 Qwen3-TTS를 붙일 수도 있습니다. 다만 중급 노트북 그래픽 카드에서 재 보니 3초짜리 문장을 만드는 데 약 9초가 걸려(실제 말 길이보다 약 3배 느림) 통화에는 답답했습니다. 훨씬 빠른 그래픽 카드가 있을 때만 시도할 만합니다. 이 배포판에는 그 코드가 들어 있지 않습니다.
