#!/usr/bin/env python3
"""Speak each line of stdin through Kokoro-FastAPI, writing raw audio to stdout.

Usage: stream.py <server url> <voice> <speed>

The audio is signed 16-bit mono at 24 kHz, the server's `pcm` format. Each line
is one request, so the first sound waits for one sentence, not the whole reply.
"""
import json
import queue
import sys
import threading
import urllib.request


def fetch(url, voice, speed, lines, chunks):
    try:
        for line in lines:
            body = json.dumps({
                "model": "kokoro",
                "input": line,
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
                        chunks.put(chunk)
            except OSError as e:
                print(f"stream.py: skipped {line[:60]!r}: {e}", file=sys.stderr)
    finally:
        chunks.put(None)


def main():
    url, voice, speed = sys.argv[1], sys.argv[2], float(sys.argv[3])
    lines = [line for line in sys.stdin.read().splitlines() if line.strip()]
    chunks = queue.Queue()
    # Fetching runs ahead in its own thread: the pipe to the player holds about
    # 1 s of audio, so fetching from this loop would hold back the next request.
    threading.Thread(target=fetch, args=(url, voice, speed, lines, chunks),
                     daemon=True).start()
    out = sys.stdout.buffer
    while (chunk := chunks.get()) is not None:
        out.write(chunk)
        out.flush()


if __name__ == "__main__":
    main()
