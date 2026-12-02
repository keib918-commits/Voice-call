# 제거

[English](../en/uninstall.md) | 한국어 · [README로 돌아가기](../../README_KO.md)

## 순서

1. 열려 있는 Claude Code(VS Code 포함)와 통화 창을 모두 닫습니다.
2. 설치 폴더의 `uninstall.cmd`를 더블클릭합니다. 항목마다 지울지 묻습니다: 중계 서버 끄기, Claude Code 등록 지우기, 통화 스킬 지우기(이 설치가 넣은 것일 때만), 자동 시작 바로가기, `.venv`, 내려받은 음성 인식 모델, 통화 기록(`data`), 설정 파일. "아니오"로 답한 것은 그대로 남습니다. 통화 기록은 지우면 되살릴 수 없습니다.
3. 폰 통화를 썼다면 PowerShell에서 `tailscale serve --https=8443 off`.
4. 마지막으로 설치 폴더를 지웁니다.

## macOS · Linux

폴더에서 `sh uninstall.sh`를 실행하면 자동 시작 바로가기를 뺀 같은 항목을 차례로 묻습니다. 로그인 때 중계 서버를 켜는 서비스(Linux는 systemd, macOS는 launchd)를 직접 등록했다면 제거 프로그램은 그 서비스를 지우지 않고 지우는 명령만 화면에 보여 줍니다. 그 명령을 실행한 뒤 폴더를 지우십시오. 폰 통화를 썼다면 터미널에서 `tailscale serve --https=8443 off`를 실행합니다.
