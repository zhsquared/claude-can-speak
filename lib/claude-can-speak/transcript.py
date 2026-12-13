#!/usr/bin/env python3
"""Reads a Claude Code transcript (JSONL, on stdin) for claude-can-speak.

  transcript.py last          the newest finished reply's text
  transcript.py stale EPOCH   "yes" when a turn ended more than 10 s after EPOCH
                              (Unix seconds), else "no"; after "yes", the last
                              hook error Claude Code logged since, if any

A message is written as one entry per content block, all with its id; a turn's
last message has stop_reason "end_turn". The input may be a file's end, so a
first line cut short (or any line that isn't JSON) is skipped.
"""
import json
import sys
from datetime import datetime

SLACK = 10


def entries():
    for line in sys.stdin:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            yield entry


def seconds(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return 0.0


def finished(entry):
    message = entry.get("message") or {}
    return entry.get("type") == "assistant" and message.get("stop_reason") == "end_turn"


def last():
    message_id, texts = None, []
    for entry in entries():
        if not finished(entry):
            continue
        message = entry["message"]
        if message.get("id") != message_id:
            message_id, texts = message.get("id"), []
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "text" and block.get("text"):
                texts.append(block["text"])
    print("\n\n".join(texts))


def stale(since):
    ended, error = 0.0, ""
    for entry in entries():
        when = seconds(entry.get("timestamp"))
        if finished(entry):
            ended = max(ended, when)
        elif when > since:
            if entry.get("type") == "system" and entry.get("hookErrors"):
                error = str(entry["hookErrors"][0])
            attachment = entry.get("attachment") or {}
            if attachment.get("type") == "hook_non_blocking_error" and attachment.get("stderr"):
                error = str(attachment["stderr"])
    if ended > since + SLACK:
        print("yes")
        if error:
            print(" ".join(error.split())[:300])
    else:
        print("no")


if __name__ == "__main__":
    if sys.argv[1:2] == ["last"]:
        last()
    elif sys.argv[1:2] == ["stale"] and len(sys.argv) == 3:
        stale(float(sys.argv[2]))
    else:
        sys.exit(__doc__)
