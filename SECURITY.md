# 보안과 개인정보 (Security and privacy)

## 한국어

### 이 도구가 연결하는 곳 - 이것이 전부입니다

1. **내 PC의 중계 서버** (`127.0.0.1`, 내 PC 안). 통화 프로그램이 폰 통화와 음성 인식을 위해 씁니다.
2. **내가 고른 음성 서비스.** 기본은 무료 Microsoft 온라인 음성입니다(공개 라이브러리 edge-tts를 거침). settings.json에 다른 서비스의 키를 넣었다면 그 서비스(Typecast, OpenAI 형식 음성 서버, ElevenLabs, 또는 내가 적은 주소)로 갑니다. 보내는 것은 비서가 말할 문장과 그 서비스의 키뿐입니다.
3. **음성 인식 모델 내려받기.** 첫 통화 때 faster-whisper가 Hugging Face에서 모델을 한 번 받습니다. 그 뒤 음성 인식은 내 PC 안에서만 합니다. 내 목소리는 PC 밖으로 나가지 않습니다.
4. **설치할 때만:** 설치 프로그램(install)이 pip로 PyPI(파이썬 패키지 저장소)에서 `requirements.txt` 의 패키지를 받습니다.
5. **업데이트 명령을 내가 실행할 때만:** GitHub(`api.github.com`, `github.com`, GitHub의 다운로드 서버)에 HTTPS로 연결합니다.
   **한 줄 설치(`get.ps1` / `get.sh`)를 내가 실행할 때만:** 같은 GitHub 주소에 HTTPS로 연결해 최신 릴리스(`releases/latest`)를 묻고 그 압축 파일과 `SHA256SUMS`를 받습니다. 토큰은 쓰지 않고 나나 내 PC에 관한 정보는 보내지 않습니다.
6. **폰 통화를 쓸 때:** 폰과 PC는 내 Tailscale 사설망으로 이어집니다(Tailscale은 내가 따로 가입한 별개 제품).

Claude Code는 이 도구와 별개 제품이며 평소처럼 Anthropic과 통신합니다. 이 도구가 Claude Code를 통해 따로 보내는 것은 없습니다.

### 원격 측정(텔레메트리)은 없습니다

사용 기록, 오류 보고, 통계, 설치 알림, 자동 업데이트 확인 - 어느 것도 없습니다. 이 도구는 스스로 어디에도 연락하지 않습니다. 확인하고 싶으면 `tests/check_network.py` 를 실행하십시오. 패키지의 모든 코드 파일에서 네트워크를 쓰는 곳과 주소를 찾아, 위 목록 밖의 것이 하나라도 있으면 실패합니다.

### 배포한 사람의 PC와의 관계

이 패키지에는 배포한 사람의 PC로 연결하는 주소, 키, 계정이 들어 있지 않습니다. 업데이트도 GitHub에 공개된 릴리스를 읽을 뿐, 배포한 사람의 PC와는 통신하지 않습니다. 반대로 배포한 사람도 이 도구를 통해 내 PC에 들어올 방법이 없습니다.

### 업데이트 확인이 GitHub에 보내는 것

평범한 웹 요청 하나입니다: 어느 저장소의 최신 릴리스를 묻는 주소, `voice-call-updater` 라는 일반 프로그램 이름(User-Agent), 그리고 인터넷에 연결하면 어디서나 보이는 내 IP 주소. 계정, 토큰, 설정, 통화 기록, 키는 보내지 않습니다. GitHub가 그 요청을 어떻게 기록하는지는 GitHub의 정책을 따릅니다.

### 체크섬(SHA-256)이 막는 것과 막지 못하는 것

- 막는 것: 내려받다 깨진 파일, 중간에 다른 것으로 바뀐 파일, 릴리스 안의 다른 파일과 뒤섞인 파일. SHA256SUMS의 값과 내려받은 압축 파일의 값이 다르면 업데이트하지 않습니다.
- 막지 못하는 것: 배포한 사람의 GitHub 계정 자체가 남의 손에 넘어가면, 그 사람은 압축 파일과 SHA256SUMS를 함께 바꿔 올릴 수 있습니다. 이때 체크섬은 도움이 되지 않습니다.
- 그래서 업데이트는 자동이 아니고, 내가 명령을 실행하고 "예"라고 답해야만 합니다. 릴리스 안내를 읽고, 원할 때만 업데이트하십시오. 이상해 보이면 하지 마십시오. 업데이트로 바뀐 파일의 이전 판은 `data/backup/<이전 버전>/` 에 남아 있어 되돌릴 수 있습니다.

