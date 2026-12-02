#!/bin/sh
# get.sh - one-line install of Voice-call (hands-free voice calls for Claude Code) on macOS and Linux:
#   curl -fsSL https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.sh | sh
#
# What it does - read it before you run it:
#   1. asks GitHub's public API for the latest release of keib918-commits/Voice-call (no account, no token)
#   2. downloads the release's zip and SHA256SUMS into a new temporary folder; a SHA-256 mismatch stops everything
#   3. unpacks the zip into ~/Voice-call, the folder the tool lives in; refuses if that folder is not empty
#   4. starts the normal installer (sh install.sh) with its questions on your terminal; it asks before every change
# It talks only to GitHub over HTTPS, sends nothing about you or this computer, installs no other software, and
# writes only to the temporary folder (removed at the end) and the Voice-call folder. Needs curl, unzip, and
# sha256sum or shasum (it says which one is missing).
#
# Optional environment variables (e.g.  curl -fsSL <url above> | VOICE_CALL_GET_DEST="$HOME/apps/Voice-call" sh):
#   VOICE_CALL_GET_DEST=<folder>   install into this folder instead of ~/Voice-call
#   VOICE_CALL_GET_NO_INSTALL=1    stop after unpacking; do not start the installer
#   VOICE_CALL_GET_TEST_API=<url>  FOR TESTS ONLY: replaces https://api.github.com; accepted only when it is exactly
#                                  http://127.0.0.1:<port> (anything else is ignored)
# Exit code: 0 done, 1 failed (nothing installed), 2 the folder is not empty (nothing changed), otherwise the
# installer's own exit code. POSIX sh. The whole script is functions plus one call on the last line, so a cut-off
# download runs nothing.

set -u

say() { printf '  %s\n' "$*"; }

die() {
  printf '  Voice-call was not installed: %s\n' "$*" >&2
  cleanup
  exit 1
}

cleanup() {
  if [ -n "${TMPD:-}" ] && [ -d "$TMPD" ]; then rm -rf -- "$TMPD"; fi
  TMPD=""
}

lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

resolve_api() {
  # the test hook: only exactly http://127.0.0.1:<port> (optionally with one trailing /) is accepted
  API=https://api.github.com
  TEST=0
  PROTO='=https'
  [ -n "${VOICE_CALL_GET_TEST_API:-}" ] || return 0
  _ok=0
  case $VOICE_CALL_GET_TEST_API in
    http://127.0.0.1:*)
      _p=${VOICE_CALL_GET_TEST_API#http://127.0.0.1:}
      _p=${_p%/}
      case $_p in
        ''|*[!0-9]*) ;;
        *) [ "${#_p}" -le 5 ] && _ok=1 ;;
      esac
      ;;
  esac
  if [ "$_ok" = 1 ]; then
    API="http://127.0.0.1:$_p"
    TEST=1
    PROTO='=http,https'
    NO_PROXY=127.0.0.1
    no_proxy=127.0.0.1
    export NO_PROXY no_proxy
  else
    say "note: VOICE_CALL_GET_TEST_API ignored (only http://127.0.0.1:<port> is accepted)"
  fi
}

