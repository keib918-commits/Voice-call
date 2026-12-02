# 설정 바꾸기 (settings.json)

[English](../en/settings.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

설치 폴더의 `settings.json`을 메모장으로 열어 고치고 저장합니다(인코딩은 UTF-8). 대부분은 다음 말부터 바로 반영됩니다. 형식이 틀리면 전체가 무시되고 기본값으로 돌아가니, 따옴표와 쉼표를 지우지 않도록 조심하십시오. 원래 값은 `settings.example.json`에 있습니다.

언어, 비서 이름, 호칭 세 가지는 폰 통화 화면의 '설정'에서도 바꿀 수 있습니다([폰 통화 설정 7단계](phone-calls.md#7-폰에서-설정-바꾸기)).

## 언어

- `language` — `"ko"`(한국어, 기본) 또는 `"en"`(English). 이 값 하나로 다음이 함께 바뀝니다: 비어 있는 이름·호칭의 기본값, 비서가 말하는 문구, 음성 인식 언어, 기본 목소리(한국어 `ko-KR-InJoonNeural` / 영어 `en-US-GuyNeural`, 둘 다 남성), 폰 통화 화면과 PC 통화 창의 글, 통화 에이전트가 기본으로 쓰는 말. 내가 통화 중에 다른 언어로 말하면 비서는 내가 마지막에 쓴 언어로 답합니다. 폰 통화 화면의 '설정'에서도 바꿀 수 있습니다.
- `stt_language` — 보통은 비워 둡니다(= `language`). 한 통화에서 한국어와 영어를 자주 섞어 말한다면 `"auto"`(문장마다 언어를 알아냄)로 바꿔 보십시오. 짧은 문장에서는 언어를 잘못 고를 수 있습니다.

## 이름과 말투

설치 때 정한 값이 들어 있습니다.

- `assistant_name` — 비서 이름. 폰 화면 제목, 브라우저 탭 제목, 홈 화면 앱 이름, PC 통화 창 제목, 통화 기록에 이 이름만 쓰입니다. 비우면 한국어 "비서" / 영어 "Assistant".
- `user_title` — 비서가 나를 부르는 호칭. 비우면 한국어 "대표님" / 영어 "boss".
- `wake_words` — 대기 중에 부르면 깨어나는 말의 목록. 예: `["자비스", "자비스야", "재비스"]`. 첫 번째 것이 대기 안내와 화면 안내에 쓰입니다. 음성 인식이 이름을 자꾸 다르게 받아 적으면(예: "자비스"를 "재비스"로) 그 표기를 목록에 더 넣어 두면 됩니다. 비서 이름은 목록에 없어도 항상 깨우는 말로 통합니다.
- 말하는 문구 여섯 개 — `greeting`(통화 시작 인사), `wake_reply`(호출어에만 하는 대답), `standby_announce`(대기 안내), `handoff_phrase`(일을 넘길 때), `closing_phrase`(통화를 끝낼 때), `idle_closing_phrase`(말이 없어 끝낼 때). 비워 두면(`""`) 언어·이름·호칭·호출어로 자동으로 만들어집니다. 영어(`"en"`, 호칭 "boss", 호출어 "Assistant")라면 차례로 "Yes, boss. Go ahead." / "Yes, boss." / "I'll stand by. Say Assistant when you need me." / "Let me check, boss. One moment, please." / "Got it, boss. Ending the call." / "I haven't heard anything, so I'm ending the call. Start a new call whenever you need me." 입니다. 한국어로 호칭이 "사장님", 호출어가 "자비스"라면:
  - 통화 시작: "네, 사장님. 말씀하십시오."
  - 호출어에만 대답: "네, 사장님."
  - 대기 안내: "대기하겠습니다. 부르실 때는 자비스라고 하십시오."
  - 일을 넘길 때: "확인하겠습니다, 사장님. 잠시만 기다려 주십시오."
  - 통화를 끝낼 때: "알겠습니다, 사장님. 통화를 종료합니다."
  - 말이 없어 끝낼 때: "말씀이 없어 통화를 종료하겠습니다. 다시 부르시려면 통화를 켜 주십시오."

  그래서 이름이나 호칭만 바꿔도 말이 서로 맞습니다. 문구를 직접 쓰면 쓴 그대로 말합니다.
- `end_marker` — 통화를 끝내는 말에 들어 있어야 하는 글자(비우면 한국어 "통화를 종료" / 영어 "Ending the call"). 이 글자가 든 종료 문구가 나와야 마이크가 다른 창에 풀립니다. "통화를 종료"와 "Ending the call"은 언어와 관계없이 항상 통하고 자동으로 만든 종료 문구에는 항상 들어가므로 보통은 바꾸지 마십시오. `closing_phrase`를 직접 쓸 때도 둘 중 하나를 넣는 것이 안전합니다(넣지 않아도 그 문구와 똑같이 말하면 통화는 끝납니다).

## 목소리

자세한 방법은 [내 목소리로 바꾸기](voices.md)에 있습니다.

- `tts` — 목소리를 만드는 서비스. `"edge"`(기본, 무료 Microsoft 온라인 음성), `"typecast"`, `"openai_compatible"`, `"elevenlabs"`, `"custom_http"` 중 하나. `edge` 말고는 내 키가 필요합니다([내 목소리로 바꾸기](voices.md)).
- 문장마다 그 문장의 언어(한글이 많으면 한국어, 아니면 영어)에 맞는 목소리로 말합니다.
- `edge_voice_korean`, `edge_voice_english` — 무료 음성의 목소리. 비우면 `ko-KR-InJoonNeural`(남성) / `en-US-GuyNeural`(남성). 다른 예: 한국어 `ko-KR-SunHiNeural`(여성), `ko-KR-HyunsuMultilingualNeural`. 영어 목소리 목록은 `& "<설치 폴더>\.venv\Scripts\edge-tts.exe" --list-voices`로 볼 수 있습니다(인터넷 필요). 두 기본 목소리는 2026년 12월 1일에 실제 목록에 있는 것을 확인했습니다. 나중에 목소리가 나오지 않으면 목록에 있는 다른 이름으로 바꾸십시오.
- `edge_rate` — 무료 음성의 빠르기. 예: `"+0%"`, `"+15%"`.

## 음성 인식

- `stt_device` — `"auto"`(그래픽 카드가 되면 그래픽 카드, 아니면 CPU), `"cuda"`(그래픽 카드), `"cpu"`.
- `stt_model_gpu`, `stt_model_cpu` — 인식 모델 크기. 기본은 그래픽 카드 `large-v3-turbo`, CPU `small`. CPU가 느리면 `base`, 정확도가 아쉬우면 `medium`.
- `stt_extra_words` — 자주 쓰는 고유명사(프로젝트 이름, 사람 이름)를 적어 두면 더 정확히 받아 적습니다. 예: `["홍길동", "알파 프로젝트"]`
- `silence_ms` — 말을 멈춘 뒤 이만큼(밀리초) 조용하면 한 문장이 끝난 것으로 봅니다. 말을 하다 끊기면 늘리고(예: 1500) 답이 늦게 시작되면 줄입니다.
- `listen_timeout_s`, `standby_minutes`, `standby_minutes_phone` — 대기로 넘어가기까지의 시간(초), 대기 시간(분).
- `vad_aggressiveness` — 0~3. 주변 소음을 말로 잘못 알아들으면 올립니다.

## 장치

- `input_device`, `output_device` — `null`이면 Windows 기본 마이크·스피커. 다른 장치를 쓰려면 번호를 넣습니다. 번호 목록은 PowerShell에서 `& "<설치 폴더>\.venv\Scripts\python.exe" -m sounddevice`로 봅니다.
- `speaker_watch`, `fallback_speaker` — PC 통화 중 블루투스 스피커가 끊기면 알려 주고 노트북 내장 스피커(이름에 `fallback_speaker` 글자가 든 장치, 기본 "Realtek")로 말합니다. 통화를 시작할 때(또는 통화 중에) Windows 기본 출력이 모니터이면 목소리가 소리 없는 곳으로 가지 않도록 역시 내장 스피커로 말하고 통화 창에 알립니다. 필요 없으면 `speaker_watch`를 `false`로.
- `wake_lead_ms` — 블루투스 스피커가 첫 음절을 삼키면 늘립니다(예: 1500).

## 폰 통화

- `bridge_port` — 중계 서버 포트(기본 3791). 다른 프로그램이 이 번호를 쓰고 있을 때만 바꿉니다. 바꾼 뒤에는 중계 서버를 다시 켜고 `tailscale serve` 명령의 번호도 맞춥니다.
- `phone_permission_mode` — 폰 통화 때 여는 Claude Code 대화의 권한 모드. 기본 `"auto"`. 내 계정에서 auto를 쓸 수 없어 통화가 시작되지 않으면 `"acceptEdits"`(파일 수정만 자동 승인, 명령 실행은 막힘)로 바꿉니다.
- `phone_allowed_logins` — 폰 통화 화면을 열 수 있는 Tailscale 로그인 이메일 목록. 비워 두면 내 tailnet의 누구나.
- `phone_extra_hosts` — 보통은 비워 둡니다(`*.ts.net` 주소와 PC 자신은 항상 허용).
- `claude_path` — Claude Code를 자동으로 못 찾을 때 `claude.exe`의 전체 경로.
