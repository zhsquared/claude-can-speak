#!/usr/bin/env python3
"""Speak each line of stdin through Kokoro-FastAPI, writing raw audio to stdout.

Usage: stream.py <server url> <voice> <speed> [<start> <position file> [<audio dir>]]

The audio is signed 16-bit mono at 24 kHz, the server's `pcm` format. Each line
is one request, so the first sound waits for one sentence, not the whole reply.
Blank lines are skipped. With a position file, speech starts at sentence
<start> (counted from 0, blank lines not counted) and the file holds the number
of the sentence being written. With an audio dir, each sentence's audio is
saved there once fetched whole, and played from there the next time. Fetching
stays about a minute ahead of the sound, and the audio dir keeps its newest
100 MB, so a long text fills neither memory nor the disk.
"""
import fcntl
import hashlib
import json
import os
import queue
import sys
import threading
import urllib.request

# A second of audio is 48,000 bytes: 24 kHz, 16-bit, mono.
AHEAD_MAX = 60 * 48000
SAVED_MAX = 100 << 20


class Held:
    """Counts the audio fetched and not yet written to the player."""

    def __init__(self):
        self.size = 0
        self.changed = threading.Condition()

    def add(self, n):
        """Waits until less than AHEAD_MAX is held, then counts n more bytes."""
        with self.changed:
            self.changed.wait_for(lambda: self.size < AHEAD_MAX)
            self.size += n

    def remove(self, n):
        with self.changed:
            self.size -= n
            self.changed.notify()


def trim_saved(audio_dir):
    """Deletes the oldest saved sentences while the dir holds over SAVED_MAX."""
    files = []
    for entry in os.scandir(audio_dir):
        if entry.name.endswith(".pcm"):
            stat = entry.stat()
            files.append((stat.st_mtime, stat.st_size, entry.path))
    total = sum(size for _, size, _ in files)
    for _, size, path in sorted(files):
        if total <= SAVED_MAX:
            break
        os.remove(path)
        total -= size


def saved_path(audio_dir, voice, speed, line):
    """Where a sentence's audio is kept: one file per text, voice and speed."""
    key = hashlib.sha1(f"{voice}\n{speed}\n{line}".encode()).hexdigest()[:20]
    return os.path.join(audio_dir, key + ".pcm")


def fetch_one(url, voice, speed, line, put, path):
    """Requests one sentence, passing its audio on and, with a path, saving it."""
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
    # A sentence cut short (a pause kills this process) must not be saved,
    # so it is written aside and renamed only once complete.
    tmp = f"{path}.{os.getpid()}.tmp" if path else None
    out = open(tmp, "wb") if tmp else None
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            while chunk := r.read1(1 << 16):
                put(chunk)
                if out:
                    out.write(chunk)
        if out:
            out.close()
            os.replace(tmp, path)
    finally:
        if out and not out.closed:
            out.close()
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def fetch(url, voice, speed, lines, start, chunks, held, audio_dir):
    def put(i, chunk):
        held.add(len(chunk))
        chunks.put((i, chunk))

    try:
        for i in range(start, len(lines)):
            path = saved_path(audio_dir, voice, speed, lines[i]) if audio_dir else None
            try:
                if path and os.path.exists(path):
                    with open(path, "rb") as f:
                        while chunk := f.read(1 << 16):
                            put(i, chunk)
                else:
                    fetch_one(url, voice, speed, lines[i],
                              lambda chunk, i=i: put(i, chunk), path)
                    if path:
                        trim_saved(audio_dir)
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
    audio_dir = sys.argv[6] if len(sys.argv) > 6 else None
    if audio_dir:
        os.makedirs(audio_dir, exist_ok=True)
        # A stopped run leaves its unfinished sentence behind; one run at a
        # time reads a chat, so any left now is garbage.
        for name in os.listdir(audio_dir):
            if name.endswith(".tmp"):
                os.remove(os.path.join(audio_dir, name))
    lines = [line for line in sys.stdin.read().splitlines() if line.strip()]
    out = sys.stdout.buffer
    # A 4 KiB pipe holds under 0.1 s of audio, so the sentence being written is
    # the one being heard. Not a pipe (a file, a terminal): nothing to shrink.
    try:
        fcntl.fcntl(out.fileno(), fcntl.F_SETPIPE_SZ, 4096)
    except OSError:
        pass
    chunks = queue.Queue()
    held = Held()
    # Fetching runs ahead in its own thread: the pipe to the player blocks each
    # write until the audio plays, so fetching from this loop would hold back
    # the next request.
    threading.Thread(target=fetch,
                     args=(url, voice, speed, lines, start, chunks, held, audio_dir),
                     daemon=True).start()
    current = None
    while (item := chunks.get()) is not None:
        i, chunk = item
        if position and i != current:
            record(position, i)
            current = i
        out.write(chunk)
        out.flush()
        held.remove(len(chunk))


if __name__ == "__main__":
    main()