allowed_url() {
  # https on a GitHub host only (no user name, no other port); plain http to 127.0.0.1 only in test mode
  case $1 in
    *[[:space:]]*|*\"*|*\'*|*\\*) return 1 ;;
  esac
  case $1 in
    https:*)
      _h=${1#https:}
      case $_h in //*) _h=${_h#//} ;; *) return 1 ;; esac
      _h=${_h%%/*}
      case $_h in ''|*[!a-z0-9.-]*) return 1 ;; esac
      for _g in $GITHUB_HOSTS; do
        [ "$_h" = "$_g" ] && return 0
      done
      return 1
      ;;
    http://127.0.0.1:*)
      [ "$TEST" = 1 ] || return 1
      _r=${1#http://127.0.0.1:}
      _p=${_r%%/*}
      case $_p in ''|*[!0-9]*) return 1 ;; esac
      return 0
      ;;
  esac
  return 1
}

host_of() { _x=${1#*://}; printf '%s' "${_x%%/*}"; }

http_message() {
  if [ "$1" = 404 ] && [ "$2" = releases/latest ]; then
    printf '%s' "GitHub has no published release of $REPO (HTTP 404). The repository may not be public yet."
  elif [ "$1" = 403 ] || [ "$1" = 429 ]; then
    printf '%s' "GitHub refused the request (HTTP $1) - usually the hourly limit for requests without an account. Try again later."
  else
    printf '%s' "HTTP $1 for $2"
  fi
}

fetch() {
  # $1 url, $2 output file, $3 Accept, $4 size limit, $5 label. One request at a time: every address, redirects
  # included, is checked BEFORE anything is sent to it (curl does not follow redirects by itself here).
  _url=$1
  _hop=0
  while :; do
    allowed_url "$_url" || die "refused address (not a GitHub download address): $_url"
    _res=$(curl -sS --proto "$PROTO" --connect-timeout 20 --max-time 300 --max-filesize "$4" \
      -A "$UA" -H "Accept: $3" -o "$2" -w '%{http_code} %{redirect_url}' "$_url" </dev/null) \
      || die "could not reach $(host_of "$_url") ($5)"
    _code=${_res%% *}
    _loc=${_res#* }
    case $_code in
      200)
        _size=$(wc -c < "$2" | tr -d ' ')
        [ "$_size" -le "$4" ] || die "$5 is larger than expected"
        return 0
        ;;
      301|302|303|307|308)
        _hop=$((_hop + 1))
        [ "$_hop" -le 5 ] || die "too many redirects ($5)"
        [ -n "$_loc" ] || die "redirect without an address ($5)"
        _url=$_loc
        ;;
      *)
        die "$(http_message "$_code" "$5")"
        ;;
    esac
  done
}

hash_of() {
  if [ "$HASHER" = sha256sum ]; then sha256sum "$1"; else shasum -a 256 "$1"; fi | awk '{ print tolower($1) }'
}

sum_for() {
  # $1 SHA256SUMS file, $2 file name. Lines "<sha256> *<file>" or "<sha256>  <file>" (as installer/updater.py reads them)
  awk -v n="$2" '
    { line = $0; sub(/\r$/, "", line); sub(/^[ \t]+/, "", line)
      h = substr(line, 1, 64); rest = substr(line, 65)
      if (length(h) != 64 || h !~ /^[0-9a-fA-F]+$/ || rest !~ /^[ \t]/) next
      sub(/^[ \t]+/, "", rest); sub(/^\*/, "", rest); sub(/[ \t]+$/, "", rest)
      if (rest == n) want = tolower(h) }
    END { if (want != "") print want }' "$1"
}

version_key() {
  # "v0.1.1" and "0.1.1" match, so do "0.2" and "0.2.0"; prints "bad" for anything else
  _v=$(printf '%s' "$1" | tr -d ' \t\r\n')
  _v=${_v#"$BOM"}
  case $_v in v*|V*) _v=${_v#?} ;; esac
  _v=${_v%%[-+]*}
  case $_v in ''|.*|*.|*..*|*[!0-9.]*) printf 'bad'; return 0 ;; esac
  while :; do
    case $_v in *.0) _v=${_v%.0} ;; *) break ;; esac
  done
  printf '%s' "$_v"
}

occupied() {
  # a file, a link, or a folder with anything in it
  [ -e "$1" ] || [ -L "$1" ] || return 1
  [ -d "$1" ] || return 0
  [ -n "$(ls -A "$1" 2>/dev/null)" ]
}

already_there() {
  printf '  %s\n' "$1 already exists and is not empty: Voice-call seems to be there already. Nothing was changed." >&2
  say "To update it, run 'sh update.sh' in that folder (to finish or repair an installation: 'sh install.sh' there)."
  say "To install into another folder, set VOICE_CALL_GET_DEST to a new or empty folder and run this again."
}

