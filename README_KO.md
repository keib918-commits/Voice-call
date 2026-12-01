# 음성 통화 도구 (Claude Code용) 안내서

## 1. 이것은 무엇인가

PC의 Claude Code와 손을 쓰지 않고 말로 대화하는 도구입니다.

- Claude Code 대화창에 `/call` 을 입력하면 통화가 시작됩니다. 말을 하고 잠깐 쉬면 PC가 알아듣고, Claude가 음성으로 답합니다. 버튼을 누를 필요가 없고, "통화 종료"라고 말할 때까지 이어집니다.
- 말을 주고받는 일은 가벼운 모델(Sonnet)의 보조 에이전트가 맡고, 실제 일(파일 확인, 수정, 분석)은 원래 열어 둔 대화가 합니다. 통화 중에 일을 시키면 보조 에이전트가 원래 대화에 넘기고, 결과를 음성으로 알려 줍니다.
- 통화하는 동안 PC 화면 구석에 통화 창이 떠서 양쪽이 한 말을 실시간으로 보여 줍니다.
- 선택 기능: 밖에서 폰으로 PC에 전화를 걸 수 있습니다. 폰이 마이크와 스피커 역할을 하고, 일은 집이나 사무실 PC의 Claude Code가 합니다(Tailscale 필요).

음성 인식은 내 PC 안에서 돌고, 답하는 목소리는 인터넷 음성 서비스로 만듭니다(7장 참고).

## 2. 필요한 것

- Windows 10 또는 11 (64비트). 이 안내서의 설치·사용 설명은 Windows 기준입니다. macOS와 Linux용 설치도 준비돼 있지만 한 번도 실행해 본 적이 없습니다(11장).
- Python 3.12 — https://www.python.org/downloads/ 에서 "Windows installer (64-bit)"를 받습니다. 설치 첫 화면에서 "Add python.exe to PATH"에 체크하십시오. 3.12 이상이면 됩니다. 만든 사람의 설치 시험은 3.14에서 한 번 통과했습니다(패키지 설치와 프로그램 불러오기까지).
- Claude Code와 본인의 Claude 구독(Pro, Max 등). 설치한 뒤 한 번 실행해 본인 계정으로 로그인해 두어야 합니다. 이 도구는 구독 로그인으로만 돌도록 만들어져 있고, 사용량 과금(API 키) 방식은 쓰지 않습니다.
- 마이크와 스피커(노트북 내장, 이어폰, 헤드셋 모두 됩니다).
- 인터넷 연결 (답하는 목소리를 만들 때, 그리고 첫 통화 때 음성 인식 모델을 한 번 내려받을 때).
- 있으면 좋은 것: NVIDIA 그래픽 카드. 음성 인식이 훨씬 빨라집니다. 없으면 CPU로 돌고, 한 문장 인식에 몇 초 더 걸립니다.
- 폰 통화를 쓸 경우에만: Tailscale 계정(개인용 무료 요금제가 있습니다)과, PC와 폰 양쪽에 설치한 Tailscale 앱.

## 3. 설치

1. 받은 폴더를 원하는 곳에 둡니다. 예: `C:\voice-call`. 설치한 뒤에는 폴더를 옮기지 마십시오(옮겼다면 설치를 다시 실행하면 됩니다).
2. 폴더 안의 `install.cmd` 를 더블클릭합니다. (PowerShell에 익숙하면 폴더에서 `powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1` 을 실행해도 같습니다.)
3. 설치 프로그램이 차례로 확인하고 묻습니다.
   - 맨 먼저 언어를 묻습니다: `1` = 한국어, `2` = English (Enter만 누르면 한국어). 고른 언어에 맞춰 설치 안내 글, 폰 통화 화면과 PC 통화 창의 글, 비서의 목소리(한국어 남성 / 영어 남성), 음성 인식, 비서가 말하는 문구가 함께 정해집니다. 나중에 폰 통화 화면의 '설정'이나 settings.json의 `language` 로 바꿀 수 있습니다.
   - Python과 Claude Code가 없으면 무엇을 설치해야 하는지 알려 주고 멈춥니다. 설치한 뒤 다시 실행하십시오.
   - 필요한 패키지를 이 폴더 안(`.venv`)에 설치합니다. 몇 분 걸립니다.
   - NVIDIA 그래픽 카드가 있으면 그래픽 카드용 추가 패키지(약 1GB)를 설치할지 묻습니다. 권장은 "예"입니다.
   - 비서의 이름, 비서가 나를 부를 호칭, 대기 중인 통화를 깨우는 말(호출어)을 묻습니다. 대괄호 안에 고른 언어의 기본값(한국어: 이름 "비서", 호칭 "대표님" / English: "Assistant", "boss", 호출어는 입력한 이름)이 보이고, Enter만 누르면 그 값을 씁니다. 예를 들어 이름을 "자비스", 호칭을 "사장님"으로 정하면 폰 화면 제목과 홈 화면 앱 이름은 "자비스"가 되고, 통화는 "네, 사장님. 말씀하십시오."로 시작합니다. 언어와 이 세 질문은 처음 설치할 때 한 번만 나오고, 나중에 바꾸려면 폰 통화 화면의 '설정'(5장 7번)이나 settings.json(6장)을 씁니다.
   - 통화 스킬(/call)을 설치할지 묻습니다. "예"라고 답하십시오. 같은 이름의 스킬이 이미 있으면 따로 묻고, 기존 폴더는 지우지 않고 이름을 바꿔 옆에 둡니다.
   - 폰 통화용 중계 서버를 Windows 로그인 때 자동으로 켤지 묻습니다. 폰 통화를 쓸 거면 "예", PC에서만 쓸 거면 "아니오".
4. 끝나면 열려 있는 Claude Code(VS Code 포함)를 모두 껐다가 다시 켭니다. 새로 등록한 음성 통화 서버는 다시 켠 뒤부터 보입니다.

설치는 여러 번 실행해도 됩니다. 이미 있는 설정·기록·등록은 묻지 않고 바꾸지 않습니다.

## 3-1. 업데이트

이 도구는 스스로 새 판을 확인하지 않습니다. 내가 업데이트 명령을 실행할 때만 GitHub에 최신 판을 묻습니다(무엇이 오가는지는 `SECURITY.md`).

준비: 설치 폴더의 `update_source.json` 에 새 판을 받을 GitHub 저장소가 `"repo": "소유자/저장소이름"` 으로 적혀 있어야 합니다. 받은 패키지에 이미 적혀 있으면 그대로 두십시오. `"OWNER/NAME"` 그대로면 업데이트 명령은 "받을 곳이 정해져 있지 않다"고만 하고 아무것도 하지 않습니다. 지금 버전은 `VERSION` 파일에 있습니다.

