#!/usr/bin/env bash
# claude-can-speak: UserPromptSubmit hook. When you send your next message,
# stop whatever the previous reply was still speaking. This makes "just start
# typing" the natural interrupt: the moment you move on, the voice goes quiet.
#
# Fails silent, returns immediately.
set -uo pipefail

PAYLOAD="$(cat)"
CHAT="$(printf '%s' "$PAYLOAD" | python3 -c '
import json, sys
print(json.load(sys.stdin).get("session_id") or "")' 2>/dev/null)"
CLI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../../bin/claude-can-speak"
# `typed` also makes this chat the focused one while VS Code is open.
if [ -n "$CHAT" ]; then
  "$CLI" typed "$CHAT" >/dev/null 2>&1 || true
else
  "$CLI" stop >/dev/null 2>&1 || true
fi
exit 0
