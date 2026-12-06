#!/usr/bin/env bash
# claude-can-speak speak worker: reads $REPLY aloud from sentence $1
# (counted from 0), keeps the sentence being read in $POSFILE, and saves each
# sentence's audio in $AUDIO_DIR for the next play.
# `claude-can-speak` starts it detached with setsid and records its pid, which
# is also its process-group id, so pause and stop end the whole group
# (synthesis and player) with `kill -TERM -$pid`. Config arrives through the
# environment.
set -uo pipefail

: "${CCS_HOME:=$HOME/.config/claude-can-speak}"
: "${LOG:=$CCS_HOME/claude-can-speak.log}"
: "${PIDFILE:=$CCS_HOME/speaking.pid}"
: "${REPLY:?}" "${POSFILE:?}" "${AUDIO_DIR:?}"
: "${CCS_URL:=http://127.0.0.1:8880}"
: "${VOICE:=af_heart}"
: "${SPEED:=1.0}"
START="${1:-0}"

log() { printf '%s %s\n' "$(date -Is)" "$*" >>"$LOG" 2>/dev/null || true; }

# Removes the pidfile (and any files named) only while it names this worker:
# a newer worker may have replaced it.
release() {
  [ "$(cat "$PIDFILE" 2>/dev/null)" = "$$" ] && rm -f "$PIDFILE" "$@" 2>/dev/null
}
# Signalled by pause or stop: the position stays for resume.
trap 'release; exit 0' TERM INT

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! curl -sf --max-time 2 "$CCS_URL/health" >/dev/null 2>&1; then
  log "server not reachable at $CCS_URL; silent"
  release
  exit 0
fi

python3 "$SELF_DIR/stream.py" "$CCS_URL" "$VOICE" "$SPEED" "$START" "$POSFILE" "$AUDIO_DIR" \
    <"$REPLY" 2>>"$LOG" \
  | pw-play --rate 24000 --channels 1 --format s16 - >/dev/null 2>&1 \
  || log "speech failed (voice=$VOICE, server=$CCS_URL)"

# Read to the end: the next play starts from the top.
release "$POSFILE"
exit 0