순서
1. Claude Code(VS Code 포함), 통화 창, 중계 서버를 모두 끕니다. 하나라도 켜져 있으면 업데이트 명령이 시작하지 않고 무엇이 켜져 있는지 알려 줍니다(자동 시작으로 켜진 중계 서버는 작업 관리자 > 세부 정보에서 pythonw.exe 를 끝내거나 PC를 다시 시작한 직후에 실행).
2. 설치 폴더의 `update.cmd` 를 더블클릭합니다. (PowerShell: `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`. macOS·Linux: `sh update.sh` - 준비만 되어 있고 실행해 본 적 없음.)
3. 지금 버전, 최신 버전, 배포한 사람이 쓴 릴리스 안내가 나옵니다. 읽어 보고 업데이트하려면 `y` 를 누릅니다. 이미 최신이면 그렇다고 하고 끝납니다.
4. 업데이트 명령이 릴리스의 압축 파일과 `SHA256SUMS` 파일을 내려받아 압축 파일이 바뀌거나 깨지지 않았는지 SHA-256으로 확인합니다. 값이 다르거나 둘 중 하나가 없으면 아무것도 바꾸지 않고 멈춥니다.
5. 바꿀 파일의 지금 판을 먼저 `data\backup\<이전 버전>\` 에 복사해 둔 뒤, 패키지 파일(app, skills, installer, tests, 설치·제거·업데이트 스크립트, requirements, 예시 파일, 안내서, VERSION)만 새 것으로 바꿉니다. `settings.json`, `bridge_projects.json`, `update_source.json`, `data` 폴더는 건드리지 않습니다.
6. 설치 프로그램을 다시 실행할지 묻습니다. 새 판에서 필요한 패키지가 바뀌었을 수 있으니 "예"를 권합니다(설정과 기록은 그대로 둡니다).
7. Claude Code를 다시 켭니다. 폰 통화를 쓰면 중계 서버도 다시 켜고 폰에서 페이지를 새로 고칩니다.

어느 단계에서든 실패하면 설치는 업데이트 전 그대로이고, 무엇이 실패했는지 화면에 나옵니다. 업데이트한 뒤 되돌리고 싶으면 `data\backup\<이전 버전>\` 안의 파일을 설치 폴더에 같은 자리로 복사합니다.

직접 받는 방법(업데이트 명령을 쓸 수 없을 때): 새 판의 압축 파일과 `SHA256SUMS` 를 받아 PowerShell에서 `Get-FileHash <압축 파일> -Algorithm SHA256` 으로 나온 값이 `SHA256SUMS` 의 값과 같은지 확인합니다. Claude Code와 통화 창, 중계 서버를 끄고, 같은 폴더에 덮어쓴 뒤 `install.cmd` 를 다시 실행합니다. 내 설정(`settings.json`, `bridge_projects.json`)과 통화 기록(`data` 폴더)은 배포 파일에 들어 있지 않으므로 덮어써지지 않습니다. 폰 화면도 내 PC의 파일에서 나오므로, 새 판을 덮어쓴 뒤 폰에서 페이지를 새로 고치면 바뀝니다.

## 4. 첫 통화

1. Claude Code에서 일할 프로젝트 폴더를 열고, 대화창에 `/call` 을 입력합니다.
2. 화면 구석에 통화 창이 뜨고, "네, 대표님. 말씀하십시오."라는 목소리가 나옵니다(설치 때 정한 호칭으로 부릅니다. 바꾸는 법은 6장).
3. 말을 하고 1초쯤 쉬면 알아듣고 답합니다. 첫 통화에서는 음성 인식 모델을 내려받느라(그래픽 카드용 약 1.6GB, CPU용 약 0.5GB) 첫 답이 늦습니다. 한 번 받으면 다시 받지 않습니다.
4. 일을 시켜 봅니다. 예: "이 폴더에 어떤 파일이 있는지 알려 줘." 보조 에이전트가 "확인하겠습니다. 잠시만 기다려 주십시오."라고 한 뒤 원래 대화가 일을 하고, 결과를 음성으로 알려 줍니다. 말로 전하기 어려운 표나 경로는 Claude Code 화면에 적습니다.
5. 끝낼 때는 "통화 종료"라고 말합니다. "끊어", "그만하자"도 됩니다.

알아 둘 것:
- Windows가 마이크를 막아 두었으면 아무 말도 들리지 않습니다. 설정 > 개인 정보 및 보안 > 마이크 에서 "마이크 액세스"와 "데스크톱 앱이 마이크에 액세스하도록 허용"을 켜십시오.
- 한동안 말이 없으면 통화가 대기로 바뀝니다("대기하겠습니다. 부르실 때는 비서라고 하십시오."). 마이크는 열려 있고, 호출어(기본은 비서 이름)를 부르면 다시 이어집니다. 부르지 않은 채 오래(약 45분) 지나면 통화가 저절로 끝납니다.
- 삭제, 발송, 결제처럼 되돌리기 어려운 일은 음성 인식이 잘못 알아들었을 수 있으므로 한 번 더 확인을 묻도록 되어 있습니다.
- 통화는 한 번에 한 창에서만 됩니다(마이크와 스피커가 하나라서). 다른 프로젝트로 옮기려면 지금 통화를 끝내고 그 프로젝트의 창에서 `/call` 을 입력합니다.
- 통화 기록은 이 폴더의 `data\calls\<프로젝트>\<날짜_시각>\transcript.md` 에 남습니다.

## 5. 폰 통화 설정 (선택)

밖에서 폰으로 PC에 전화를 걸어 일을 시키는 기능입니다. PC는 켜져 있고 Windows에 로그인한 상태여야 합니다.

1. Tailscale 준비
   - https://tailscale.com 에서 가입합니다.
   - PC에 Windows용 Tailscale을 설치하고 로그인합니다.
   - 폰에 Tailscale 앱(플레이 스토어 또는 앱 스토어)을 설치하고 같은 계정으로 로그인합니다. 앱에서 연결을 켜 둡니다.
   - Tailscale 관리 화면(https://login.tailscale.com/admin/dns)에서 MagicDNS와 HTTPS Certificates가 켜져 있는지 확인합니다. 꺼져 있으면 켭니다. (아래 명령을 처음 실행할 때 켜라는 안내가 나오기도 합니다.)
2. 중계 서버 켜기
   - 설치 때 자동 시작에 "예"라고 했다면 이미 켜져 있습니다(다음 로그인부터는 저절로 켜짐).
   - 아니라면 PowerShell에서 직접 켭니다(설치 폴더가 `C:\voice-call` 일 때):
     `& "C:\voice-call\.venv\Scripts\pythonw.exe" "C:\voice-call\app\phone_bridge.py"`
     창은 뜨지 않고 뒤에서 돕니다. 자동 시작을 나중에 원하면 `install.cmd` 를 다시 실행하면 됩니다.
3. 폰에서 PC로 들어오는 통로 열기 (한 번만): PC의 PowerShell에서
   `tailscale serve --bg --https=8443 http://127.0.0.1:3791`
   이 명령이 내 주소를 출력합니다. 모양은 `https://<PC 이름>.<내 tailnet 이름>.ts.net:8443/` 입니다. 나중에 주소를 다시 보려면 `tailscale serve status` 를 실행하거나, Tailscale 관리 화면의 Machines 목록에서 PC 이름과 tailnet 이름(DNS 화면)을 확인합니다. 이 주소는 내 Tailscale 계정에 로그인한 기기에서만 열립니다.
