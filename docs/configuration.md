# Configuration

## config.env

`~/.config/claude-can-speak/config.env` holds `KEY="value"` lines, read by the CLI and the Stop hook. `claude-can-speak voice <name>` writes `VOICE` and `claude-can-speak speed <x>` writes `SPEED`; edit the file for `CCS_URL`.

| Key | Default | Meaning |
|---|---|---|
| `VOICE` | `af_heart` | The voice, which picks the engine: a `supertonic_` voice runs on Supertonic, any other on Kokoro |
| `SPEED` | `1.0` | Speaking speed; `1.2` is 20 percent faster |
| `CCS_URL` | `http://127.0.0.1:8880` | Speech server address |
| `CCS_SHERPA_PYTHON` | `~/.local/opt/sherpa-onnx-2.0.3/bin/python` | The Python that has sherpa-onnx, for Supertonic's voices |
| `CCS_SHERPA_MODEL` | `~/.local/opt/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11` | The Supertonic model folder |
| `CCS_SHERPA_VOICES` | `F5,F1` | The Supertonic voices offered, from `F1` to `F5` and `M1` to `M5`; the first is the server's default, and each is named `supertonic_f5` and so on |

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `CCS_HOME` | `~/.config/claude-can-speak` | Folder for `config.env` and the files below |
| `CCS_URL` | `http://127.0.0.1:8880` | Speech server address; `config.env` overrides it |
| `CCS_CONTAINER` | `kokoro` | Container name for `start`, `stop-server` and `status` |
| `CCS_IMAGE` | `ghcr.io/remsky/kokoro-fastapi-cpu:v0.10.0` | Image for `start` |

## Files

All in `~/.config/claude-can-speak`:

- `firehose.enabled`: present means speech is on.
- `chats/<session id>/`: each chat's last reply (`reply.txt`, one sentence per line, a blank line between sections), its place (`position`), its transcript path (`transcript`), its title, `timing` (the sentence playing: when it started, and its audio length in bytes, for the Herdr Reading pane), and `heard`, touched each time the chat's hook runs, which tells a hook that didn't run apart from a reply with nothing to read ([Usage](usage.md), "Replies not arriving").
- `speaking.pid` and `speaking.chat`: the process group of the reply being read, and its chat.
- `focus`: the chat focused in VS Code, and the extension's pid.
- `last-chat`: the chat you last sent a message in.
- `mpris.pid`: the media keys player, while it runs.
- `server.pid`: the Supertonic server, while it runs.
- `kokoro-voices.json`: Kokoro's voice list, saved while its server runs, so `voices` lists Kokoro's voices while Supertonic runs.
- `playback.lock`: held while a playback command runs.

Saved audio is in `~/.cache/claude-can-speak/<session id>/` (`$XDG_CACHE_HOME` if set), for the 10 chats played most recently. Deleting it is safe; it is made again when a reply plays.
- `claude-can-speak.log`: why a reply was silent (speech off, server down, nothing left after cleaning) and any synthesis errors.