main() {
  REPO=keib918-commits/Voice-call
  # the hosts a release download may come from - the same list as installer/updater.py
  GITHUB_HOSTS="api.github.com github.com objects.githubusercontent.com release-assets.githubusercontent.com github-releases.githubusercontent.com"
  UA=voice-call-get
  MAX_JSON=2097152
  MAX_ZIP=209715200
  MAX_UNZIPPED=524288000
  MAX_ENTRIES=5000
  BOM=$(printf '\357\273\277')
  TMPD=""
  trap 'cleanup' EXIT
  trap 'cleanup; exit 130' INT TERM HUP

  printf '%s\n' "Voice-call one-line install"
  resolve_api
  NO_INSTALL=0
  case ${VOICE_CALL_GET_NO_INSTALL:-} in ''|0) ;; *) NO_INSTALL=1 ;; esac

  DEST=${VOICE_CALL_GET_DEST:-}
  if [ -z "$DEST" ]; then
    [ -n "${HOME:-}" ] || die "HOME is not set; set VOICE_CALL_GET_DEST to the folder to install into"
    DEST="$HOME/Voice-call"
  fi
  case $DEST in /*) ;; *) DEST="$(pwd)/$DEST" ;; esac
  say "install folder: $DEST"
  if occupied "$DEST"; then already_there "$DEST"; return 2; fi

  # under "curl ... | sh" this shell's input is the download itself, so the installer's questions go to the
  # terminal (/dev/tty). Without one, stop before downloading anything.
  if [ "$NO_INSTALL" = 0 ] && ! ( : </dev/tty ) 2>/dev/null; then
    printf '  %s\n' "No terminal to answer the installer's questions (/dev/tty cannot be opened). Nothing was downloaded." >&2
    say "Run the command in a terminal window, or set VOICE_CALL_GET_NO_INSTALL=1 to only unpack and run 'sh install.sh' later."
    return 1
  fi

  MISSING=""
  command -v curl >/dev/null 2>&1 || MISSING="curl"
  command -v unzip >/dev/null 2>&1 || MISSING="${MISSING:+$MISSING, }unzip"
  if command -v sha256sum >/dev/null 2>&1; then HASHER=sha256sum
  elif command -v shasum >/dev/null 2>&1; then HASHER=shasum
  else MISSING="${MISSING:+$MISSING, }sha256sum or shasum"; fi
  for _c in awk sed tr wc cp mkdir; do
    command -v "$_c" >/dev/null 2>&1 || MISSING="${MISSING:+$MISSING, }$_c"
  done
  if [ -n "$MISSING" ]; then
    printf '  %s\n' "Missing on this computer: $MISSING. Nothing was downloaded." >&2
    case $MISSING in
      *unzip*) say "Install it with your system's package manager (Debian/Ubuntu: sudo apt install unzip), then run this again." ;;
      *) say "Install it with your system's package manager, then run this again." ;;
    esac
    return 1
  fi

  TMPD=$(mktemp -d "${TMPDIR:-/tmp}/voice-call-get.XXXXXX" 2>/dev/null) || TMPD=""
  if [ -z "$TMPD" ]; then
    TMPD="${TMPDIR:-/tmp}/voice-call-get.$$"
    (umask 077 && mkdir -- "$TMPD") || { TMPD=""; die "could not create a temporary folder"; }
  fi

  # 1. the latest release
  RELURL="$API/repos/$REPO/releases/latest"
  say "asking GitHub for the latest release: $RELURL"
  fetch "$RELURL" "$TMPD/release.json" 'application/vnd.github+json' "$MAX_JSON" releases/latest
  # no JSON tool is assumed: one field per line, then the values of "tag_name" and every "browser_download_url"
  tr ',' '\n' < "$TMPD/release.json" > "$TMPD/release.lines"
  TAG=$(sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$TMPD/release.lines" | head -n 1)
  [ -n "$TAG" ] || die "GitHub did not answer with a release"
  sed -n 's/.*"browser_download_url"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$TMPD/release.lines" > "$TMPD/urls"

  # the same choice as installer/updater.py: exactly one .zip (several -> the one named voice-call*), and SHA256SUMS
  ZIP_URL=""; NZIP=0; VC_URL=""; NVC=0; SUMS_URL=""
  while IFS= read -r _u; do
    [ -n "$_u" ] || continue
    _n=${_u##*/}
    _l=$(lower "$_n")
    case $_l in
      *.zip)
        NZIP=$((NZIP + 1))
        [ "$NZIP" = 1 ] && ZIP_URL=$_u
        case $_l in voice-call*) NVC=$((NVC + 1)); [ "$NVC" = 1 ] && VC_URL=$_u ;; esac
        ;;
    esac
    case $_n in SHA256SUMS|SHA256SUMS.txt) [ -n "$SUMS_URL" ] || SUMS_URL=$_u ;; esac
  done < "$TMPD/urls"
  if [ "$NZIP" -gt 1 ] && [ "$NVC" -gt 0 ]; then NZIP=$NVC; ZIP_URL=$VC_URL; fi
  [ "$NZIP" = 1 ] || die "the release does not have exactly one zip file"
  [ -n "$SUMS_URL" ] || die "the release has no SHA256SUMS file"
  ZIP_NAME=${ZIP_URL##*/}
  say "latest release: $TAG ($ZIP_NAME)"

  # 2. download and check
  fetch "$SUMS_URL" "$TMPD/SHA256SUMS" application/octet-stream "$MAX_JSON" SHA256SUMS
  WANT=$(sum_for "$TMPD/SHA256SUMS" "$ZIP_NAME")
  [ -n "$WANT" ] || die "SHA256SUMS has no line for $ZIP_NAME"
  ZIP="$TMPD/release.zip"
  fetch "$ZIP_URL" "$ZIP" application/octet-stream "$MAX_ZIP" "$ZIP_NAME"
  GOT=$(hash_of "$ZIP")
  [ "$GOT" = "$WANT" ] || die "SHA-256 mismatch: the zip is $GOT, SHA256SUMS says $WANT. The download is damaged or not the published file."
  say "SHA-256 verified: $GOT"

  # 3. unpack - like installer/updater.py: refuse absolute paths, "..", drive letters, ":" and links before writing
  if ! unzip -Z1 "$ZIP" > "$TMPD/names" 2>/dev/null; then
    # an unzip without zipinfo mode (e.g. BusyBox): the names from the plain listing
    unzip -l "$ZIP" 2>/dev/null | awk 'p == 1 && /^ *-+/ { exit } p == 1 { sub(/^ *[0-9]+ +[^ ]+ +[^ ]+ +/, ""); print } /^ *-+/ { p = 1 }' > "$TMPD/names"
  fi
  NENT=0
  while IFS= read -r _e; do
    NENT=$((NENT + 1))
    _f=$(printf '%s' "$_e" | tr '\\' '/')
    case $_f in ''|/*|*:*) die "unsafe path in the zip: $_e" ;; esac
    case /$_f/ in */../*) die "unsafe path in the zip: $_e" ;; esac
  done < "$TMPD/names"
  [ "$NENT" -gt 0 ] || die "could not read the zip"
  [ "$NENT" -le "$MAX_ENTRIES" ] || die "the zip has too many entries"
  TOTAL=$(unzip -l "$ZIP" 2>/dev/null | tail -n 1 | awk '{ print $1 }')
  case $TOTAL in ''|*[!0-9]*) die "could not read the zip" ;; esac
  [ "$TOTAL" -le "$MAX_UNZIPPED" ] || die "the zip unpacks larger than expected"
  if unzip -Z "$ZIP" 2>/dev/null | awk 'substr($0, 1, 1) == "l" { f = 1 } END { exit f ? 0 : 1 }'; then
    die "the zip contains a link"
  fi
  X="$TMPD/x"
  mkdir -- "$X" || die "could not create a temporary folder"
  unzip -q "$ZIP" -d "$X" </dev/null || die "could not unpack the zip"
  [ -z "$(find "$X" -type l 2>/dev/null | head -n 1)" ] || die "the zip contains a link"
  # the package may sit in one top folder ("Voice-call-0.2.0/...")
  if [ -f "$X/VERSION" ]; then
    PKG=$X
  else
    _one=$(ls -A "$X")
    if [ "$(printf '%s\n' "$_one" | wc -l | tr -d ' ')" = 1 ] && [ -n "$_one" ] && [ -d "$X/$_one" ] && [ -f "$X/$_one/VERSION" ]; then
      PKG="$X/$_one"
    else
      die "the zip holds no VERSION file - not a Voice-call package"
    fi
  fi
  _ki=$(version_key "$(cat "$PKG/VERSION")")
  _kt=$(version_key "$TAG")
  if [ "$_ki" = bad ] || [ "$_kt" = bad ] || [ "$_ki" != "$_kt" ]; then
    die "the release is $TAG but its VERSION file says $(tr -d '\r\n' < "$PKG/VERSION")"
  fi
  if occupied "$DEST"; then already_there "$DEST"; return 2; fi   # appeared while downloading
  CREATED=0
  if [ ! -d "$DEST" ]; then
    mkdir -p -- "$DEST" || die "could not create $DEST"
    CREATED=1
  fi
  if ! cp -R "$PKG"/. "$DEST"/; then
    # take back what was copied: the folder was new or empty before
    if [ "$CREATED" = 1 ]; then
      rm -rf -- "$DEST"
    else
      for _i in "$DEST"/* "$DEST"/.[!.]* "$DEST"/..?*; do
        if [ -e "$_i" ] || [ -L "$_i" ]; then rm -rf -- "$_i"; fi
      done
    fi
    die "could not copy the files into $DEST"
  fi
  cleanup
  say "unpacked into: $DEST"

  # 4. the normal installer, its questions on the terminal
  if [ "$NO_INSTALL" = 1 ]; then
    say "The installer was not started (VOICE_CALL_GET_NO_INSTALL is set). To install: sh \"$DEST/install.sh\""
    return 0
  fi
  printf '\n%s\n' "Starting the installer: sh \"$DEST/install.sh\""
  sh "$DEST/install.sh" </dev/tty
  RC=$?
  printf '\n'
  if [ "$RC" = 0 ]; then
    say "Voice-call lives in $DEST - keep the folder there. 'sh update.sh' in it updates, 'sh uninstall.sh' removes."
  else
    say "The installer stopped (exit code $RC). The files stay in $DEST; after fixing the problem, run: sh \"$DEST/install.sh\""
  fi
  return "$RC"
}

main "$@"; exit $?