4. 폰 화면에 나올 프로젝트 목록 정하기: 설치 폴더의 `bridge_projects.json` 을 메모장으로 엽니다.
   - `projects` 에 프로젝트마다 `name`(화면에 보일 이름)과 `path`(그 프로젝트 폴더의 전체 경로)를 적습니다. 경로의 역슬래시는 두 번 씁니다. 예: `"path": "C:\\Users\\hong\\Documents\\my-project"`
   - 예시로 들어 있는 두 줄은 지우거나 고칩니다. 없는 폴더는 통화가 시작되지 않습니다.
   - `models` 는 폰에서 고를 수 있는 "일을 맡을 모델"입니다. 내 요금제에서 쓸 수 없는 모델은 지우십시오(모르면 Sonnet만 남겨도 됩니다).
   - 저장한 뒤 폰에서 페이지를 새로 고치면 반영됩니다.
5. 폰에서 열기
   - 폰의 크롬(아이폰은 사파리)에서 3번의 주소를 엽니다.
   - 처음 통화 시작을 누르면 마이크 권한을 묻습니다. "허용"을 누릅니다.
   - 홈 화면에 추가해 두면 앱처럼 씁니다. 안드로이드 크롬: 오른쪽 위 점 세 개 > "홈 화면에 추가"(크롬 버전에 따라 "설치 및 바로가기 만들기" > "설치"). 아이폰 사파리: 공유 버튼 > "홈 화면에 추가". 앱 이름과 화면 제목은 설정한 비서 이름으로 나옵니다(이름을 나중에 바꿨다면 홈 화면 아이콘을 지우고 다시 추가해야 앱 이름이 바뀝니다).
6. 통화
   - 프로젝트와 모델을 고르고 "통화 시작"을 누릅니다. 몇 초 안에 인사말이 나오고, 그때부터 말하면 됩니다.
   - 통화 중에는 화면 아래에 양쪽이 한 말과, PC가 하고 있는 일이 한 줄씩 나옵니다.
   - 안드로이드 폰에서는 목소리가 미디어 소리로 나오므로 소리 크기는 폰의 미디어 음량을 따릅니다.
   - 끝낼 때는 "끊기"를 누르거나 "통화 종료"라고 말합니다.
   - 위쪽 "통화 기록" 버튼으로 지난 통화를 볼 수 있습니다(기록은 PC에만 저장되고 폰에는 남지 않습니다).
7. 폰에서 설정 바꾸기
   - 위쪽 톱니바퀴 "설정"(English 화면에서는 "Settings") 버튼을 누르면 설정 화면이 열립니다. 바꿀 수 있는 것은 세 가지뿐입니다: 언어(한국어 / English), 비서 이름, 나를 부르는 호칭. 이름과 호칭은 1~20자입니다.
   - "저장"을 누르면 PC의 settings.json에 저장되고, 화면이 새 언어와 이름으로 다시 열립니다. 목소리, 음성 인식, 말하는 문구도 다음 통화부터 새 언어를 따릅니다. 호출어가 이전 이름과 같았다면 호출어도 새 이름으로 바뀝니다.
   - 통화 중에는 저장되지 않습니다("먼저 통화를 끊어 주십시오"가 뜸). 끊은 뒤 다시 저장하십시오.
   - 목소리 키(API 키)나 그 밖의 설정은 폰에서 넣거나 바꿀 수 없습니다. 키는 PC의 settings.json에만 넣습니다(6-1장).

폰 통화가 PC에서 하는 일: 통화를 시작하면 PC에서 그 프로젝트 폴더로 Claude Code 대화가 하나 새로 열려(화면 없이 뒤에서) 일을 합니다. 승인 창을 누를 사람이 없으므로 권한 모드는 `auto`(Claude Code가 스스로 판단해 진행하는 모드)로 돕니다. 막힌 일은 하지 않고 기록에 남깁니다. 통화가 끝나고 약 1분 뒤 이 대화는 저절로 닫히고, 내용은 그 프로젝트의 대화 목록에 남습니다.

주의: 이 주소는 내 Tailscale 네트워크(tailnet)에 들어온 사람이면 누구나 열 수 있고, 열면 내 PC의 Claude Code에 일을 시킬 수 있습니다. tailnet을 다른 사람과 같이 쓰고 있다면 `settings.json` 의 `phone_allowed_logins` 에 내 Tailscale 로그인 이메일만 적어 두십시오. 주소를 다른 사람에게 알려 주지 마십시오.

폰 통화를 그만 쓰려면: `tailscale serve --https=8443 off`

## 6. 설정 바꾸기 (settings.json)

설치 폴더의 `settings.json` 을 메모장으로 열어 고치고 저장합니다(인코딩은 UTF-8). 대부분은 다음 말부터 바로 반영됩니다. 형식이 틀리면 전체가 무시되고 기본값으로 돌아가니, 따옴표와 쉼표를 지우지 않도록 조심하십시오. 원래 값은 `settings.example.json` 에 있습니다.

언어
- `language` — `"ko"`(한국어, 기본) 또는 `"en"`(English). 이 값 하나로 다음이 함께 바뀝니다: 비어 있는 이름·호칭의 기본값, 비서가 말하는 문구, 음성 인식 언어, 기본 목소리(한국어 `ko-KR-InJoonNeural` / 영어 `en-US-GuyNeural`, 둘 다 남성), 폰 통화 화면과 PC 통화 창의 글, 통화 에이전트가 기본으로 쓰는 말. 내가 통화 중에 다른 언어로 말하면 비서는 내가 마지막에 쓴 언어로 답합니다. 폰 통화 화면의 '설정'에서도 바꿀 수 있습니다.
- `stt_language` — 보통은 비워 둡니다(= `language`). 한 통화에서 한국어와 영어를 자주 섞어 말한다면 `"auto"`(문장마다 언어를 알아냄)로 바꿔 보십시오. 짧은 문장에서는 언어를 잘못 고를 수 있습니다.

