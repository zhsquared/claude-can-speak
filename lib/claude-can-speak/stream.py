#!/usr/bin/env python3
"""Speak each line of stdin through Kokoro-FastAPI, writing raw audio to stdout.

Usage: stream.py <server url> <voice> <speed> [<start> <position file>]

The audio is signed 16-bit mono at 24 kHz, the server's `pcm` format. Each line
is one request, so the first sound waits for one sentence, not the whole reply.
Blank lines are skipped. With a position file, speech starts at sentence
<start> (counted from 0, blank lines not counted) and the file holds the number
of the sentence being written.
"""
import fcntl
import json
import os
import queue
import sys
import threading
import urllib.request


def fetch(url, voice, speed, lines, start, chunks):
    try:
        for i in range(start, len(lines)):
            body = json.dumps({
                "model": "kokoro",
                "input": lines[i],
                "voice": voice,
                "speed": speed,
                "response_format": "pcm",
                "stream": True,
            }).encode()
            req = urllib.request.Request(
                url + "/v1/audio/speech", data=body,
                headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    while chunk := r.read1(1 << 16):
                        chunks.put((i, chunk))
            except OSError as e:
                print(f"stream.py: skipped {lines[i][:60]!r}: {e}", file=sys.stderr)
    finally:
        chunks.put(None)


def record(path, i):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(str(i))
    os.replace(tmp, path)


def main():
    url, voice, speed = sys.argv[1], sys.argv[2], float(sys.argv[3])
    start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    position = sys.argv[5] if len(sys.argv) > 5 else None
    lines = [line for line in sys.stdin.read().splitlines() if line.strip()]
    out = sys.stdout.buffer
    # A 4 KiB pipe holds under 0.1 s of audio, so the sentence being written is
    # the one being heard. Not a pipe (a file, a terminal): nothing to shrink.
    try:
        fcntl.fcntl(out.fileno(), fcntl.F_SETPIPE_SZ, 4096)
    except OSError:
        pass
    chunks = queue.Queue()
    # Fetching runs ahead in its own thread: the pipe to the player blocks each
    # write until the audio plays, so fetching from this loop would hold back
    # the next request.
    threading.Thread(target=fetch, args=(url, voice, speed, lines, start, chunks),
                     daemon=True).start()
    current = None
    while (item := chunks.get()) is not None:
        i, chunk = item
        if position and i != current:
            record(position, i)
            current = i
        out.write(chunk)
        out.flush()


if __name__ == "__main__":
    main()
