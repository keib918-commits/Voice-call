#!/bin/sh
# install.sh - installs the voice-call tool for Claude Code on macOS or Linux.
#
# PREPARED BUT NEVER RUN: only Windows (install.ps1) has been used by the author. See docs/en/macos-linux.md.
#
# Run it from this folder:   sh install.sh        (or: chmod +x install.sh && ./install.sh)
#
# What it does (it asks before anything outside this folder), the same as install.ps1:
#   0. asks the language first (1 = Korean, 2 = English) on a first install
#   1. checks Python 3.12+ and Claude Code
#   2. makes a Python environment in .venv inside this folder and installs requirements.txt
#      (Linux with an NVIDIA card: requirements-gpu.txt if you agree)
#   3. creates settings.json (asking the assistant's name, form of address, wake word) and bridge_projects.json
#   4. creates data/bridge_token.txt (secret for the phone bridge)
#   5. registers the MCP server "voice-call" in Claude Code (user scope), or prints the command
#   6. copies the /call skill into ~/.claude/skills/call (asked; an existing folder is moved aside, not deleted)
#   7. PRINTS a systemd user unit (Linux) or launchd plist (macOS) for the phone bridge - it installs neither
#   8. prints the Tailscale Serve command for phone calls - it does not run it
# System packages the program needs are listed, never installed. Running it again is safe.
# Messages come from installer/messages.<ko|en>.json through installer/setup_helper.py.

set -u

ROOT=$(cd "$(dirname "$0")" && pwd)
APP="$ROOT/app"
VENV="$ROOT/.venv"
VPY="$VENV/bin/python"
HELPER="$ROOT/installer/setup_helper.py"
SETTINGS="$ROOT/settings.json"
case "$(uname -s 2>/dev/null)" in
  Darwin) OS=macos ;;
  Linux) OS=linux ;;
  *) OS=other ;;
esac

# ------------------------------------------------------------------ Python 3.12+ (needed for the questions too)
PY=""
if [ -x "$VPY" ] && "$VPY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1 && "$VPY" -m pip --version >/dev/null 2>&1; then
  PY="$VPY"
else
  for c in python3.12 python3.13 python3.14 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1; then
      PY=$(command -v "$c")
      break
    fi
  done
fi
if [ -z "$PY" ]; then
  printf '%s\n' "Python 3.12 이상을 찾지 못했습니다. / Python 3.12 or newer was not found."
  printf '%s\n' "macOS: https://www.python.org/downloads/ (or: brew install python@3.12)"
  printf '%s\n' "Linux: sudo apt install python3.12 python3.12-venv  (Fedora: sudo dnf install python3.12)"
  exit 1
fi

LANGC=ko
m() { "$PY" "$HELPER" msg "$LANGC" "$@"; }
say() { printf '  %s\n' "$*"; }
step() { STEPNO=$((STEPNO + 1)); printf '\n[%s] %s\n' "$STEPNO" "$(m "$1")"; }
ask() {
  printf '%s %s ' "$1" "$(m yes_no)"
  read -r a || a=""
  case "$a" in y|Y|yes|Yes|YES|ㅛ|예) return 0 ;; *) return 1 ;; esac
}
read_default() {
  # $1 = prompt, $2 = default; Enter alone keeps the default. Result in REPLY_VALUE.
  printf '  %s: ' "$1"
  read -r REPLY_VALUE || REPLY_VALUE=""
  [ -z "$REPLY_VALUE" ] && REPLY_VALUE="$2"
}
STEPNO=0

# ------------------------------------------------------------------ 0. language (first install only)
NEW=1
if [ -f "$SETTINGS" ]; then
  NEW=0
  LANGC=$("$PY" "$HELPER" lang-of "$SETTINGS")
else
  printf '%s\n' "$(m lang_ask)"
  printf '  %s: ' "$(m lang_prompt)"
  read -r a || a=""
  LANGC=$("$PY" "$HELPER" lang-code "$a")
fi
printf '%s\n' "$(m title "$ROOT")"
[ "$NEW" = 1 ] && say "$(m lang_chosen)"
say "$(m sh_untested)"

# ------------------------------------------------------------------ 1. Python and Claude Code
step py_check
say "$(m py_found "$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])')" "$PY")"
if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)'; then say "$(m py_newer)"; fi