이름과 말투 (설치 때 정한 값이 들어 있습니다)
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
- `end_marker` — 통화를 끝내는 말에 들어 있어야 하는 글자(비우면 한국어 "통화를 종료" / 영어 "Ending the call"). 이 글자가 든 종료 문구가 나와야 마이크가 다른 창에 풀립니다. "통화를 종료"와 "Ending the call"은 언어와 관계없이 항상 통하고, 자동으로 만든 종료 문구에는 항상 들어가므로 보통은 바꾸지 마십시오. `closing_phrase` 를 직접 쓸 때도 둘 중 하나를 넣는 것이 안전합니다(넣지 않아도 그 문구와 똑같이 말하면 통화는 끝납니다).

목소리 (자세한 방법은 6-1장)
- `tts` — 목소리를 만드는 서비스. `"edge"`(기본, 무료 Microsoft 온라인 음성), `"typecast"`, `"openai_compatible"`, `"elevenlabs"`, `"custom_http"` 중 하나. `edge` 말고는 내 키가 필요합니다(6-1장).
- 문장마다 그 문장의 언어(한글이 많으면 한국어, 아니면 영어)에 맞는 목소리로 말합니다.
- `edge_voice_korean`, `edge_voice_english` — 무료 음성의 목소리. 비우면 `ko-KR-InJoonNeural`(남성) / `en-US-GuyNeural`(남성). 다른 예: 한국어 `ko-KR-SunHiNeural`(여성), `ko-KR-HyunsuMultilingualNeural`. 영어 목소리 목록은 `& "<설치 폴더>\.venv\Scripts\edge-tts.exe" --list-voices` 로 볼 수 있습니다(인터넷 필요). 두 기본 목소리는 2026년 12월 1일에 실제 목록에 있는 것을 확인했습니다. 나중에 목소리가 나오지 않으면 목록에 있는 다른 이름으로 바꾸십시오.
- `edge_rate` — 무료 음성의 빠르기. 예: `"+0%"`, `"+15%"`.
- 내 컴퓨터에서 도는 목소리(선택, 권하지 않음): 인터넷 음성 대신 PC에서 직접 목소리를 만드는 공개 모델 Qwen3-TTS를 붙일 수도 있습니다. 다만 RTX 3060 노트북 그래픽 카드에서 재 보니 3초짜리 문장을 만드는 데 약 9초가 걸려(실제 말 길이보다 약 3배 느림) 통화에는 답답했습니다. 훨씬 빠른 그래픽 카드가 있을 때만 시도할 만하고, 이 배포판에는 그 코드가 들어 있지 않습니다.

음성 인식
- `stt_device` — `"auto"`(그래픽 카드가 되면 그래픽 카드, 아니면 CPU), `"cuda"`(그래픽 카드), `"cpu"`.
- `stt_model_gpu`, `stt_model_cpu` — 인식 모델 크기. 기본은 그래픽 카드 `large-v3-turbo`, CPU `small`. CPU가 느리면 `base`, 정확도가 아쉬우면 `medium`.
- `stt_extra_words` — 자주 쓰는 고유명사(프로젝트 이름, 사람 이름)를 적어 두면 더 정확히 받아 적습니다. 예: `["홍길동", "알파 프로젝트"]`
- `silence_ms` — 말을 멈춘 뒤 이만큼(밀리초) 조용하면 한 문장이 끝난 것으로 봅니다. 말을 하다 끊기면 늘리고(예: 1500), 답이 늦게 시작되면 줄입니다.
- `listen_timeout_s`, `standby_minutes`, `standby_minutes_phone` — 대기로 넘어가기까지의 시간(초), 대기 시간(분).
- `vad_aggressiveness` — 0~3. 주변 소음을 말로 잘못 알아들으면 올립니다.

장치
- `input_device`, `output_device` — `null` 이면 Windows 기본 마이크·스피커. 다른 장치를 쓰려면 번호를 넣습니다. 번호 목록은 PowerShell에서 `& "<설치 폴더>\.venv\Scripts\python.exe" -m sounddevice` 로 봅니다.
- `speaker_watch`, `fallback_speaker` — PC 통화 중 블루투스 스피커가 끊기면 알려 주고 노트북 내장 스피커(이름에 `fallback_speaker` 글자가 든 장치, 기본 "Realtek")로 말합니다. 필요 없으면 `speaker_watch` 를 `false` 로.
- `wake_lead_ms` — 블루투스 스피커가 첫 음절을 삼키면 늘립니다(예: 1500).

폰 통화
- `bridge_port` — 중계 서버 포트(기본 3791). 다른 프로그램이 이 번호를 쓰고 있을 때만 바꾸고, 바꾼 뒤에는 중계 서버를 다시 켜고 `tailscale serve` 명령의 번호도 맞춥니다.
- `phone_permission_mode` — 폰 통화 때 여는 Claude Code 대화의 권한 모드. 기본 `"auto"`. 내 계정에서 auto를 쓸 수 없어 통화가 시작되지 않으면 `"acceptEdits"`(파일 수정만 자동 승인, 명령 실행은 막힘)로 바꿉니다.
- `phone_allowed_logins` — 폰 통화 화면을 열 수 있는 Tailscale 로그인 이메일 목록. 비워 두면 내 tailnet의 누구나.
- `phone_extra_hosts` — 보통은 비워 둡니다(`*.ts.net` 주소와 PC 자신은 항상 허용).
- `claude_path` — Claude Code를 자동으로 못 찾을 때 `claude.exe` 의 전체 경로.

## 6-1. 내 목소리로 바꾸기 (API 키)

기본 목소리는 무료 Microsoft 온라인 음성입니다. 본인이 가입한 음성 서비스의 키(API 키)를 settings.json에 넣으면 그 목소리로 바꿀 수 있습니다. 어느 서비스든 순서는 같습니다.

1. `"tts"` 에 쓸 서비스 이름을 넣습니다(아래 표).
2. 키를 넣습니다: `<서비스>_api_key` 칸에 키를 직접 쓰거나, 그 칸은 비워 두고 키를 담은 환경 변수의 이름을 `<서비스>_api_key_env` 에 씁니다. Windows의 환경 변수는 시작 메뉴 "시스템 환경 변수 편집" > 환경 변수 > 사용자 변수 > 새로 만들기에서 만들고, 만든 뒤 Claude Code와 중계 서버를 다시 켭니다.
3. 목소리를 고릅니다: 한국어 문장용(`..._korean`)과 영어 문장용(`..._english`)을 따로 넣을 수 있습니다. 비서는 문장마다 그 문장의 언어에 맞는 목소리로 말합니다.
4. 저장하고 `/call` 로 첫 인사말을 들어 봅니다. 폰 통화의 첫 인사말 녹음은 목소리가 바뀌면 저절로 새로 만들어집니다. 그대로 Microsoft 목소리가 나오면 `data\voice-call.log` 에서 "voice ... failed" 또는 "not used" 줄을 찾아 봅니다(키·목소리 ID가 틀렸거나, 사용 한도를 넘었거나, 칸이 비어 있는 경우). 이 줄에는 키가 적히지 않습니다.

