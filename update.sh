#!/bin/sh
# update.sh - updates this installation (macOS, Linux) to the latest GitHub release, ONLY when you run it.
#
# PREPARED BUT NEVER RUN on macOS or Linux (the updater it calls, installer/updater.py, was tested on Windows).
#
# Run it from this folder:   sh update.sh
#
# 1. refuses while Claude Code, the call window or the phone bridge of THIS folder is running
# 2. runs installer/updater.py, which reads update_source.json and VERSION, asks GitHub's public API for the latest
#    release, shows the version and its notes, asks you, downloads the zip and SHA256SUMS, checks the SHA-256, backs up
#    the files it replaces into data/backup/<old version>/ and copies only the package's own files (never
#    settings.json, bridge_projects.json, update_source.json or data/)
# 3. after a successful update, offers to run install.sh again
# The whole script is one function called on the last line: the shell reads it completely before it runs, so the
# update may replace this file safely.

set -u

main() {
  ROOT=$(cd "$(dirname "$0")" && pwd)
  APP="$ROOT/app"
  HELPER="$ROOT/installer/setup_helper.py"
  PY=""
  if [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
  else
    for c in python3.12 python3.13 python3.14 python3 python; do
      if command -v "$c" >/dev/null 2>&1; then PY=$(command -v "$c"); break; fi
    done
  fi
  if [ -z "$PY" ]; then
    printf '%s\n' "Python was not found - run install.sh first. / Python 을 찾지 못했습니다. 먼저 install.sh 를 실행하십시오."
    return 1
  fi
  LANGC=$("$PY" "$HELPER" lang-of "$ROOT/settings.json")

  # 1. nothing of this folder may be running
  if command -v pgrep >/dev/null 2>&1 && pgrep -f "$APP/" >/dev/null 2>&1; then
    printf '%s\n' "$("$PY" "$HELPER" msg "$LANGC" up_title "$ROOT")"
    printf '  %s\n' "$("$PY" "$HELPER" msg "$LANGC" up_busy "server.py / phone_bridge.py / transcript_viewer.pyw")"
    return 3
  fi

  # 2. the updater itself
  "$PY" "$ROOT/installer/updater.py"
  RC=$?

  # 3. after an update: the installer again (it is the NEW install.sh), then reopen Claude Code
  if [ "$RC" = 0 ]; then
    printf '%s %s ' "$("$PY" "$HELPER" msg "$LANGC" up_run_installer)" "$("$PY" "$HELPER" msg "$LANGC" yes_no)"
    read -r a || a=""
    case "$a" in y|Y|yes|Yes|YES|ㅛ|예) sh "$ROOT/install.sh" ;; *) ;; esac
    printf '  %s\n' "$("$PY" "$HELPER" msg "$LANGC" up_reopen)"
  fi
  return "$RC"
}

main "$@"; exit $?
