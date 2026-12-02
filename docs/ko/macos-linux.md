# macOS · Linux

[English](../en/macos-linux.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

Windows가 기본이고 만든 사람이 실제로 통화해 본 것도 Windows뿐입니다. macOS와 Linux는 같은 프로그램을 쓸 수 있게 준비해 두었습니다. **macOS에서는 한 번도 실행해 본 적이 없습니다.** Linux는 WSL2(Ubuntu 24.04)에서 한 번 시험했고 그때도 실제 통화는 하지 않았습니다(아래 "Linux에서 시험한 것"). 막히면 아래 "가장 막히기 쉬운 세 곳"부터 보십시오.

## 준비해 둔 것

- `install.sh` / `uninstall.sh`: Windows 설치·제거와 같은 일을 하는 셸 스크립트입니다(언어 질문 먼저, Python 3.12 이상 확인, `.venv`, 패키지, 설정 질문, 토큰, Claude Code 등록 또는 등록 명령 출력, 통화 스킬 복사). 폴더에서 `sh install.sh`로 실행합니다(또는 `chmod +x install.sh uninstall.sh`를 한 번 한 뒤 `./install.sh`).
- 시스템 패키지는 설치하지 않고 목록만 보여 줍니다. Linux: PortAudio(데비안·우분투 `libportaudio2`, 페도라 `portaudio`), 통화 창용 tkinter(`python3-tk` / `python3-tkinter`). 우분투는 가상 환경을 만드는 `python3.12-venv`도 먼저 설치합니다. 소리 장치가 하나도 보이지 않으면(WSL 등) `libasound2-plugins`를 설치합니다. macOS: python.org의 Python이면 따로 필요 없고 Homebrew의 Python이면 `python-tk@3.12`. FFmpeg 라이브러리는 PyAV 설치 파일에 들어 있어 보통 필요 없습니다.
- 폰 통화용 중계 서버를 로그인 때 켜는 설정은 설치하지 않고 그대로 쓸 수 있는 내용을 화면에 출력합니다: Linux는 systemd 사용자 서비스 파일, macOS는 launchd plist 파일. 저장하고 등록하는 명령도 함께 나옵니다. 지금 한 번만 켜는 명령도 보여 주고 바로 켤지 묻습니다.
- 운영 체제마다 다른 부분은 `app\vc_platform.py` 한 곳에 모았습니다: 소리 재생(Windows는 Windows 기본 재생, 그 밖은 sounddevice), 스피커 끊김 감시(Windows 전용, 다른 시스템에서는 꺼짐), 창 없이 프로그램 띄우기, Claude Code 찾기, 통화 창 글꼴과 제목 표시줄. 통화 창은 `app/show_window.py`가 띄웁니다.
- 업데이트는 `sh update.sh`, 제거는 `sh uninstall.sh`입니다([업데이트](update.md), [제거](uninstall.md)).

## 가장 막히기 쉬운 세 곳

1. macOS 마이크 권한: 처음 통화할 때 Claude Code를 돌리는 앱(터미널 또는 VS Code)이 마이크를 써도 되는지 묻습니다. "허용"을 누릅니다. 이미 거절했다면 시스템 설정 > 개인정보 보호 및 보안 > 마이크에서 그 앱을 켜고 앱을 다시 켭니다.
2. Linux의 PortAudio/ALSA: `sounddevice`가 PortAudio 라이브러리를 못 찾거나(위 패키지 설치) 마이크·스피커가 엉뚱한 장치로 잡힐 수 있습니다. `.venv/bin/python -m sounddevice`로 장치 목록을 보고 settings.json의 `input_device` / `output_device`에 번호를 넣습니다. PulseAudio·PipeWire를 쓰는 시스템에서는 보통 `pulse` 또는 `default` 장치가 맞습니다.
3. Mac에는 CUDA가 없습니다: 음성 인식은 언제나 프로세서에서 작은 모델(`small`)로 돕니다. 한 문장에 몇 초 걸릴 수 있고 느리면 `stt_model_cpu`를 `"base"`로 바꿉니다. Linux에서 NVIDIA 그래픽 카드를 쓰려면 그래픽 카드용 패키지를 설치합니다. pip로 받은 CUDA 라이브러리는 프로그램이 직접 불러오므로 보통은 `LD_LIBRARY_PATH`를 손대지 않아도 됩니다. 라이브러리를 불러오는 것까지만 확인했고 그래픽 카드로 인식을 돌려 본 적은 없습니다. 그래도 그래픽 카드를 쓰지 못하면 pip로 받은 CUDA 라이브러리 폴더(`.venv/lib/python3.12/site-packages/nvidia/*/lib`)를 `LD_LIBRARY_PATH`에 넣어 보십시오.

## Linux에서 시험한 것

2026년 12월 1일 WSL2의 새 Ubuntu 24.04(Python 3.12, 일반 사용자, Claude Code 로그인 없음)에서 한 번 돌렸습니다. 소리와 창은 WSLg로만 나왔습니다.

- 된 것: `sh install.sh`가 끝까지 됨(`python3.12-venv`가 없어 처음 실패했을 때 남은 반쪽짜리 `.venv`를 다시 쓰던 문제는 고침), `libportaudio2`와 `python3-tk`를 설치한 뒤 프로그램 전체 불러오기, Claude Code와 이어지는 음성 통화 서버의 기본 응답, 폰 중계 서버(화면과 프로젝트 목록, 낯선 주소와 토큰 없는 요청 거부), 설치 프로그램이 보여 준 systemd 사용자 서비스(검사 통과, 배포판을 다시 시작한 뒤 스스로 켜짐), 무료 음성으로 한 문장 만들기, 프로세서 음성 인식(`tiny` 모델이 그 문장을 그대로 받아 적음), `update.sh`가 중계 서버가 돌 때 거부하고 인터넷이 없을 때와 HTTP 404에서 설치를 그대로 둔 채 멈춤, `uninstall.sh`로 스킬·`data`·설정·`.venv` 지우기.
- WSLg에서만 본 것: 소리 장치는 `libasound2-plugins`를 설치한 뒤에야 PulseAudio 장치 하나로 보였습니다. 통화 창은 떴지만 최소 설치 이미지에 한글 글꼴이 없었습니다. 실제 사운드 카드 시험은 아닙니다.
- 해 보지 않은 것: 실제 통화(`/call`, Claude Code 로그인 필요), 실제 사운드 카드·마이크·스피커(ALSA 하드웨어 장치, 기본 PipeWire, 블루투스), 그래픽 카드로 하는 음성 인식, Tailscale을 거친 폰 통화, 실제 데스크톱에서 로그아웃·로그인했을 때의 systemd 서비스, GNOME·KDE 데스크톱의 통화 창과 한글 표시, 페도라 패키지 이름, Python 3.13 / 3.14.

## 아직 남은 문제

- `uninstall.sh`는 직접 등록한 systemd 서비스를 끄지 않고 지우는 명령만 보여 줍니다. 그 명령을 실행하지 않으면 서비스가 계속 다시 켜지려고 합니다.
- 설치 프로그램의 안내 세 곳이 Linux에서도 "PowerShell", "메모장", `install.ps1`이라고 씁니다. 각각 터미널, 쓰는 편집기, `install.sh`로 읽으십시오.
- GitHub가 404로 답해도 업데이트 명령은 연결하지 못했다고 표시합니다.
- `bridge_projects.example.json`의 예시 경로는 Windows 경로뿐입니다.