빠진 칸이 있거나, 요청이 실패하거나, `tts_timeout_s`(기본 20초) 안에 답이 없는 문장은 그 언어의 무료 Microsoft 목소리가 대신 말합니다. 그래서 통화가 끊기지는 않습니다.

| `tts` 값 | 서비스 | 꼭 넣을 것 | 있으면 쓰는 것 |
|---|---|---|---|
| `edge` (기본) | 무료 Microsoft 온라인 음성 | 없음 | `edge_voice_korean`, `edge_voice_english`, `edge_rate` |
| `typecast` | Typecast | 키(`typecast_api_key` 또는 `typecast_api_key_env`, 기본 환경 변수 이름 `TYPECAST_API_KEY`), `typecast_voice_id_korean` 또는 `typecast_voice_id_english` | `typecast_model`, `typecast_tempo`, `typecast_pitch`, `typecast_emotion` |
| `openai_compatible` | OpenAI의 음성 API, 그리고 같은 모양을 흉내 낸 여러 서버(내 PC에서 도는 음성 서버 포함) | `openai_base_url`(기본 `https://api.openai.com/v1`), `openai_model`(기본 `tts-1`), `openai_voice_korean` / `openai_voice_english`(기본 `onyx`) | 키(`openai_api_key` 또는 `openai_api_key_env`; 키가 필요 없는 내 PC 서버면 비워 둠), `openai_format`(기본 `mp3`) |
| `elevenlabs` | ElevenLabs | 키(`elevenlabs_api_key` 또는 `elevenlabs_api_key_env`, 기본 `ELEVENLABS_API_KEY`), `elevenlabs_voice_id_korean` 또는 `elevenlabs_voice_id_english` | `elevenlabs_model`(기본 `eleven_multilingual_v2`) |
| `custom_http` | 그 밖의 어떤 HTTP 음성 서비스든 | `custom_url` | `custom_method`, `custom_headers`, `custom_body`, `custom_audio_json_path`, `custom_voice_korean` / `custom_voice_english`, 키(`custom_api_key` 또는 `custom_api_key_env`) |

주소 규칙: 모든 서비스 주소는 `https://` 로 시작해야 합니다. 예외는 내 PC 자신(`http://127.0.0.1`, `http://localhost`)에서 도는 음성 서버뿐입니다. `openai_api_key_env` 는 일부러 비워 두었습니다. 내 PC의 음성 서버를 쓰다가 OpenAI 키가 그 서버로 잘못 가는 일을 막기 위해서입니다.

