#!/usr/bin/env bash
# claude-can-speak speak worker. Launched detached (setsid) by tts-speak.sh as
# a new session leader, so $$ is this worker's process-group id. It records that
# pid IMMEDIATELY - before the multi-second synthesis - so an interrupt issued
# at any point (during synth or during playback) kills the whole group via
# `kill -TERM -$pid`. Cleaned text arrives on stdin; config via the environment.
set -uo pipefail

: "${CCS_HOME:=$HOME/.config/claude-can-speak}"
: "${LOG:=$CCS_HOME/claude-can-speak.log}"
: "${PIDFILE:=$CCS_HOME/speaking.pid}"
: "${CCS_URL:=http://127.0.0.1:8880}"
: "${VOICE:=af_heart}"
: "${SPEED:=1.0}"

log() { printf '%s %s\n' "$(date -Is)" "$*" >>"$LOG" 2>/dev/null || true; }

# Record our group id up front so we are interruptible during synthesis.
printf '%s' "$$" >"$PIDFILE" 2>/dev/null || true
# If we are signalled, drop the pidfile on the way out.
trap 'rm -f "$PIDFILE" 2>/dev/null; exit 0' TERM INT

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

CLEAN="$(cat)"
[ -n "$CLEAN" ] || { rm -f "$PIDFILE" 2>/dev/null; exit 0; }

if ! curl -sf --max-time 2 "$CCS_URL/health" >/dev/null 2>&1; then
  log "server not reachable at $CCS_URL; silent"
  rm -f "$PIDFILE" 2>/dev/null
  exit 0
fi

printf '%s\n' "$CLEAN" \
  | python3 "$SELF_DIR/stream.py" "$CCS_URL" "$VOICE" "$SPEED" 2>>"$LOG" \
  | pw-play --rate 24000 --channels 1 --format s16 - >/dev/null 2>&1 \
  || log "speech failed (voice=$VOICE, server=$CCS_URL)"

# Clear the pidfile only if it still points at us (a newer reply may have
# replaced it while we were speaking).
[ "$(cat "$PIDFILE" 2>/dev/null)" = "$$" ] && rm -f "$PIDFILE" 2>/dev/null
exit 0
