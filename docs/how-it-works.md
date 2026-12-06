# How it works

## From reply to sound

1. Claude Code finishes a reply and runs the plugin's Stop hook, `lib/claude-can-speak/tts-speak.sh`, with the reply in `last_assistant_message`.
2. The hook exits at once unless speech is on (`~/.config/claude-can-speak/firehose.enabled` exists).
3. `clean.py` turns the markdown into plain sentences, one per line (see [What gets read](usage.md#what-gets-read)).
4. The hook stops any reply still playing, starts `speak-worker.sh` detached with `setsid`, and returns, so Claude Code never waits on speech.
5. The worker checks the server's `/health`, then pipes the sentences through `stream.py` into `pw-play`. `stream.py` sends one request per sentence to Kokoro-FastAPI (`/v1/audio/speech`, streamed 24 kHz 16-bit PCM) and fetches the next sentences while the current one plays.
6. When you send a message, the UserPromptSubmit hook, `interrupt.sh`, kills the worker's process group: the worker, `stream.py` and `pw-play`.

The worker records its process group in `~/.config/claude-can-speak/speaking.pid` before synthesis starts, so the interrupt and `claude-can-speak stop` work at any point.

On an Intel i5-1335U laptop CPU, plugged in, the first sound comes about 1 s after the reply, and synthesis runs about twice as fast as playback, so there are no gaps.

## Speech server

Kokoro-FastAPI, image `ghcr.io/remsky/kokoro-fastapi-cpu:v0.10.0`, runs as the container `kokoro` on `127.0.0.1:8880` only, with `--restart unless-stopped`. It keeps the Kokoro-82M model loaded and uses about 1.5 GB of RAM.

## Plugin layout

- `.claude-plugin/plugin.json`: the plugin, `read-aloud`.
- `.claude-plugin/marketplace.json`: the marketplace, `zhsquared`, listing this folder.
- `hooks/hooks.json`: the Stop and UserPromptSubmit hooks.
- `commands/ccs.md`: the `/read-aloud:ccs` command.
- `bin/claude-can-speak`: the CLI, on the `PATH` of Claude's Bash tool while the plugin is enabled.
- `lib/claude-can-speak/`: the hooks, the worker, `clean.py` and `stream.py`.

Because the marketplace is a local folder, Claude Code reads the plugin straight from the clone. Edits take effect at the next session start or after `/reload-plugins`.
