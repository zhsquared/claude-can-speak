#!/usr/bin/env python3
"""Serve Supertonic 3 through sherpa-onnx, answering as Kokoro-FastAPI does.

Usage: sherpa_server.py <model dir> [--port 8880] [--threads 2] [--steps 5]
                        [--voices F5,F1]

For devices without Docker, such as Ubuntu in Termux on Android. It answers
the three requests claude-can-speak makes: GET /health, GET /v1/audio/voices
and POST /v1/audio/speech with response_format "pcm", which returns signed
16-bit mono audio at 24 kHz, Kokoro-FastAPI's format. The voices are
Supertone's names, offered as supertonic_f5 and so on; the first is the
default. It listens on 127.0.0.1 only, and /health answers once the model is
loaded.
"""
import argparse
import json
import math
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import sherpa_onnx

# sherpa-onnx packs the voice files sorted by name, so a voice's speaker
# number is its place in this list.
NAMES = ["F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5"]
RATE = 24000


def resampler(src, dst, half=16):
    """Returns a function taking float samples from src Hz to dst Hz.

    Each output sample is a Hann-windowed sinc over 2 * half input samples,
    with the cutoff just under the lower Nyquist frequency, so nothing above
    it folds back into the speech.
    """
    g = math.gcd(src, dst)
    up, down = dst // g, src // g
    cutoff = 0.45 * min(1, up / down)
    k = np.arange(-half + 1, half + 1)
    # One row of weights per fractional position (phase) of an output sample.
    d = np.arange(up)[:, None] / up - k[None, :]
    table = 2 * cutoff * np.sinc(2 * cutoff * d) * (0.5 + 0.5 * np.cos(np.pi * d / half))
    table = (table / table.sum(axis=1, keepdims=True)).astype(np.float32)

    def resample(x):
        x = np.pad(np.asarray(x, dtype=np.float32), half)
        n = (len(x) - 2 * half) * up // down
        pos = np.arange(n, dtype=np.int64) * down
        base, phase = pos // up, pos % up
        out = np.empty(n, dtype=np.float32)
        for s in range(0, n, 8192):
            idx = base[s:s + 8192, None] + k[None, :] + half
            out[s:s + 8192] = (x[idx] * table[phase[s:s + 8192]]).sum(axis=1)
        return out

    return resample


def load(model_dir, threads):
    d = model_dir.rstrip("/")
    model = sherpa_onnx.OfflineTtsModelConfig(
        supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(
            duration_predictor=f"{d}/duration_predictor.int8.onnx",
            text_encoder=f"{d}/text_encoder.int8.onnx",
            vector_estimator=f"{d}/vector_estimator.int8.onnx",
            vocoder=f"{d}/vocoder.int8.onnx",
            tts_json=f"{d}/tts.json",
            unicode_indexer=f"{d}/unicode_indexer.bin",
            voice_style=f"{d}/voice.bin"),
        num_threads=threads, provider="cpu")
    return sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=model, max_num_sentences=1))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"status": "healthy"})
        elif self.path == "/v1/audio/voices":
            self.reply(200, {"voices": [{"id": v} for v in self.server.voices]})
        else:
            self.reply(404, {"detail": "not found"})

    def do_POST(self):
        if self.path != "/v1/audio/speech":
            return self.reply(404, {"detail": "not found"})
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            text = str(req.get("input", ""))
            voice = req.get("voice") or next(iter(self.server.voices))
            speed = float(req.get("speed", 1.0))
        except (ValueError, TypeError, AttributeError):
            return self.reply(400, {"detail": "the body must be JSON with input, voice and speed"})
        if req.get("response_format", "pcm") != "pcm":
            return self.reply(400, {"detail": "only response_format pcm is served"})
        if voice not in self.server.voices:
            return self.reply(400, {"detail": f"unknown voice {voice!r}"})
        if not text.strip():
            return self.reply(200, b"", "audio/pcm")
        gen = sherpa_onnx.GenerationConfig()
        gen.sid = self.server.voices[voice]
        gen.speed = speed
        gen.num_steps = self.server.steps
        gen.extra["lang"] = "en"
        # One synthesis at a time: requests come one sentence after another,
        # and parallel ones would only share the same cores.
        with self.server.lock:
            audio = self.server.tts.generate(text, gen)
        samples = self.server.resample(audio.samples) if len(audio.samples) else np.zeros(0)
        pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()
        self.reply(200, pcm, "audio/pcm")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("model_dir")
    p.add_argument("--port", type=int, default=8880)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--steps", type=int, default=5)
    p.add_argument("--voices", default="F5,F1")
    args = p.parse_args()
    voices = {}
    for name in args.voices.upper().split(","):
        if name not in NAMES:
            sys.exit(f"sherpa_server.py: unknown voice {name}; pick from {','.join(NAMES)}")
        voices[f"supertonic_{name.lower()}"] = NAMES.index(name)

    tts = load(args.model_dir, args.threads)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.daemon_threads = True
    server.tts, server.voices, server.steps = tts, voices, args.steps
    server.resample = resampler(tts.sample_rate, RATE)
    server.lock = threading.Lock()
    print(f"sherpa_server.py: {len(voices)} voices at 127.0.0.1:{args.port}", file=sys.stderr)
    server.serve_forever()


if __name__ == "__main__":
    main()
