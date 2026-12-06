# Configuration

## config.env

`~/.config/claude-can-speak/config.env` holds `KEY="value"` lines, read by the CLI and the Stop hook. `claude-can-speak voice <name>` writes `VOICE` and `claude-can-speak speed <x>` writes `SPEED`; edit the file for `CCS_URL`.

| Key | Default | Meaning |
|---|---|---|
| `VOICE` | `af_heart` | Kokoro voice |
| `SPEED` | `1.0` | Speaking speed; `1.2` is 20 percent faster |
| `CCS_URL` | `http://127.0.0.1:8880` | Speech server address |

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `CCS_HOME` | `~/.config/claude-can-speak` | Folder for `config.env` and the files below |
| `CCS_URL` | `http://127.0.0.1:8880` | Speech server address; `config.env` overrides it |
| `CCS_CONTAINER` | `kokoro` | Container name for `start`, `stop-container` and `status` |
| `CCS_IMAGE` | `ghcr.io/remsky/kokoro-fastapi-cpu:v0.10.0` | Image for `start` |

## Files

All in `~/.config/claude-can-speak`:

- `firehose.enabled`: present means speech is on.
- `chats/<session id>/`: each chat's last reply (`reply.txt`, one sentence per line, a blank line between sections), its place (`position`), its transcript path and its title.
- `speaking.pid` and `speaking.chat`: the process group of the reply being read, and its chat.
- `focus`: the chat focused in VS Code, and the extension's pid.
- `last-chat`: the chat you last sent a message in.
- `mpris.pid`: the media keys player, while it runs.
- `playback.lock`: held while a playback command runs.

Saved audio is in `~/.cache/claude-can-speak/<session id>/` (`$XDG_CACHE_HOME` if set), for the 10 chats played most recently. Deleting it is safe; it is made again when a reply plays.
- `claude-can-speak.log`: why a reply was silent (speech off, server down, nothing left after cleaning) and any synthesis errors.
