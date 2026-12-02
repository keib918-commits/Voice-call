# 문제 해결

[English](../en/troubleshooting.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

기록 파일은 설치 폴더의 `data` 안에 있습니다. 통화는 `data\voice-call.log`, 폰 중계 서버는 `data\voice-call-bridge.log`입니다. 통화 기록은 `data\calls\<프로젝트>\<날짜_시각>\transcript.md`에 남습니다.

## 1. `/call`을 입력했는데 "음성 통화 서버가 연결되지 않았다"고 하거나 아무 일도 없다

- Claude Code를 완전히 껐다가 다시 켰는지 확인합니다.
- PowerShell에서 `claude mcp list`를 실행해 `voice-call`이 연결됨으로 나오는지 봅니다. 없으면 `install.cmd`를 다시 실행합니다.
- `/call` 자체가 없다고 나오면 설치 때 통화 스킬을 설치하지 않은 것입니다. `install.cmd`를 다시 실행해 "예"라고 답합니다.

## 2. 말을 해도 알아듣지 못한다

- Windows 마이크 권한을 확인합니다([첫 통화](../../README_KO.md#첫-통화)의 '알아 둘 것').
- Windows 소리 설정에서 기본 마이크가 쓰려는 장치인지 확인합니다. 아니면 `input_device`를 지정합니다([설정 바꾸기](settings.md#장치)).
- 통화를 끝낸 뒤 Claude Code 대화창에 "voice_status 도구로 통화 장치 상태를 확인해 줘"라고 입력하면 어떤 마이크·스피커·인식 모델·목소리를 쓰는지 알려 줍니다.
- 기록: `data\voice-call.log`

## 3. 목소리가 안 들리거나 첫 음절이 잘린다

- Windows 기본 스피커를 확인합니다. 블루투스 스피커면 `wake_lead_ms`를 늘립니다.
- 인터넷이 끊겼거나 무료 음성 서비스가 막히면 "음성 출력 실패"가 뜹니다([알려진 한계](../../README_KO.md#알려진-한계)).

## 4. 알아듣기까지 너무 오래 걸린다

- 그래픽 카드 메모리가 부족할 수 있습니다. 중계 서버가 켜져 있으면 모든 Claude Code 창이 인식 모델 하나를 같이 씁니다. 꺼져 있으면 통화하는 창마다 따로 올립니다. 중계 서버를 켜 두거나, 오래 열어 둔 Claude Code 창을 닫았다가 다시 엽니다.
- 그래픽 카드가 작으면(4GB 이하) `stt_model_gpu`를 `"small"`이나 `"medium"`으로 바꿉니다. 그래픽 카드가 아예 안 되면 `stt_device`를 `"cpu"`로.
- 그래픽 카드용 패키지를 설치하지 않았으면 CPU로 돕니다. `data\voice-call.log`에 "on CPU" 가 보이면 그 경우입니다.

## 5. "[통화 불가: 다른 창에서 통화가 진행 중입니다]"

- 다른 Claude Code 창에서 통화가 돌고 있습니다. 그 창에서 "통화 종료"라고 말해 끝냅니다. 그 창을 그냥 닫았다면 몇 분 안에 저절로 풀립니다.

## 6. 폰 화면에 "끊김 · 다시 연결 중"이 계속 나오거나 주소가 열리지 않는다

- PC가 켜져 있고 로그인돼 있는지, 중계 서버가 도는지 확인합니다(작업 관리자 > 세부 정보에 pythonw.exe). 안 돌면 [폰 통화 설정 2단계](phone-calls.md#2-중계-서버-켜기)처럼 켭니다.
- PC와 폰의 Tailscale이 둘 다 켜져 있고 같은 계정인지 확인합니다.
- PC에서 `tailscale serve status`로 통로가 열려 있는지 확인합니다. 없으면 [폰 통화 설정 3단계](phone-calls.md#3-폰에서-pc로-들어오는-통로-열기-한-번만)의 명령을 다시 실행합니다.
- 화면에 "forbidden" 이 나오면 `phone_allowed_logins`에 내 로그인 이메일이 맞게 적혔는지 봅니다.
- 중계 서버 기록: `data\voice-call-bridge.log`. 포트 충돌 오류가 보이면 `bridge_port`를 바꿉니다([설정 바꾸기](settings.md#폰-통화)).

## 7. 폰 통화를 시작하자 "API 키가 잡혀 세션을 멈췄습니다"

- 폰 통화는 구독 로그인으로만 돌게 되어 있습니다. 그래서 Claude Code가 API 키로 돌려고 하면 일을 시작하기 전에 멈춥니다. `ANTHROPIC_API_KEY` 환경 변수는 도구가 알아서 빼지만 Claude Code 설정 파일이나 로그인 정보에 API 키가 들어 있으면 멈춥니다.
- Claude Code를 실행해 `/status`로 로그인 방식을 확인합니다. 구독 계정이 아니면 `/login`으로 구독 계정에 다시 로그인합니다.

## 8. 폰에 "Claude Code 세션이 시작되지 못했습니다" 또는 "프로젝트 폴더 또는 모델을 찾지 못했습니다"

- `bridge_projects.json`의 경로가 실제 폴더인지, 역슬래시를 두 번 썼는지 확인합니다.
- 고른 모델을 내 요금제에서 쓸 수 없을 수 있습니다. Sonnet으로 다시 걸어 봅니다.
- Claude Code가 로그인돼 있는지 확인합니다(PC에서 `claude`를 한 번 실행).
- 권한 모드 문제면 `phone_permission_mode`를 `"acceptEdits"`로 바꿉니다.
- Claude Code를 찾지 못한다고 나오면 `claude_path`에 `claude.exe`의 전체 경로를 적습니다.
- 자세한 원인은 `data\voice-call-bridge.log`에 있습니다.

## 9. 폰의 설정 화면에서 "저장"이 안 된다

- "통화 중에는 바꿀 수 없습니다"가 뜨면 폰이나 PC에서 통화가 돌고 있는 것입니다. 끊은 뒤 다시 저장합니다.
- "허용되지 않은 접속"이 뜨면 Tailscale 주소(`...ts.net`)가 아닌 다른 주소로 페이지를 열었거나, `phone_allowed_logins`에 내 로그인이 없는 경우입니다.
