#!/usr/bin/env bash
# claude-can-speak: UserPromptSubmit hook. When you send your next message,
# stop whatever the previous reply was still speaking. This makes "just start
# typing" the natural interrupt: the moment you move on, the voice goes quiet.
#
# Fails silent, returns immediately.
set -uo pipefail

# Drain stdin (the hook payload) so the caller's pipe never blocks.
cat >/dev/null 2>&1 || true

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$SELF_DIR/../../bin/claude-can-speak" stop >/dev/null 2>&1 || true
exit 0