업데이트 명령이 하지 않는 것: settings.json, bridge_projects.json, update_source.json, data 폴더는 건드리지 않습니다. 압축 파일 안에 절대 경로나 `..` 가 든 항목, 링크가 있으면 거부합니다. GitHub 밖의 주소로 가라는 응답(리디렉트)도 거부합니다. 통화나 중계 서버가 돌고 있으면 시작하지 않습니다.

### 키가 있는 곳

음성 서비스의 키는 내 PC의 settings.json, 또는 settings.json에 이름을 적은 환경 변수에만 있습니다. 그 서비스에 목소리를 요청할 때 말고는 보내지 않고, 기록 파일에 남기지 않으며(오류 문구에서도 지움), 폰 화면에서는 넣을 수도 볼 수도 없습니다. settings.json은 `.gitignore` 에 들어 있어 저장소에 올라가지 않습니다. 키를 넣은 settings.json을 다른 사람에게 보내지 마십시오.

### 폰 통화 화면이 열려 있는 범위

- 중계 서버는 내 PC 안(`127.0.0.1`)에서만 열립니다. 밖에서 들어오는 길은 내가 켠 Tailscale Serve 하나뿐이고, 그 주소는 내 Tailscale 사설망(tailnet)에 로그인한 기기에서만 열립니다.
- tailnet에 들어온 사람은 누구나 그 화면을 열 수 있고, 열면 내 PC의 Claude Code에 일을 시킬 수 있습니다. tailnet을 다른 사람과 같이 쓴다면 settings.json의 `phone_allowed_logins` 에 내 로그인만 적으십시오.
- 다른 웹사이트가 이 화면에 몰래 연결하는 것은 막혀 있습니다(접속 주소와 출처(Origin) 검사). 통화 프로그램이 쓰는 내부 주소(`/api/`)는 비밀 토큰이 있어야 하고, tailnet을 거친 요청은 거부합니다.
- 폰의 설정 화면이 바꿀 수 있는 것은 언어, 비서 이름, 호칭 세 가지뿐이고, 통화 중에는 바꿀 수 없습니다.

### 문제를 발견하면

배포한 곳(GitHub 저장소)의 안내에 따라 알려 주십시오. 키나 개인 정보는 적지 마십시오.

---

## English (short)

**What the tool connects to - nothing else:** (1) its own bridge on `127.0.0.1`; (2) the voice service you chose -
by default the free Microsoft online voice through the edge-tts library, or the service whose key you put in
settings.json (only the sentence to speak and that service's key are sent); (3) Hugging Face, once, when
faster-whisper downloads the recognition model (recognition itself runs on your PC, your voice never leaves it);
(4) PyPI, only while you run the installer (pip); (5) GitHub over HTTPS, only when you run the update command, or the one-line install (`get.ps1` / `get.sh`:
`releases/latest`, then the zip and `SHA256SUMS`; no token, nothing about you or your PC is sent);
(6) your own Tailscale network if you use phone calls. Claude Code is a separate product with its own connection to
Anthropic.

**No telemetry.** No usage data, crash reports, statistics, install pings or automatic update checks. Run
`tests/check_network.py` to verify: it scans every code file and fails on any network use or URL outside the list
above.

**The publisher's PC:** the package contains no address, key or account that leads to it, and updates read public
GitHub releases only. Nothing in it lets the publisher into your PC either.

**What an update check sends to GitHub:** an ordinary web request - which repository's latest release, the generic
User-Agent `voice-call-updater`, and your IP address as with any connection. No account, token, settings, records
or keys.

**The checksum:** SHA-256 against the release's SHA256SUMS catches a broken or swapped download. It cannot help if
the publisher's GitHub account itself is taken over (the zip and SHA256SUMS can then be replaced together). That is
why updating is never automatic: read the release notes and update only when you want to. Replaced files are kept
in `data/backup/<old version>/`. The updater never touches settings.json, bridge_projects.json, update_source.json or
data/, rejects zip entries with absolute paths, `..` or links, refuses redirects outside GitHub, and does not run
while a call or the bridge is running.

**Keys** live only in settings.json (or an environment variable named there) on your PC; they are sent only to that
voice service, never logged, never shown on or accepted from the phone. settings.json is in `.gitignore`.

**The phone page** listens on `127.0.0.1` only; from outside it is reachable only through your own Tailscale Serve,
inside your tailnet. Anyone in your tailnet can open it and give your PC's Claude Code work - use
`phone_allowed_logins`. Other websites are blocked (Host and Origin checks); the internal `/api/` needs a secret token
and refuses tailnet requests; the phone settings view can change only the language, the assistant's name and the form
of address, and not during a call.
