# 설치 자세히

[English](../en/install.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

## 필요한 것

- **Windows 10 또는 11, 64비트(Windows 11에서 시험).** 이 문서들의 설치·사용 설명은 Windows 기준입니다. macOS와 Linux는 [macOS · Linux](macos-linux.md)를 보십시오.
- **Python 3.12 이상.** https://www.python.org/downloads/ 에서 "Windows installer (64-bit)"를 받습니다. 설치 첫 화면에서 "Add python.exe to PATH"에 체크하십시오.
- **Claude Code와 본인의 Claude 구독**(Pro, Max 등). Claude Code를 설치한 뒤 한 번 실행해 본인 계정으로 로그인해 두어야 합니다. 이 도구는 Anthropic API 키를 따로 쓰지 않고 Claude Code 로그인으로 돌므로 구독으로 로그인하십시오. 폰 통화는 Claude Code가 API 키로 돌려고 하면 일을 시작하기 전에 멈춥니다.
- **마이크와 스피커.** 노트북 내장, 이어폰, 헤드셋 모두 됩니다.
- **인터넷 연결.** 답하는 목소리를 만들 때, 그리고 첫 통화 때 음성 인식 모델을 한 번 내려받을 때 필요합니다.
- **있으면 좋은 것: NVIDIA 그래픽 카드.** 음성 인식이 훨씬 빨라집니다. 없으면 CPU로 돌고 한 문장 인식에 몇 초 더 걸립니다.
- **폰 통화를 쓸 경우에만:** Tailscale 계정(개인용 무료 요금제가 있습니다)과, PC와 폰 양쪽에 설치한 Tailscale 앱.

## 설치하기

Windows는 PowerShell에서:

```powershell
irm https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1 | iex
```

macOS나 Linux는 터미널에서:

```sh
curl -fsSL https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh | sh
```

한 줄 설치 명령은 GitHub에서 최신 릴리스를 받아 SHA-256을 확인한 뒤 `%USERPROFILE%\Voice-call`(macOS·Linux는 `~/Voice-call`)에 풀고 아래의 설치 프로그램을 시작합니다. 그 폴더가 이미 있고 비어 있지 않으면 아무것도 바꾸지 않고 멈춥니다. 다른 폴더에 설치하려면 먼저 환경 변수 `VOICE_CALL_GET_DEST`를 정하십시오. macOS·Linux에서는 `curl`, `unzip`, 그리고 `sha256sum`이나 `shasum`이 있어야 합니다.

직접 받아 설치하려면 [Releases 페이지](https://github.com/keib918-commits/Voice-call/releases/latest)에서 최신 압축 파일을 받아 옮기지 않을 폴더(예: `C:\voice-call`)에 풉니다. 그 폴더의 `install.cmd`를 더블클릭합니다. PowerShell에 익숙하면 그 폴더에서 `powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1`을 실행해도 같습니다. 설치한 뒤에는 폴더를 옮기지 마십시오. 옮겼다면 설치를 다시 실행하면 됩니다.

## 설치 프로그램이 묻는 것

1. **맨 먼저 언어:** `1` = 한국어, `2` = English (Enter만 누르면 한국어). 고른 언어에 맞춰 설치 안내 글, 폰 통화 화면과 PC 통화 창의 글, 비서의 목소리(한국어 남성 / 영어 남성), 음성 인식, 비서가 말하는 문구가 함께 정해집니다. 나중에 폰 통화 화면의 '설정'이나 settings.json의 `language`로 바꿀 수 있습니다.
2. **Python과 Claude Code 확인.** Python 3.12 이상이 없으면 무엇을 설치해야 하는지 알려 주고 멈춥니다. 설치한 뒤 다시 실행하십시오. Claude Code가 없으면 설치 명령을 보여 주고 Claude Code 없이 계속할지 묻습니다. 계속하면 마지막에 직접 실행할 등록 명령을 보여 줍니다.
3. 필요한 패키지를 이 폴더 안(`.venv`)에 설치합니다. 몇 분 걸립니다.
4. NVIDIA 그래픽 카드가 있으면 그래픽 카드용 추가 패키지(약 1GB)를 설치할지 묻습니다. Enter만 누르면 "아니오"이고 권장은 "예"입니다.
5. **이름:** 비서의 이름, 비서가 나를 부를 호칭, 대기 중인 통화를 깨우는 말(호출어)을 묻습니다. 대괄호 안에 고른 언어의 기본값(한국어: 이름 "비서", 호칭 "대표님" / English: "Assistant", "boss", 호출어는 입력한 이름)이 보이고 Enter만 누르면 그 값을 씁니다. 예를 들어 이름을 "자비스", 호칭을 "사장님"으로 정하면 폰 화면 제목과 홈 화면 앱 이름은 "자비스"가 되고 통화는 "네, 사장님. 말씀하십시오."로 시작합니다. 언어와 이 세 질문은 처음 설치할 때 한 번만 나옵니다. 나중에 바꾸려면 폰 통화 화면의 '설정'([폰 통화 설정 7단계](phone-calls.md#7-폰에서-설정-바꾸기))이나 [settings.json](settings.md)을 씁니다.
6. Claude Code에 `voice-call` 서버가 이미 등록돼 있으면 이 폴더를 가리키도록 다시 등록할지 묻습니다.
7. 통화 스킬(`/call`)을 설치할지 묻습니다. "예"라고 답하십시오. 같은 이름의 스킬이 이미 있으면 따로 묻고 기존 폴더는 지우지 않고 이름을 바꿔 옆에 둡니다.
8. 폰 통화용 중계 서버를 Windows 로그인 때 자동으로 켤지 묻습니다. 폰 통화를 쓸 거면 "예", PC에서만 쓸 거면 "아니오". 이어서 중계 서버를 지금 켤지 물을 수 있습니다.
9. 마지막에 폰 통화용 Tailscale 명령을 보여 줍니다. 실행은 하지 않습니다.

## 설치한 뒤

열려 있는 Claude Code(VS Code 포함)를 모두 껐다가 다시 켭니다. 새로 등록한 음성 통화 서버는 다시 켠 뒤부터 보입니다.

설치는 여러 번 실행해도 됩니다. 이미 있는 설정과 기록은 그대로 둡니다. 이미 있는 Claude Code 등록이나 통화 스킬은 "예"라고 답할 때만 바꿉니다.

## 시험한 범위

지금까지 따로 떼어 놓은 환경에서 두 번 설치해 보았고 두 번 모두 Python 3.14.3이었습니다. 설치 프로그램은 Python 3.12에서 시험했다고 알린 뒤 그대로 진행합니다. 첫 번째는 2026년 12월 1일 만든 사람의 PC에서 사용자 폴더를 임시 폴더로 바꾼 별도 폴더로 돌렸고 약 3분 걸려 종료 코드 0으로 끝났습니다. 패키지, 설정 파일, Claude Code 등록, 스킬 복사가 모두 됐고 프로그램 불러오기와 무료 음성으로 한 문장 만들기까지 됐습니다. 두 번째는 2026년 12월 2일 아직 릴리스하지 않은 현재 파일로 깨끗한 사용자 프로필에서 `install.ps1`을 돌렸고 208초 만에 종료 코드 0으로 끝났습니다. 통화 서버가 MCP 연결 확인에 두 도구(`converse`, `voice_status`)로 답했고 폰 중계 서버가 기본값이 아닌 포트에서 화면을 내주었습니다. 두 번 모두 그래픽 카드용 패키지는 설치하지 않았고 두 번째는 Claude Code에 로그인하지 않은 상태였습니다. 설치한 사본으로 하는 실제 통화는 아직 해 보지 않았고 폰 통화도 이 배포판으로는 시험하지 못했습니다. 전체 기록은 [CHECKLIST.md](../../CHECKLIST.md)에 있습니다.
