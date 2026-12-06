#!/usr/bin/env bash
# claude-can-speak: Claude Code Stop hook that speaks each finished reply.
#
# Speaks only while the firehose flag is on (`claude-can-speak on`).
#
# Design contract:
#   - Non-blocking: synthesis + playback run in a detached background job so
#     the hook returns immediately and never delays the next turn.
#   - Fails silent: any error (no server, no player, gate off) exits 0 quietly.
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
command -v pw-play >/dev/null 2>&1 || { log "no pw-play; silent"; exit 0; }

# --- Read the Stop hook payload ------------------------------------------
PAYLOAD="$(cat)"

# --- Gate: only speak when the firehose is explicitly ON ------------------
# claude-can-speak owns its own on/off state, decoupled from Claude Code's
# /voice (which is speech-IN dictation and is not reliably readable here).
# Default is OFF: the state file exists only when the user ran
# `claude-can-speak on`. This guarantees a real, predictable off-switch.
ENABLED_FLAG="${CCS_ENABLED_FLAG:-$CCS_HOME/firehose.enabled}"
[ -f "$ENABLED_FLAG" ] || { log "firehose off; silent"; exit 0; }

# --- Extract the reply text ----------------------------------------------
extract_text() {
  if command -v jq >/dev/null 2>&1; then
    printf '%s' "$PAYLOAD" | jq -r '.last_assistant_message // empty' 2>/dev/null
  else
    # Minimal fallback: pull last_assistant_message with python if present.
    printf '%s' "$PAYLOAD" | python3 -c \
      'import sys,json; print(json.load(sys.stdin).get("last_assistant_message",""))' \
      2>/dev/null
  fi
}
TEXT="$(extract_text)"
[ -n "$TEXT" ] || { log "no last_assistant_message; silent"; exit 0; }

# --- Clean text for speech ------------------------------------------------
# Drop code blocks and tables, strip markdown, shorten URLs and paths, one
# sentence per line. Logic lives in clean.py beside this script.
SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLEAN_PY="${CCS_CLEAN_PY:-$SELF_DIR/clean.py}"
[ -f "$CLEAN_PY" ] || { log "clean.py not found at $CLEAN_PY; silent"; exit 0; }
CLEAN="$(printf '%s' "$TEXT" | python3 "$CLEAN_PY" 2>>"$LOG")"
[ -n "$CLEAN" ] || { log "empty after cleaning; silent"; exit 0; }

# --- Speak (detached worker) ----------------------------------------------
# The CLI owns playback: `replay` stops the reply still being read and starts
# a detached worker on this one, so the hook returns at once.
printf '%s\n' "$CLEAN" >"$CCS_HOME/reply.txt"
"$SELF_DIR/../../bin/claude-can-speak" replay >/dev/null 2>>"$LOG"
exit 0