step claude_check
CLAUDE=""
if command -v claude >/dev/null 2>&1; then
  CLAUDE=$(command -v claude)
else
  for p in "$HOME/.local/bin/claude" "$HOME/.claude/local/claude" "$HOME/.npm-global/bin/claude" /opt/homebrew/bin/claude /usr/local/bin/claude; do
    if [ -x "$p" ]; then CLAUDE="$p"; break; fi
  done
fi
if [ -n "$CLAUDE" ]; then
  say "$(m claude_found "$CLAUDE")"
else
  say "$(m claude_missing)"
  printf '    %s\n' "$(m sh_claude_cmd)"
  if ! ask "$(m claude_missing_go)"; then say "$(m abort)"; exit 1; fi
fi

# ------------------------------------------------------------------ 2. environment and packages
step venv
if [ -x "$VPY" ] && "$VPY" -m pip --version >/dev/null 2>&1; then
  say "$(m venv_exists "$VENV")"
else
  say "$(m venv_create "$VENV")"
  # --clear: a half-made environment from an earlier failed attempt (no pip) is rebuilt, not reused
  if ! "$PY" -m venv --clear "$VENV" || [ ! -x "$VPY" ]; then
    rm -rf -- "$VENV"
    say "$(m venv_fail)"
    say "$(m sh_venv_hint)"
    exit 1
  fi
fi

step pip
if ! "$VPY" -m pip install --disable-pip-version-check -r "$ROOT/requirements.txt"; then
  say "$(m pip_fail)"
  exit 1
fi
if [ "$OS" = linux ] && command -v nvidia-smi >/dev/null 2>&1; then
  say "$(m gpu_found "$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1)")"
  if "$VPY" -m pip show -q nvidia-cublas-cu12 >/dev/null 2>&1; then
    say "$(m kept requirements-gpu.txt)"
  elif ask "$(m gpu_ask)"; then
    "$VPY" -m pip install --disable-pip-version-check -r "$ROOT/requirements-gpu.txt" || say "$(m gpu_fail)"
    say "$(m sh_gpu_ld)"
  else
    say "$(m gpu_skip)"
  fi
else
  say "$(m gpu_none)"
fi
if [ "$OS" = macos ]; then
  say "$(m sh_sys_packages "$(m sh_sys_macos)")"
else
  say "$(m sh_sys_packages "$(m sh_sys_linux)")"
fi
MISSING=""
"$VPY" -c 'import sounddevice' >/dev/null 2>&1 || MISSING="PortAudio"
"$VPY" -c 'import tkinter' >/dev/null 2>&1 || MISSING="${MISSING:+$MISSING, }tkinter"
if [ -n "$MISSING" ]; then
  say "$(m sh_sys_missing "$MISSING")"
elif ! "$VPY" -c 'import sys, sounddevice as sd; sys.exit(0 if len(sd.query_devices()) else 1)' >/dev/null 2>&1; then
  say "$(m sh_no_audio_device)"
fi

# ------------------------------------------------------------------ 3-4. settings, project list, data, token
step files
if [ -f "$SETTINGS" ]; then
  say "$(m kept "$SETTINGS")"
  say "$(m names_change "$SETTINGS")"
else
  say "$(m names_intro)"
  DEF_NAME=$(m default_name)
  DEF_TITLE=$(m default_title)
  read_default "$(m ask_name "$DEF_NAME")" "$DEF_NAME"; NAME=$REPLY_VALUE
  read_default "$(m ask_title "$DEF_TITLE")" "$DEF_TITLE"; TITLE=$REPLY_VALUE
  read_default "$(m ask_wake "$NAME")" "$NAME"; WAKE=$REPLY_VALUE
  "$PY" "$HELPER" settings "$ROOT" "$LANGC" "$NAME" "$TITLE" "$WAKE"
  say "$(m created "$SETTINGS")"
  say "$(m names_saved "$NAME" "$TITLE" "$WAKE")"
  say "$(m names_change "$SETTINGS")"
fi
if [ -f "$ROOT/bridge_projects.json" ]; then
  say "$(m kept "$ROOT/bridge_projects.json")"