Typecast 예: Typecast(https://typecast.ai)에 가입해 계정 화면에서 API 키를 발급받고, API 안내에서 쓰고 싶은 목소리의 ID(`tc_` 로 시작)를 찾습니다. API 사용이 요금제에 들어 있는지, 얼마인지는 Typecast 안내를 직접 확인하십시오(이 안내서는 요금을 다루지 않습니다). 그다음 `"tts": "typecast"`, `"typecast_api_key": "발급받은 키"`, `"typecast_voice_id_korean": "tc_..."` 세 가지를 채웁니다. 영어 문장도 Typecast로 하려면 `typecast_voice_id_english` 도 채웁니다.

`custom_http` 예: 어떤 서비스가 `https://tts.example.com/v1/speak` 로 다음과 같은 JSON을 받아

```
{"input": "<말할 문장>", "lang": "ko", "speaker": "<목소리 이름>"}
```

`{"result": {"audio": "<base64로 된 mp3>"}}` 를 돌려주고, 키는 `Authorization: Bearer <키>` 머리글로 받는다고 합시다. settings.json에는 이렇게 씁니다.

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

- `{text}`(말할 문장), `{language}`(`ko` 또는 `en`), `{voice}`(그 언어의 목소리)는 `custom_body` 안의 글자에 채워지고, 문장 속 따옴표나 줄바꿈은 JSON 규칙대로 안전하게 바뀝니다. 같은 이름을 `custom_url` 에 쓰면 주소에 맞게 바뀌어 들어갑니다.
- `{key}` 는 `custom_headers` 와 `custom_url` 에만 채워집니다.
- 서비스가 소리 파일(mp3, wav 등)을 그대로 돌려주면 `custom_audio_json_path` 를 비워 둡니다. JSON 안에 base64로 넣어 주면 그 위치를 점으로 이어 씁니다(`result.audio`, 목록이면 `items.0.audio`).
- 프로그램을 실행하거나 계산식을 돌리는 기능은 없습니다. 위 칸들을 글자 그대로 채워 보내기만 합니다.

키의 안전: 키는 내 PC의 settings.json(또는 환경 변수)에만 있고, 그 서비스에 목소리를 요청할 때 말고는 어디로도 보내지 않으며, 기록에 남기지 않습니다(오류 문구에서도 지웁니다). 폰 통화 화면의 설정에서는 키를 넣을 수도, 볼 수도 없습니다. 키를 넣은 settings.json을 다른 사람에게 보내지 마십시오.

정직하게 밝혀 둘 것: 만든 사람이 실제로 소리를 내 본 것은 `edge`(무료 Microsoft 음성)와 `typecast` 둘뿐입니다(이 배포판을 일반화하기 전의 원래 도구에서). `openai_compatible`, `elevenlabs`, `custom_http` 는 각 서비스의 공개된 요청 모양대로 만들고, 이 PC 안에 띄운 가짜 서버로 요청 모양·실패 시 Microsoft 목소리로 넘어가는 동작·키가 기록에 남지 않는지만 시험했습니다. 실제 서비스에 키를 넣고 들어 본 적은 없습니다.

다른 음성 서비스를 코드로 붙이려면: 서비스별 요청은 `app\voices.py` 한 파일에 있고, 문장 하나를 소리로 바꾸는 입구는 `app\engine.py` 의 `_synth` 함수 한 곳입니다.

## 7. 무엇이 PC 밖으로 나가는가

- 내가 한 말(소리): 나가지 않습니다. 음성 인식은 PC 안에서 합니다. 인식 모델만 첫 통화 때 인터넷(Hugging Face)에서 한 번 내려받습니다.
- 비서가 할 말(글자): 목소리로 바꾸기 위해 Microsoft 온라인 음성 서비스로 보내집니다(6-1장처럼 다른 서비스의 키를 넣었다면 그 서비스로). 그래서 비서는 비밀번호, 키, 주민등록번호, 계좌번호를 소리 내어 말하지 않도록 되어 있습니다.
- 대화 내용: 평소 Claude Code를 쓸 때와 같이 Anthropic으로 갑니다. 이 도구가 따로 보내는 곳은 없습니다.
- 폰 통화: 폰과 PC 사이의 소리와 글자는 Tailscale의 암호화된 사설망으로 오갑니다. 통화 기록은 PC의 `data\calls` 에만 저장됩니다. 폰의 설정 화면이 PC에 보내는 것은 언어, 비서 이름, 호칭 세 가지뿐입니다.
- 마이크: 통화 중과 대기 중에만 열립니다. 대기 중에 들린 말은 PC 안에서 글자로 바꿔 호출어가 있는지만 보고 버립니다.
- 설치할 때: 설치 프로그램이 파이썬 패키지 저장소(PyPI)에서 필요한 패키지를 받습니다. 업데이트 명령을 내가 실행할 때: GitHub에 최신 판을 묻고 받습니다. 그 밖에 이 도구가 스스로 연락하는 곳은 없습니다(사용 통계·오류 보고 없음). 전체 목록과 확인 방법은 `SECURITY.md`.

## 8. 알려진 한계

- 만든 사람이 써 본 것은 Windows뿐입니다. macOS와 Linux용 설치는 준비만 되어 있고 실행해 본 적이 없습니다(11장).
- 비서가 말하는 동안에는 마이크가 닫혀 있어 중간에 끼어들 수 없습니다.
- 통화는 한 번에 한 창에서만 됩니다.
- 무료 음성은 Microsoft Edge의 "소리 내어 읽기"가 쓰는 온라인 서비스를 이용하는 공개 라이브러리(edge-tts)를 거칩니다. 공식 서비스가 아니어서 예고 없이 바뀌거나 막힐 수 있습니다. 그때는 목소리가 나오지 않고, 통화 창과 Claude Code 화면에 "음성 출력 실패"가 뜹니다.
- 음성 인식은 틀릴 수 있습니다. 특히 고유명사(6장 `stt_extra_words` 참고).
- 통화도 구독 사용량을 씁니다. 응대는 가벼운 모델이 맡지만 일은 원래 대화의 모델이 합니다.
- 폰 통화: 폰 화면을 켜 두고 통화 페이지를 앞에 띄워 두어야 합니다(다른 앱으로 넘어가면 마이크가 멈출 수 있음). PC는 켜져 있고 로그인한 상태여야 하며 중계 서버가 돌고 있어야 합니다. 폰 통화 중에는 승인 창을 누를 수 없어 막히는 일이 있고, 통화를 다른 프로젝트로 넘기는 기능은 없습니다(끊고 다시 걸기).
- 원래 만든 PC 한 대에서만 써 본 도구를 일반화한 것입니다. 설치 프로그램은 만든 사람의 PC에서 따로 떼어 놓은 폴더로 한 번 끝까지 돌려 보았고(패키지 설치, 설정 파일, Claude Code 등록, 스킬 복사, 무료 음성으로 한 문장 만들기까지 됨), 그렇게 설치한 사본으로 실제 통화를 하거나 다른 PC에 설치해 본 적은 없습니다. 그래픽 카드용 추가 패키지 설치와 폰 통화도 이 배포판으로는 시험하지 못했습니다(CHECKLIST.md 참고).

## 9. 제거

1. 열려 있는 Claude Code(VS Code 포함)와 통화 창을 모두 닫습니다.
2. 설치 폴더의 `uninstall.cmd` 를 더블클릭합니다. 항목마다 지울지 묻습니다: 중계 서버 끄기, Claude Code 등록 지우기, 통화 스킬 지우기(이 설치가 넣은 것일 때만), 자동 시작 바로가기, `.venv`, 내려받은 음성 인식 모델, 통화 기록(`data`), 설정 파일.
3. 폰 통화를 썼다면 PowerShell에서 `tailscale serve --https=8443 off`.
4. 마지막으로 설치 폴더를 지웁니다.

## 10. 문제 해결

1. `/call` 을 입력했는데 "음성 통화 서버가 연결되지 않았다"고 하거나 아무 일도 없다
   - Claude Code를 완전히 껐다가 다시 켰는지 확인합니다.
   - PowerShell에서 `claude mcp list` 를 실행해 `voice-call` 이 연결됨으로 나오는지 봅니다. 없으면 `install.cmd` 를 다시 실행합니다.
   - `/call` 자체가 없다고 나오면 설치 때 통화 스킬을 설치하지 않은 것입니다. `install.cmd` 를 다시 실행해 "예"라고 답합니다.
2. 말을 해도 알아듣지 못한다
   - Windows 마이크 권한(4장)을 확인합니다.
   - Windows 소리 설정에서 기본 마이크가 쓰려는 장치인지 확인합니다. 아니면 `input_device` 를 지정합니다.
   - 통화를 끝낸 뒤 Claude Code 대화창에 "voice_status 도구로 통화 장치 상태를 확인해 줘"라고 입력하면 어떤 마이크·스피커·인식 모델·목소리를 쓰는지 알려 줍니다.
   - 기록: `data\voice-call.log`
3. 목소리가 안 들리거나 첫 음절이 잘린다
   - Windows 기본 스피커를 확인합니다. 블루투스 스피커면 `wake_lead_ms` 를 늘립니다.
   - 인터넷이 끊겼거나 무료 음성 서비스가 막히면 "음성 출력 실패"가 뜹니다(8장).
4. 알아듣기까지 너무 오래 걸린다
   - 그래픽 카드 메모리가 부족할 수 있습니다. 중계 서버가 켜져 있으면 모든 Claude Code 창이 인식 모델 하나를 같이 쓰고, 꺼져 있으면 통화하는 창마다 따로 올립니다. 중계 서버를 켜 두거나, 오래 열어 둔 Claude Code 창을 닫았다가 다시 엽니다.
   - 그래픽 카드가 작으면(4GB 이하) `stt_model_gpu` 를 `"small"` 이나 `"medium"` 으로 바꿉니다. 그래픽 카드가 아예 안 되면 `stt_device` 를 `"cpu"` 로.
   - 그래픽 카드용 패키지를 설치하지 않았으면 CPU로 돕니다. `data\voice-call.log` 에 "on CPU" 가 보이면 그 경우입니다.
5. "[통화 불가: 다른 창에서 통화가 진행 중입니다]"
   - 다른 Claude Code 창에서 통화가 돌고 있습니다. 그 창에서 "통화 종료"라고 말해 끝냅니다. 그 창을 그냥 닫았다면 몇 분 안에 저절로 풀립니다.
6. 폰 화면에 "끊김 · 다시 연결 중"이 계속 나오거나 주소가 열리지 않는다
   - PC가 켜져 있고 로그인돼 있는지, 중계 서버가 도는지 확인합니다(작업 관리자 > 세부 정보에 pythonw.exe). 안 돌면 5장 2번처럼 켭니다.
   - PC와 폰의 Tailscale이 둘 다 켜져 있고 같은 계정인지 확인합니다.
   - PC에서 `tailscale serve status` 로 통로가 열려 있는지 확인합니다. 없으면 5장 3번 명령을 다시 실행합니다.
   - 화면에 "forbidden" 이 나오면 `phone_allowed_logins` 에 내 로그인 이메일이 맞게 적혔는지 봅니다.
   - 중계 서버 기록: `data\voice-call-bridge.log`. 포트 충돌 오류가 보이면 `bridge_port` 를 바꿉니다(6장).
7. 폰 통화를 시작하자 "API 키가 잡혀 세션을 멈췄습니다"
   - 이 도구는 구독 로그인으로만 돌게 되어 있어, Claude Code가 API 키로 돌려고 하면 일을 시작하기 전에 멈춥니다. `ANTHROPIC_API_KEY` 환경 변수는 도구가 알아서 빼지만, Claude Code 설정 파일이나 로그인 정보에 API 키가 들어 있으면 멈춥니다.
   - Claude Code를 실행해 `/status` 로 로그인 방식을 확인하고, 구독 계정이 아니면 `/login` 으로 구독 계정에 다시 로그인합니다.
8. 폰에 "Claude Code 세션이 시작되지 못했습니다" 또는 "프로젝트 폴더 또는 모델을 찾지 못했습니다"
   - `bridge_projects.json` 의 경로가 실제 폴더인지, 역슬래시를 두 번 썼는지 확인합니다.
   - 고른 모델을 내 요금제에서 쓸 수 없을 수 있습니다. Sonnet으로 다시 걸어 봅니다.
   - Claude Code가 로그인돼 있는지 확인합니다(PC에서 `claude` 를 한 번 실행).
   - 권한 모드 문제면 `phone_permission_mode` 를 `"acceptEdits"` 로 바꿉니다.
   - Claude Code를 찾지 못한다고 나오면 `claude_path` 에 `claude.exe` 의 전체 경로를 적습니다.
   - 자세한 원인은 `data\voice-call-bridge.log` 에 있습니다.
9. 폰의 설정 화면에서 "저장"이 안 된다
   - "통화 중에는 바꿀 수 없습니다"가 뜨면 폰이나 PC에서 통화가 돌고 있는 것입니다. 끊은 뒤 다시 저장합니다.
   - "허용되지 않은 접속"이 뜨면 Tailscale 주소(`...ts.net`)가 아닌 다른 주소로 페이지를 열었거나, `phone_allowed_logins` 에 내 로그인이 없는 경우입니다.

## 11. macOS · Linux

Windows가 기본이고, 만든 사람이 실제로 써 본 것도 Windows뿐입니다. macOS와 Linux는 같은 프로그램을 쓸 수 있게 준비만 해 두었고, **어느 것도 그 시스템에서 한 번도 실행해 본 적이 없습니다.** 막히면 아래 세 곳부터 보십시오.

준비해 둔 것
- `install.sh` / `uninstall.sh`: Windows 설치·제거와 같은 일을 하는 셸 스크립트입니다(언어 질문 먼저, Python 3.12 이상 확인, `.venv`, 패키지, 설정 질문, 토큰, Claude Code 등록 또는 등록 명령 출력, 통화 스킬 복사). 폴더에서 `sh install.sh` 로 실행합니다(또는 `chmod +x install.sh uninstall.sh` 를 한 번 한 뒤 `./install.sh`).
- 시스템 패키지는 설치하지 않고 목록만 보여 줍니다. Linux: PortAudio(데비안·우분투 `libportaudio2`, 페도라 `portaudio`), 통화 창용 tkinter(`python3-tk` / `python3-tkinter`). macOS: python.org의 Python이면 따로 필요 없고, Homebrew의 Python이면 `python-tk@3.12`. FFmpeg 라이브러리는 PyAV 설치 파일에 들어 있어 보통 필요 없습니다.
- 폰 통화용 중계 서버를 로그인 때 켜는 설정은 설치하지 않고, 그대로 쓸 수 있는 내용을 화면에 출력합니다: Linux는 systemd 사용자 서비스 파일, macOS는 launchd plist 파일. 저장하고 등록하는 명령도 함께 나옵니다.
- 운영 체제마다 다른 부분은 `app\vc_platform.py` 한 곳에 모았습니다: 소리 재생(Windows는 Windows 기본 재생, 그 밖은 sounddevice), 스피커 끊김 감시(Windows 전용, 다른 시스템에서는 꺼짐), 창 없이 프로그램 띄우기, Claude Code 찾기, 통화 창 글꼴과 제목 표시줄. 통화 창은 `app/show_window.py` 가 띄웁니다.

가장 막히기 쉬운 세 곳
1. macOS 마이크 권한: 처음 통화할 때 Claude Code를 돌리는 앱(터미널 또는 VS Code)이 마이크를 써도 되는지 묻습니다. "허용"을 누릅니다. 이미 거절했다면 시스템 설정 > 개인정보 보호 및 보안 > 마이크에서 그 앱을 켜고, 앱을 다시 켭니다.
2. Linux의 PortAudio/ALSA: `sounddevice` 가 PortAudio 라이브러리를 못 찾거나(위 패키지 설치), 마이크·스피커가 엉뚱한 장치로 잡힐 수 있습니다. `.venv/bin/python -m sounddevice` 로 장치 목록을 보고 settings.json의 `input_device` / `output_device` 에 번호를 넣습니다. PulseAudio·PipeWire를 쓰는 시스템에서는 보통 `pulse` 또는 `default` 장치가 맞습니다.
3. Mac에는 CUDA가 없습니다: 음성 인식은 언제나 프로세서에서 작은 모델(`small`)로 돕니다. 한 문장에 몇 초 걸릴 수 있고, 느리면 `stt_model_cpu` 를 `"base"` 로 바꿉니다. Linux에서 NVIDIA 그래픽 카드를 쓰려면 그래픽 카드용 패키지를 설치한 뒤, pip로 받은 CUDA 라이브러리 폴더(`.venv/lib/python3.12/site-packages/nvidia/*/lib`)를 `LD_LIBRARY_PATH` 에 넣어야 할 수 있습니다.

## 12. 라이선스

이 도구는 Functional Source License 1.1 (MIT Future License, FSL-1.1-MIT)로 제공됩니다. 전문은 `LICENSE.md` 에 있습니다. 쉽게 말하면: 개인이든 회사든 무료로 쓰고, 고치고, 나눠 줄 수 있습니다. 다만 이 도구를 그대로 또는 고쳐서 경쟁 상품이나 유료 서비스로 내놓는 것은 허용되지 않습니다. 각 버전은 공개된 날로부터 2년 뒤 MIT 라이선스로 바뀝니다. 함께 설치되는 다른 프로그램들의 라이선스는 `THIRD_PARTY.md` 에 있습니다.

---

## English quick start

A hands-free voice call with Claude Code on your Windows PC (optional: call the PC from your phone; macOS and Linux
are prepared but untested). Speech
recognition runs on the PC; spoken answers are synthesized by an online voice service (the free Microsoft voice by
default). It runs on your own Claude subscription login, never on API billing.

You need: Windows 10/11 (64-bit), Python 3.12 (python.org, tick "Add python.exe to PATH"), Claude Code signed in
with your own Claude subscription, a microphone and a speaker. An NVIDIA card makes recognition fast but is
optional. For phone calls: a Tailscale account and the Tailscale app on the PC and the phone.

Install
1. Put the folder somewhere permanent, e.g. `C:\voice-call`, and double-click `install.cmd`.
2. The first question is the language: type `2` for English (Enter alone = Korean). It sets the installer text,
   the phone page and PC call window text, the voice (male US English, `en-US-GuyNeural`), speech recognition and
   the spoken phrases. Then: the assistant's name (default "Assistant"), how it addresses you (default "boss") and
   the wake word (default = the name). Enter keeps a default.
3. Answer yes to installing the call skill; answer yes to starting the phone bridge at sign-in if you want phone
   calls. Then close and reopen Claude Code.

First call: open a project folder in Claude Code and type `/call`. Say something and pause for about a second.
Say "end call" or "hang up" to finish. After a long silence the call stands by; say the wake word to resume. Allow
the microphone for desktop apps in Windows Settings > Privacy & security > Microphone if nothing is heard. The
first call downloads the recognition model once (about 1.6 GB with a graphics card, 0.5 GB without).

Phone calls
1. Install Tailscale on the PC and the phone, same account; enable MagicDNS and HTTPS certificates in the Tailscale
   admin console (DNS page).
2. Make sure the bridge runs (Startup shortcut, or `& "C:\voice-call\.venv\Scripts\pythonw.exe"
   "C:\voice-call\app\phone_bridge.py"`).
3. Once, in PowerShell on the PC: `tailscale serve --bg --https=8443 http://127.0.0.1:3791` - it prints your
   address, `https://<PC name>.<tailnet>.ts.net:8443/` (later: `tailscale serve status`).
4. Put your projects in `bridge_projects.json` (`name` and full `path`, backslashes doubled).
5. Open the address on the phone (Chrome / Safari), allow the microphone, add it to the home screen (Android Chrome: menu > "Add to Home screen" or "Install app"). Pick a project
   and a model, tap Start call.
6. Settings (gear button, top right): language (한국어 / English), assistant name and form of address, 1 to 20
   characters each. Saving is refused during a call. Keys and every other setting can only be changed on the PC.
   Anyone in your tailnet can open this page and give your PC's Claude Code work - set `phone_allowed_logins` in
   `settings.json` if you share your tailnet.

Settings: `settings.json` in the install folder (UTF-8; empty values use the language's defaults). Key ones:
`language` ("ko" / "en"), `assistant_name`, `user_title`, `wake_words`, the six phrases (empty = built from the
name and address), `edge_voice_korean` / `edge_voice_english`, `stt_language` ("auto" if you mix languages),
`stt_device`, `silence_ms`, `input_device` / `output_device`, `phone_allowed_logins`, `phone_permission_mode`.

Your own voice (any service with your own API key, section 6-1): set `tts` to `typecast`, `openai_compatible`
(OpenAI's speech API or any server with the same shape, including a local one), `elevenlabs` or `custom_http`
(any other HTTP service, described in settings: url, method, headers with `{key}`, a JSON body template with
`{text}` `{language}` `{voice}`, optional JSON path of a base64 audio field). Put the key in `<service>_api_key`
or name an environment variable in `<service>_api_key_env`, and a voice per language (`..._korean`,
`..._english`). URLs must be https (plain http only to 127.0.0.1 / localhost). A sentence whose provider is not set
up for its language, fails or times out (`tts_timeout_s`) is spoken by the free Microsoft voice of that language.
The key stays on your PC, is never logged and is never entered on or shown to the phone. Only `edge` and
`typecast` have ever produced sound for the author; the other three were tested against a local fake server only.

macOS and Linux (section 11): prepared, never run. Use `sh install.sh` / `sh uninstall.sh`. System packages are
listed, not installed (Linux: PortAudio `libportaudio2`, tkinter `python3-tk`). The installer prints a systemd user
unit (Linux) or launchd plist (macOS) for the phone bridge instead of installing it. Likely trouble: the macOS
microphone permission for the terminal or VS Code; PortAudio/ALSA devices on Linux (`.venv/bin/python -m
sounddevice`, then `input_device` / `output_device`); no CUDA on a Mac, so recognition runs on the processor with
the small model.

Uninstall: close Claude Code, double-click `uninstall.cmd` (every step is asked), run
`tailscale serve --https=8443 off` if you used phone calls, delete the folder.

License: Functional Source License 1.1, MIT Future License (FSL-1.1-MIT), see `LICENSE.md` - free to use, modify and
share for any purpose except offering it as a competing product or paid service; each version becomes MIT two years
after its release.

Logs when something fails: `data\voice-call.log` (calls) and `data\voice-call-bridge.log` (phone bridge). The installer
was run once from start to finish in an isolated copy on the author's Windows PC (packages, settings, Claude Code
registration, skill copy, one sentence from the free voice). A real call with that installed copy, the GPU packages,
phone calls with this package and any other PC were not tested (see CHECKLIST.md).

Updates (section 3-1): the tool never checks for updates by itself. `update_source.json` names the GitHub repository
(`"repo": "OWNER/NAME"`; while it is that placeholder, the update command does nothing). Close Claude Code, the call
window and the bridge, then double-click `update.cmd` (macOS / Linux: `sh update.sh`, untested). It shows the
installed and the latest version and the release notes and asks first; then it downloads the release zip and
`SHA256SUMS`, checks the SHA-256, backs up the files it replaces into `data\backup\<old version>\`, replaces only the
package's own files (never `settings.json`, `bridge_projects.json`, `update_source.json` or `data`), and offers to run
the installer again. Any failure leaves the installation as it was. Manual fallback: check a downloaded zip with
`Get-FileHash <zip> -Algorithm SHA256` against `SHA256SUMS`, unpack it over the folder with everything closed, run
`install.cmd` again. What the update check sends to GitHub and what the checksum can and cannot protect against:
`SECURITY.md`.
