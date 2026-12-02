# 업데이트

[English](../en/update.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

이 도구는 스스로 새 판을 확인하지 않습니다. 내가 업데이트 명령을 실행할 때만 GitHub에 최신 판을 묻습니다(무엇이 오가는지는 [SECURITY.md](../../SECURITY.md)).

## 준비

설치 폴더의 `update_source.json`에 새 판을 받을 GitHub 저장소가 `"repo": "소유자/저장소이름"`으로 적혀 있어야 합니다. 받은 패키지에 이미 적혀 있으면 그대로 두십시오. `"OWNER/NAME"` 그대로면 업데이트 명령은 "받을 곳이 정해져 있지 않다"고만 하고 아무것도 하지 않습니다. 지금 버전은 `VERSION` 파일에 있습니다.

## 순서

1. Claude Code(VS Code 포함), 통화 창, 중계 서버를 모두 끕니다. 하나라도 켜져 있으면 업데이트 명령이 시작하지 않고 무엇이 켜져 있는지 알려 줍니다(자동 시작으로 켜진 중계 서버는 작업 관리자 > 세부 정보에서 pythonw.exe를 끝내거나 PC를 다시 시작한 직후에 실행).
2. 설치 폴더의 `update.cmd`를 더블클릭합니다. (PowerShell: `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`. macOS·Linux: `sh update.sh` — [macOS · Linux](macos-linux.md) 참고.)
3. 지금 버전, 최신 버전, 배포한 사람이 쓴 릴리스 안내가 나옵니다. 읽어 보고 업데이트하려면 `y`를 누릅니다. 이미 최신이면 그렇다고 하고 끝납니다.
4. 업데이트 명령이 릴리스의 압축 파일과 `SHA256SUMS` 파일을 내려받아 압축 파일이 바뀌거나 깨지지 않았는지 SHA-256으로 확인합니다. 값이 다르거나 둘 중 하나가 없으면 아무것도 바꾸지 않고 멈춥니다.
5. 바꿀 파일의 지금 판을 먼저 `data\backup\<이전 버전>\`에 복사해 둔 뒤 패키지 파일만 새 것으로 바꿉니다. 바꾸는 것은 `app`·`skills`·`installer`·`tests`·`docs` 폴더, 설치·제거·업데이트 스크립트, 한 줄 설치 스크립트 `get.ps1`·`get.sh`, requirements 파일, 예시 파일, `VERSION`, `.gitignore`, 그리고 `README.md`·`README_KO.md`·`LICENSE.md`·`SECURITY.md`·`THIRD_PARTY.md`·`CHANGELOG.md`·`CHECKLIST.md`입니다. 다섯 폴더 안에서 새 판에 없는 옛 파일은 지웁니다(이것도 백업에 남습니다). `settings.json`, `bridge_projects.json`, `update_source.json`, `data` 폴더는 건드리지 않습니다. 0.1.1 이하에서 시작한 업데이트는 옛 업데이트 명령이 하므로 `README.md`와 `docs` 폴더가 오지 않습니다. 이 둘은 릴리스 압축 파일에서 꺼내 쓰십시오.
6. 설치 프로그램을 다시 실행할지 묻습니다. 새 판에서 필요한 패키지가 바뀌었을 수 있으니 "예"를 권합니다(설정과 기록은 그대로 둡니다).
7. Claude Code를 다시 켭니다. 폰 통화를 쓰면 중계 서버도 다시 켜고 폰에서 페이지를 새로 고칩니다.

## 실패했을 때와 되돌리기

어느 단계에서든 실패하면 설치는 업데이트 전 그대로이고 무엇이 실패했는지 화면에 나옵니다. 업데이트한 뒤 되돌리고 싶으면 `data\backup\<이전 버전>\` 안의 파일을 설치 폴더에 같은 자리로 복사합니다.

## 직접 받는 방법 (업데이트 명령을 쓸 수 없을 때)

새 판의 압축 파일과 `SHA256SUMS`를 받아 PowerShell에서 `Get-FileHash <압축 파일> -Algorithm SHA256`으로 나온 값이 `SHA256SUMS`의 값과 같은지 확인합니다. Claude Code와 통화 창, 중계 서버를 끄고 같은 폴더에 덮어쓴 뒤 `install.cmd`를 다시 실행합니다. 내 설정(`settings.json`, `bridge_projects.json`)과 통화 기록(`data` 폴더)은 배포 파일에 들어 있지 않으므로 덮어써지지 않습니다. 폰 화면도 내 PC의 파일에서 나오므로 새 판을 덮어쓴 뒤 폰에서 페이지를 새로 고치면 바뀝니다.
