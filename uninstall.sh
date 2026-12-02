#!/bin/sh
# uninstall.sh - removes what install.sh set up (macOS, Linux). It asks before every step.
#
# PREPARED BUT NEVER RUN: only Windows (uninstall.ps1) has been used by the author.
#
# Run it from this folder:   sh uninstall.sh
#
# Steps (each one asked, default = keep): stop the phone bridge and call window, remove the MCP registration
# "voice-call", remove the /call skill folder (only if it names this install), remove .venv, remove downloaded
# speech-recognition models, remove data (call records and logs), remove settings. A sign-in service you registered
# yourself and Tailscale Serve are not touched; the commands to remove them are printed. The program folder is left
# for you to delete.

set -u

ROOT=$(cd "$(dirname "$0")" && pwd)
APP="$ROOT/app"
VENV="$ROOT/.venv"
HELPER="$ROOT/installer/setup_helper.py"
case "$(uname -s 2>/dev/null)" in
  Darwin) OS=macos ;;
  *) OS=linux ;;
esac

PY=""
# the system Python first: the helper must keep working after .venv is removed below
for c in python3.12 python3.13 python3.14 python3 python; do
  if command -v "$c" >/dev/null 2>&1; then PY=$(command -v "$c"); break; fi
done
if [ -z "$PY" ] && [ -x "$VENV/bin/python" ]; then
  PY="$VENV/bin/python"
fi
if [ -z "$PY" ]; then
  printf '%s\n' "Python was not found; remove the items listed in docs/en/uninstall.md by hand. / Python 을 찾지 못했습니다."
  exit 1
fi
LANGC=$("$PY" "$HELPER" lang-of "$ROOT/settings.json")
m() { "$PY" "$HELPER" msg "$LANGC" "$@"; }
say() { printf '  %s\n' "$*"; }
ask() {
  printf '%s %s ' "$1" "$(m yes_no)"
  read -r a || a=""
  case "$a" in y|Y|yes|Yes|YES|ㅛ|예) return 0 ;; *) return 1 ;; esac
}
remove() {
  if rm -rf -- "$1"; then say "$(m u_removed "$1")"; else say "$(m u_fail "$1")"; fi
}

printf '%s\n' "$(m u_title "$ROOT")"
say "$(m u_intro)"
printf '\n'

# phone bridge and call window started from this folder
if command -v pgrep >/dev/null 2>&1 && pgrep -f "$APP/" >/dev/null 2>&1; then
  if ask "$(m u_bridge_stop)"; then
    pkill -f "$APP/phone_bridge.py" 2>/dev/null
    pkill -f "$APP/transcript_viewer.pyw" 2>/dev/null
    say "$(m u_bridge_stopped)"
  fi
fi

# MCP registration
if ask "$(m u_mcp)"; then
  CLAUDE=$(command -v claude 2>/dev/null || true)
  [ -z "$CLAUDE" ] && [ -x "$HOME/.local/bin/claude" ] && CLAUDE="$HOME/.local/bin/claude"
  if [ -n "$CLAUDE" ] && "$CLAUDE" mcp remove voice-call --scope user >/dev/null 2>&1; then
    say "$(m u_mcp_done)"
  else
    say "$(m u_mcp_none)"
  fi
fi

# the /call skill - only the one this install wrote (it names this folder)
SKILL_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills/call"
if [ -f "$SKILL_DIR/SKILL.md" ]; then
  if "$PY" "$HELPER" skill-mine "$SKILL_DIR/SKILL.md" "$ROOT"; then
    if ask "$(m u_skill "$SKILL_DIR")"; then remove "$SKILL_DIR"; else say "$(m u_kept "$SKILL_DIR")"; fi
  else
    say "$(m u_skill_foreign "$SKILL_DIR")"
  fi
fi

# downloaded speech-recognition models (Hugging Face cache, faster-whisper models only)
HUB="${HF_HUB_CACHE:-${HF_HOME:-$HOME/.cache/huggingface}/hub}"
if [ -d "$HUB" ]; then
  COUNT=0
  for d in "$HUB"/models--*faster-whisper*; do [ -d "$d" ] && COUNT=$((COUNT + 1)); done
  if [ "$COUNT" -gt 0 ]; then
    MB=$(du -smL "$HUB"/models--*faster-whisper* 2>/dev/null | awk '{s += $1} END {print s + 0}')
    if ask "$(m u_models "$COUNT" "$MB" "$HUB")"; then
      for d in "$HUB"/models--*faster-whisper*; do
        [ -d "$d" ] || continue
        # huggingface_hub 2.x: large files live in the shared store <hub>/blobs, linked from here; remove a shared
        # file only when no other model refers to it
        for l in "$d"/blobs/*; do
          [ -L "$l" ] || continue
          t=$(readlink -f "$l") || continue
          case "$t" in
            "$HUB"/blobs/*) if [ -f "$t.refs" ] && ! grep -qv 'faster-whisper' "$t.refs"; then rm -f -- "$t" "$t.refs" "$t.lock"; fi ;;
          esac
        done
        remove "$d"
      done
    fi
  fi
fi

# call records and logs
if [ -d "$ROOT/data" ]; then
  if ask "$(m u_data)"; then remove "$ROOT/data"; else say "$(m u_kept "$ROOT/data")"; fi
fi

# settings
if [ -f "$ROOT/settings.json" ] || [ -f "$ROOT/bridge_projects.json" ]; then
  if ask "$(m u_settings)"; then
    [ -f "$ROOT/settings.json" ] && remove "$ROOT/settings.json"
    [ -f "$ROOT/bridge_projects.json" ] && remove "$ROOT/bridge_projects.json"
  fi
fi

# Python environment - last, because the messages may come from its Python when no system Python exists:
# every text still needed is read before it is removed.
if [ "$OS" = macos ]; then MSG_SERVICE=$(m sh_u_service_macos); else MSG_SERVICE=$(m sh_u_service_linux); fi
MSG_TAILSCALE=$(m sh_u_tailscale)
MSG_RESTART=$(m u_restart)
MSG_DONE=$(m u_done "$ROOT")
if [ -d "$VENV" ]; then
  if ask "$(m u_venv)"; then
    MSG_OK=$(m u_removed "$VENV"); MSG_FAIL=$(m u_fail "$VENV")
    if rm -rf -- "$VENV"; then say "$MSG_OK"; else say "$MSG_FAIL"; fi
  else
    say "$(m u_kept "$VENV")"
  fi
fi

printf '\n'
say "$MSG_SERVICE"
say "$MSG_TAILSCALE"
printf '    tailscale serve --https=8443 off\n\n'
say "$MSG_RESTART"
printf '%s\n' "$MSG_DONE"