else
  cp "$ROOT/bridge_projects.example.json" "$ROOT/bridge_projects.json" && say "$(m created "$ROOT/bridge_projects.json")"
fi
mkdir -p "$ROOT/data/calls"
if [ -f "$ROOT/data/bridge_token.txt" ]; then
  say "$(m kept "$ROOT/data/bridge_token.txt")"
else
  "$PY" "$HELPER" token "$ROOT/data/bridge_token.txt" && say "$(m token_created "$ROOT/data/bridge_token.txt")"
fi

# ------------------------------------------------------------------ 5. MCP server registration
step mcp
MCP_CMD="claude mcp add --scope user voice-call -- \"$VPY\" \"$APP/server.py\""
if [ -z "$CLAUDE" ]; then
  say "$(m sh_mcp_manual)"
  printf '    %s\n' "$MCP_CMD"
else
  DO_ADD=1
  if "$CLAUDE" mcp get voice-call >/dev/null 2>&1; then
    if ask "$(m mcp_exists)"; then
      "$CLAUDE" mcp remove voice-call >/dev/null 2>&1
    else
      DO_ADD=0
      say "$(m mcp_kept)"
    fi
  fi
  if [ "$DO_ADD" = 1 ]; then
    if "$CLAUDE" mcp add --scope user voice-call -- "$VPY" "$APP/server.py"; then
      say "$(m mcp_added)"
    else
      say "$(m sh_mcp_fail)"
      printf '    %s\n' "$MCP_CMD"
    fi
  fi
fi

# ------------------------------------------------------------------ 6. the /call skill
step skill
SKILL_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/call"
if "$PY" "$HELPER" skill-same "$SKILL_DIR/SKILL.md" "$ROOT"; then
  say "$(m kept "$SKILL_DIR/SKILL.md")"
elif ask "$(m skill_ask "$SKILL_DIR")"; then
  GO=1
  if [ -e "$SKILL_DIR" ]; then
    BAK="$SKILL_DIR.bak-$(date +%Y%m%d-%H%M%S)"
    if ask "$(m skill_exists "$SKILL_DIR" "$BAK")"; then mv "$SKILL_DIR" "$BAK"; else GO=0; fi
  fi
  if [ "$GO" = 1 ]; then
    mkdir -p "$SKILL_DIR"
    "$PY" "$HELPER" skill-text "$ROOT" > "$SKILL_DIR/SKILL.md"
    say "$(m skill_done "$SKILL_DIR/SKILL.md")"
  else
    say "$(m skill_skipped)"
  fi
else
  say "$(m skill_skipped)"
fi

# ------------------------------------------------------------------ 7. phone bridge (printed, not installed)
step startup
START_CMD="nohup \"$VPY\" \"$APP/phone_bridge.py\" >/dev/null 2>&1 &"
if [ "$OS" = linux ] || [ "$OS" = macos ]; then
  say "$(m sh_service_title)"
  printf '\n'
  "$PY" "$HELPER" service "$OS" "$ROOT"
  printf '\n'
  if [ "$OS" = linux ]; then say "$(m sh_service_linux)"; else say "$(m sh_service_macos)"; fi
fi
say "$(m sh_start_now "$START_CMD")"
if command -v pgrep >/dev/null 2>&1 && pgrep -f "$APP/phone_bridge.py" >/dev/null 2>&1; then
  say "$(m start_now_running)"
elif ask "$(m start_now_ask)"; then
  nohup "$VPY" "$APP/phone_bridge.py" >/dev/null 2>&1 &
  say "$(m start_now_done)"
fi

# ------------------------------------------------------------------ 8. phone part (printed, not run)
PORT=$("$PY" -c 'import json,sys
try:
    print(int(json.load(open(sys.argv[1], encoding="utf-8-sig")).get("bridge_port") or 3791))
except Exception:
    print(3791)' "$SETTINGS")
printf '\n%s\n' "$(m tailscale_title)"
say "$(m tailscale_1)"
say "$(m sh_tailscale_2)"
printf '    tailscale serve --bg --https=8443 http://127.0.0.1:%s\n' "$PORT"
say "$(m tailscale_3)"
say "$(m projects_note "$ROOT/bridge_projects.json")"
printf '\n%s\n' "$(m sh_done)"
say "$(m first_call_note)"
