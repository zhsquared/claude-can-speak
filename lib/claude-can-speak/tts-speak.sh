#!/usr/bin/env bash
# claude-can-speak: Claude Code Stop hook that saves each finished reply under
# its chat and reads it while speech is on (`claude-can-speak on`), unless VS
# Code has another chat focused. `claude-can-speak new-reply` decides.
#
# Design contract:
#   - Non-blocking: synthesis + playback run in a detached background job so
#     the hook returns immediately and never delays the next turn.
#   - Fails silent: any error (no server, no player) exits 0 quietly.
#   - Absolute paths only; no reliance on the caller's PATH or cwd.
#
# Provided AS IS, no warranty. See the project README for the full disclaimer.
set -uo pipefail

# --- Resolve config -------------------------------------------------------
CCS_HOME="${CCS_HOME:-$HOME/.config/claude-can-speak}"
CCS_CONFIG="$CCS_HOME/config.env"
LOG="$CCS_HOME/claude-can-speak.log"

# shellcheck source=/dev/null
[ -f "$CCS_CONFIG" ] && . "$CCS_CONFIG"

mkdir -p "$CCS_HOME" 2>/dev/null || true

log() { printf '%s %s\n' "$(date -Is)" "$*" >>"$LOG" 2>/dev/null || true; }

# --- Tool availability ----------------------------------------------------
command -v pw-play >/dev/null 2>&1 || command -v pacat >/dev/null 2>&1 \
  || { log "no audio player (pw-play or pacat); silent"; exit 0; }

# --- Read the Stop hook payload ------------------------------------------
PAYLOAD="$(cat)"

# --- Extract the reply, its chat and its transcript ----------------------
field() {
  if command -v jq >/dev/null 2>&1; then
    printf '%s' "$PAYLOAD" | jq -r --arg k "$1" '.[$k] // empty' 2>/dev/null
  else
    printf '%s' "$PAYLOAD" | python3 -c \
      'import sys,json; print(json.load(sys.stdin).get(sys.argv[1]) or "")' "$1" \
      2>/dev/null
  fi
}
CHAT="$(field session_id)"
TRANSCRIPT="$(field transcript_path)"

# The turn is noted as handled before anything below can skip it, so the
# controls can tell a reply with nothing to read from a hook that never ran
# (claude-can-speak state, "stale").
case "$CHAT" in
  ''|*[!A-Za-z0-9_-]*) ;;
  *) mkdir -p "$CCS_HOME/chats/$CHAT" 2>/dev/null \
       && touch "$CCS_HOME/chats/$CHAT/heard" \
       && printf '%s\n' "$TRANSCRIPT" >"$CCS_HOME/chats/$CHAT/transcript" ;;
esac

TEXT="$(field last_assistant_message)"
[ -n "$TEXT" ] || { log "no last_assistant_message; silent"; exit 0; }

# --- Clean text for speech ------------------------------------------------
# Drop code blocks and tables, strip markdown, shorten URLs and paths, one
# sentence per line, a blank line between sections. Logic lives in clean.py
# beside this script.
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLEAN_PY="${CCS_CLEAN_PY:-$SELF_DIR/clean.py}"
[ -f "$CLEAN_PY" ] || { log "clean.py not found at $CLEAN_PY; silent"; exit 0; }
CLEAN="$(printf '%s' "$TEXT" | python3 "$CLEAN_PY" 2>>"$LOG")"
[ -n "$CLEAN" ] || { log "empty after cleaning; silent"; exit 0; }

# --- Save, and read if this chat may speak -------------------------------
# The CLI owns playback: `new-reply` saves the reply under its chat and, when
# it should be read, starts a detached worker, so the hook returns at once.
printf '%s\n' "$CLEAN" \
  | "$SELF_DIR/../../bin/claude-can-speak" new-reply "${CHAT:-default}" \
      "$TRANSCRIPT" >/dev/null 2>>"$LOG"
exit 0
