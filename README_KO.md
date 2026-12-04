[English](README.md) | **한국어**

# Voice-call

**손 쓸 필요 없이 Claude Code와 말로 통화합니다. `/call`을 입력한 뒤에는 말만 하면 됩니다.**

![Windows 10 | 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6)
[![라이선스: FSL-1.1-MIT, source-available](https://img.shields.io/badge/license-FSL--1.1--MIT%20%28source--available%29-blue)](LICENSE.md)
![Claude Code 필요](https://img.shields.io/badge/requires-Claude%20Code-555)

[설치](#설치) · [첫 통화](#첫-통화) · [폰 통화](#폰-통화) · [개인정보](#무엇이-pc-밖으로-나가는가) · [문서](#문서) · [자주 묻는 질문](#자주-묻는-질문)

[![Voice-call 시연: 말로 시키자 Claude Code가 프로젝트 파일을 알려 주고 README 오탈자를 고칩니다](docs/media/demo.gif)](https://github.com/keib918-commits/Voice-call/releases/download/v0.1.2/voice-call-demo.mp4)

*실제 통화 32초입니다. 누르면 소리가 있는 영상이 열립니다.*

Voice-call은 Windows용 Claude Code에 붙여 쓰는 독립 음성 통화 도구입니다. 내가 말하면 Claude Code 대화가 일을 하고 답은 소리로 돌아옵니다. 한국어와 영어를 지원합니다.

## 왜 Voice-call인가

- **손이 자유롭습니다.** `/call` 다음부터는 말만 하면 됩니다. 누를 버튼 없이 "통화 종료"라고 말할 때까지 이어집니다.
- **밖에서 폰으로 겁니다.** 폰이 PC에 있는 Claude Code의 마이크와 스피커가 됩니다.
- **일하는 중에도 통화가 이어집니다.** 말 상대는 가벼운 보조 에이전트(Sonnet)가 맡고 실제 일은 Claude Code 대화가 원래 모델로 합니다.
- **API 키가 필요 없습니다.** 통화는 내 Claude Code 로그인으로 돕니다(구독으로 로그인해 두십시오). 폰 통화는 API 키가 잡히면 멈춥니다.
- **음성 인식은 내 PC에서 합니다.** 목소리를 글자로 바꾸는 일은 PC 안에서 끝나고 인터넷 음성 서비스에는 비서가 할 말만 갑니다.

## 음성 모드도 원격 데스크톱도 아닙니다

Voice-call로 통화하는 상대는 말만 하는 LLM이 아닙니다. 내 프로젝트 폴더에서 일하는 Claude Code입니다. 그래서 목소리로 다루는 것이 내 개발 프로젝트 자체입니다. 말로 코드를 고치게 합니다. 테스트와 명령을 돌리게 한 뒤 결과를 듣습니다. 밖에서도 폰으로 PC에 거는 전화 한 통이면 같은 일을 시킵니다. 작은 화면에서 원격 데스크톱을 벌렸다 좁혔다 하며 글자를 칠 필요가 없습니다. 따로 꾸릴 에이전트도 API 키도 없습니다. 지금 쓰는 Claude Code를 내 구독 로그인 그대로 불러냅니다.

- **내 프로젝트를 목소리로 다룹니다.** 채팅 앱의 음성 모드는 말 상대가 될 모델을 줍니다. 이 통화는 일을 시킬 내 프로젝트를 줍니다. "테스트 돌리고 실패한 것 고쳐 줘."라고 말하면 프로젝트 폴더의 내 Claude Code 대화가 파일을 고치고 명령을 실행합니다. 연결해 둔 도구와 MCP 서버도 그대로 씁니다. 결과는 소리로 읽어 줍니다.
- **밖에서는 원격 데스크톱 대신 전화 한 통입니다.** 폰으로 여는 원격 데스크톱도 내 프로젝트에 닿기는 합니다. 다만 작은 화면을 벌렸다 좁혔다 하며 터치 키보드로 글자를 쳐야 합니다. 눈은 내내 화면에 붙어 있습니다. 여기서는 폰이 PC에 있는 Claude Code의 마이크와 스피커가 됩니다. 프로젝트를 골라 통화를 시작하면 PC에서 그 프로젝트로 Claude Code 세션이 열립니다. 그 뒤로는 칠 글자도 끌고 다닐 화면도 없습니다. 시킬 일을 말하고 결과를 듣습니다.
- **지금 쓰는 Claude Code 그대로입니다.** Voice-call은 내 구독으로 로그인해 둔 Claude Code를 있는 그대로 불러냅니다. 같은 프로젝트에서 같은 도구와 MCP 서버를 씁니다. PC 앞에서는 열어 둔 내 대화에 통화가 붙습니다. 따로 딸려 오는 에이전트나 모델 설정이나 계정은 없습니다. API 키도 필요 없습니다. Voice-call 자체는 무료이며 통화는 내 구독 사용량을 씁니다.
- **받아쓰기는 한쪽으로 갑니다. 통화는 오갑니다.** 누르고 말하는 받아쓰기는 프롬프트를 쳐 줄 뿐 끌고 가는 일은 손에 남깁니다. `/call` 뒤로는 "통화 종료"라고 말할 때까지 누를 키가 없습니다. Claude Code가 일하는 동안 전화는 가벼운 보조 에이전트가 맡습니다. 긴 작업 중에도 어디까지 갔는지 묻거나 다음 일을 시킬 수 있습니다.

| | 채팅 앱 음성 모드 | 누르고 말하는 받아쓰기 | 폰으로 여는 원격 데스크톱 | Voice-call |
|---|---|---|---|---|
| 닿는 곳 | 그 앱 대화창 안의 모델 | 코딩 도구의 입력창 | 내 프로젝트를 포함한 PC 화면 전체 | 프로젝트 폴더의 Claude Code, 내 파일과 명령과 도구와 MCP 서버까지 |
| 무엇으로 도는가 | 그 앱의 모델과 그 앱의 계정 | 글자만 넣어 줌. 일은 글자를 받는 도구가 함 | 화면만 옮겨 줌. 일은 PC에 열어 둔 도구가 함 | 지금 쓰는 Claude Code, 내 구독 로그인 그대로. 같은 프로젝트와 같은 도구와 MCP 서버 |
| 돌아오는 것 | 말로 하는 대답 | 내가 한 말이 글자로 | 읽어야 하는 PC 화면 | 끝난 일: 고친 파일, 실행한 명령, 소리로 읽어 주는 결과 |
| 손과 눈 | 들은 답을 쓰려면 다시 키보드로 | 손으로 누르고 눈으로 읽으며 끌고 감 | 터치 키보드, 화면 확대와 축소, 눈은 화면에 | `/call`부터 "통화 종료"까지 누를 키 없음. 결과는 귀로 들음 |
| 긴 작업이 도는 동안 | 내 프로젝트에서 도는 작업이 없음 | 화면을 지켜봄 | 작은 화면을 지켜봄 | 계속 말함: 어디까지 갔는지 묻거나 다음 일을 시킴 |
| 밖에서 | 그 앱의 대화창에 닿음, PC의 내 프로젝트와는 떨어져 있음 | 키보드 앞에서 씀 | 내 프로젝트에 닿지만 작은 화면을 거침 | 내 사설망으로 거는 전화 한 통: 프로젝트를 고르고 시킬 일을 말하면 결과가 들림. 기록은 통화 화면 아래에 뜸 |
| 목소리를 처리하는 곳 | 앱마다 다름 | 도구마다 다름 | 목소리를 쓰지 않음 | 내 PC 안. 인터넷 음성 서비스에는 비서가 할 말만 감 |
| 비용 | 그 앱의 요금제 | 그 도구의 요금제 | 그 원격 데스크톱 도구의 조건 | Voice-call 자체는 무료. 통화는 내 Claude Code 구독 사용량을 쓰고 API 키는 필요 없음 |

## 작동 방식

Claude Code에 `/call`을 입력하면 통화 창에 양쪽이 한 말이 실시간으로 뜹니다. 말 상대는 보조 에이전트(Sonnet)가 맡고 일은 내 대화가 합니다(표나 경로는 Claude Code 대화창에 적습니다).

```mermaid
flowchart LR
    mic["마이크<br/>PC 또는 폰"] --> stt["음성 인식<br/>내 PC 안"]
    stt --> helper["통화 보조 에이전트<br/>Sonnet, Anthropic에서"]
    helper -- "일 요청" --> main["Claude Code 대화<br/>모델은 Anthropic에서"]
    main -- "결과" --> helper
    helper --> tts["인터넷 음성 서비스"]
    tts --> spk["스피커<br/>PC 또는 폰"]
```

## 설치

필요한 것:

- Windows 10 또는 11, 64비트(Windows 11에서 시험), 마이크와 스피커
- Python 3.12 이상
- 본인 Claude 구독으로 로그인한 Claude Code
- 있으면 좋은 것: NVIDIA 그래픽 카드(음성 인식이 훨씬 빨라짐)

Windows는 PowerShell에서:

```powershell
irm https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1 | iex
```

macOS나 Linux는 터미널에서(시험 단계: macOS는 실행한 적 없음, Linux는 한 번 시험, 실제 통화는 아직 없음):

```sh
curl -fsSL https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh | sh
```

이 명령은 `%USERPROFILE%\Voice-call`(macOS·Linux는 `~/Voice-call`)에 풀고 설치 프로그램을 실행합니다. 직접 받으려면 [Releases 페이지](https://github.com/keib918-commits/Voice-call/releases/latest)의 최신 압축 파일을 옮기지 않을 폴더(예: `C:\voice-call`)에 풀고 `install.cmd`를 더블클릭합니다. 나중에 폴더를 옮겼다면 설치를 다시 실행하십시오.

<details>
<summary>설치 프로그램이 묻는 것</summary>

언어(Enter만 누르면 한국어), 그래픽 카드용 패키지(Enter만 누르면 "아니오", NVIDIA 그래픽 카드가 있으면 "예"를 권함), 이름, `/call` 통화 스킬, 중계 서버 자동 시작을 묻습니다. [질문 전체](docs/ko/install.md)

</details>

설치가 끝나면 열려 있는 Claude Code(VS Code 포함)를 모두 껐다가 다시 켭니다.

## 첫 통화

1. Claude Code에서 일할 프로젝트 폴더를 열고 `/call`을 입력합니다.
2. 통화 창이 뜨고 인사말이 들립니다. 기본값은 "네, 대표님. 말씀하십시오."(영어는 "Yes, boss. Go ahead.")입니다.
3. 말을 하고 1초쯤 쉽니다. 첫 답은 음성 인식 모델을 한 번 내려받느라(그래픽 카드용 약 1.6GB, CPU용 약 0.5GB) 늦습니다.
4. "이 폴더에 어떤 파일이 있는지 알려 줘."라고 시켜 봅니다. 잠시 기다리라는 말 뒤에 결과가 들립니다.
5. 끝낼 때는 "통화 종료"라고 말합니다. "끊어", "그만하자"도 됩니다.

인사말이 들리고 통화 창에 양쪽이 한 말이 적히면 제대로 된 것입니다.

알아 둘 것:

- 아무 말도 들리지 않으면 Windows 설정 > 개인 정보 및 보안 > 마이크에서 "마이크 액세스"와 "데스크톱 앱이 마이크에 액세스하도록 허용"을 켜십시오.
- 45초 동안 말이 없으면 통화가 대기로 바뀝니다. 호출어(기본은 비서 이름)를 부르면 다시 이어집니다. 대기가 약 45분 계속되면 통화가 끝납니다.
- 삭제, 발송, 결제, 게시, 커밋 전에는 목소리로 다시 묻고 분명한 승낙을 기다리라고 통화 스킬이 Claude에게 일러 둡니다. 모델에게 주는 지시일 뿐 잠금장치는 아니므로 Claude Code의 권한 설정은 원하는 대로 맞춰 두십시오.

## 폰 통화

밖에서 폰으로 PC에 전화를 걸 수 있습니다. 양쪽 기기에 같은 계정으로 로그인한 Tailscale과 PC에서 도는 중계 서버가 있어야 합니다. PC는 켜져 로그인된 상태여야 합니다. 폰 통화마다 PC에서 그 프로젝트로 Claude Code 세션이 뒤에서 새로 열리며 승인할 사람이 없으므로 `auto` 권한 모드(`phone_permission_mode`)로 돕니다. 준비 순서: [폰 통화 설정](docs/ko/phone-calls.md)

내 Tailscale 네트워크(tailnet)에 들어온 사람은 누구나 통화 화면을 열어 내 PC의 Claude Code에 일을 시킬 수 있습니다. tailnet을 다른 사람과 같이 쓴다면 `phone_allowed_logins`에 내 로그인만 적고 주소는 알려 주지 마십시오.

## 무엇이 PC 밖으로 나가는가

- **내가 한 말(소리):** 나가지 않습니다. 인식 모델만 Hugging Face에서 한 번 내려받습니다.
- **비서가 할 말:** 글자로 Microsoft 온라인 음성 서비스(또는 키를 넣은 다른 서비스)에 갑니다. 그래서 비서에게 비밀번호, 키, 주민등록번호, 계좌번호는 소리 내어 말하지 말라고 일러 두었습니다.
- **대화 내용:** 글로 칠 때와 같이 Claude Code를 거쳐 Anthropic으로 갑니다. 위의 '비서가 할 말' 말고는 이 도구가 대화를 다른 곳으로 보내지 않습니다.
- **폰 통화:** Tailscale의 암호화된 사설망으로 오갑니다. 기록은 PC에만 남고 폰은 읽어 오기만 합니다. 폰의 설정 화면이 보내는 것은 언어, 비서 이름, 호칭뿐입니다.
- **마이크:** 통화 중과 대기 중에만 열립니다. 대기 중에 들린 말은 PC 안에서 호출어인지만 보고 버립니다.
- **설치와 업데이트:** 패키지는 PyPI에서 받고 GitHub에는 한 줄 설치나 업데이트 명령을 내가 실행할 때만 연결합니다. 이 도구는 사용 통계도 오류 보고도 보내지 않습니다.

전체 목록과 직접 확인하는 방법: [SECURITY.md](SECURITY.md)

## 알려진 한계

- 실제로는 Windows에서만 써 보았습니다([macOS · Linux](docs/ko/macos-linux.md)).
- 비서가 말하는 동안에는 마이크가 닫혀 있어 중간에 끼어들 수 없습니다.
- 통화는 한 번에 한 창에서만 됩니다. 다른 프로젝트로 옮기려면 통화를 끝내고 그 프로젝트의 창에서 `/call`을 입력합니다.
- 무료 음성은 비공식 라이브러리(edge-tts)로 Microsoft Edge의 소리 내어 읽기 서비스를 씁니다. Microsoft가 이를 바꾸거나 막으면 목소리가 나오지 않고 "음성 출력 실패"가 뜹니다.
- 음성 인식은 틀릴 수 있습니다. 특히 고유명사가 그렇습니다([`stt_extra_words`](docs/ko/settings.md#음성-인식)가 도움이 됩니다).
- 통화도 구독 사용량을 씁니다. 말 상대는 Sonnet이 맡고 일은 원래 대화의 모델이 합니다. 판단이 무거운 일은 Opus 보조 에이전트로 넘어갈 수 있습니다.
- 폰 통화는 통화 화면을 앞에 띄워 두어야 하고 승인 창을 누를 사람이 없어 막히는 일이 있습니다([더 보기](docs/ko/phone-calls.md#알아-둘-것)).

## 문서

| 하려는 일 | 여기서 시작 |
|---|---|
| 설치 단계와 질문 전체 | [설치 자세히](docs/ko/install.md) |
| 폰으로 통화하기 | [폰 통화 설정](docs/ko/phone-calls.md) |
| 이름, 언어, 목소리 빠르기, 마이크 | [설정 바꾸기](docs/ko/settings.md) |
| 내 음성 서비스(API 키) | [내 목소리로 바꾸기](docs/ko/voices.md) |
| 뭔가 안 될 때 | [문제 해결](docs/ko/troubleshooting.md) |
| macOS나 Linux | [macOS · Linux](docs/ko/macos-linux.md) |
| 무엇이 어디로 가는지 | [SECURITY.md](SECURITY.md) |

## 업데이트 · 제거

**업데이트.** 이 도구는 스스로 새 판을 확인하지 않습니다. Claude Code와 통화 창, 중계 서버를 끄고 `update.cmd`를 더블클릭합니다(macOS·Linux는 `sh update.sh`). 무엇이든 바꾸기 전에 먼저 묻습니다. [자세히](docs/ko/update.md)

**제거.** Claude Code와 통화 창을 닫고 `uninstall.cmd`를 더블클릭합니다(항목마다 묻습니다). 폰 통화를 썼다면 `tailscale serve --https=8443 off`를 실행하고 마지막으로 폴더를 지웁니다. [자세히](docs/ko/uninstall.md)

## 자주 묻는 질문

<details>
<summary>API 키가 필요한가요?</summary>

필요 없습니다. Claude Code만 구독으로 로그인해 두면 되고 키는 다른 음성 서비스를 쓸 때만 필요합니다([내 목소리로 바꾸기](docs/ko/voices.md)). 폰 통화가 API 키 때문에 멈췄다면 [고치는 법](docs/ko/troubleshooting.md#7-폰-통화를-시작하자-api-키가-잡혀-세션을-멈췄습니다)을 보십시오.

</details>

<details>
<summary>비용이 드나요?</summary>

Voice-call 자체는 무료입니다. 통화는 구독 사용량을 씁니다. 기본 목소리는 무료이고 Tailscale에는 개인용 무료 요금제가 있습니다.

</details>

<details>
<summary>녹음이 남나요?</summary>

소리는 저장하지 않습니다. 통화마다 오간 말은 글자로 PC의 `data\calls\<프로젝트>\<날짜_시각>\transcript.md`에 남고 언제든 지워도 됩니다.

</details>

<details>
<summary>macOS나 Linux에서도 되나요?</summary>

아직 확인되지 않았습니다. macOS에서는 실행해 본 적이 없고 Linux는 한 번 시험했을 뿐 실제 통화는 하지 않았습니다([자세히](docs/ko/macos-linux.md)).

</details>

<details>
<summary>왜 Tailscale을 쓰나요?</summary>

중계 서버를 인터넷에 내놓지 않으려고 씁니다. 중계 서버는 내 PC 안(127.0.0.1)에서만 열리고 밖에서 들어오는 길은 내가 켠 Tailscale Serve 주소 하나뿐이며 그 주소도 내 tailnet 안에서만 열립니다. 포트를 열거나 공개 주소를 만들 일이 없습니다.

</details>

## 라이선스

Voice-call은 Functional Source License 1.1, MIT Future License(FSL-1.1-MIT)를 따르는 source-available 소프트웨어입니다. 전문: [LICENSE.md](LICENSE.md)
개인과 회사 모두 어떤 목적으로든 무료로 쓰고 고치고 나눠 줄 수 있습니다. 다만 그대로든 고쳐서든 Voice-call과 경쟁하는 상용 제품이나 서비스에 넣어 내놓을 수는 없습니다.
각 버전은 공개된 날로부터 2년 뒤 MIT 라이선스로도 쓸 수 있게 됩니다. 함께 설치되는 프로그램의 라이선스: [THIRD_PARTY.md](THIRD_PARTY.md)

Voice-call은 독립 프로젝트입니다. Anthropic이 만들거나 보증하거나 지원하는 제품이 아닙니다. Claude와 Claude Code는 Anthropic의 상표이며 그 밖의 제품 이름도 각 소유자의 것입니다.

## 현재 상태와 문제 알리기

Voice-call은 아직 초기 단계입니다. 이 배포판의 바탕이 된 도구는 만든 사람의 Windows PC에서 매일 쓰고 있습니다. 배포판은 깨끗한 사용자 프로필에 Python 3.14로 [처음부터 끝까지 설치](docs/ko/install.md#시험한-범위)해 통화 서버의 응답과 폰 중계 서버의 화면까지 확인했지만 설치한 사본으로 하는 통화는 아직 해 보지 않았습니다.

문제는 [Issues 페이지](https://github.com/keib918-commits/Voice-call/issues)에 `data\voice-call.log`나 `data\voice-call-bridge.log`의 관련 줄과 함께 알려 주십시오. 키와 개인 정보는 빼 주십시오. 판마다 바뀐 것: [CHANGELOG.md](CHANGELOG.md). 시험 기록: [CHECKLIST.md](CHECKLIST.md)
