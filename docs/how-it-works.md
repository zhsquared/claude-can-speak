# How it works

## From reply to sound

1. Claude Code finishes a reply and runs the plugin's Stop hook, `lib/claude-can-speak/tts-speak.sh`, with the reply in `last_assistant_message`.
2. The hook exits at once unless speech is on (`~/.config/claude-can-speak/firehose.enabled` exists).
3. `clean.py` turns the markdown into plain sentences, one per line, with a blank line between sections (see [What gets read](usage.md#what-gets-read)). A section is a paragraph or a list; a heading belongs to the text under it.
4. The hook saves the sentences to `~/.config/claude-can-speak/reply.txt` and runs `claude-can-speak replay`, which stops any reply still playing, starts `speak-worker.sh` detached with `setsid`, and returns, so Claude Code never waits on speech.
5. The worker checks the server's `/health`, then pipes the sentences through `stream.py` into `pw-play`. `stream.py` sends one request per sentence to Kokoro-FastAPI (`/v1/audio/speech`, streamed 24 kHz 16-bit PCM) and fetches the next sentences while the current one plays.
6. When you send a message, the UserPromptSubmit hook, `interrupt.sh`, runs `claude-can-speak stop`.

## Playback state

The CLI owns playback, and the hooks call it. The state is three files in `~/.config/claude-can-speak/`:

- `reply.txt`: the last reply's sentences.
- `speaking.pid`: the worker's pid, which is also its process group, so `pause` and `stop` end the worker, `stream.py` and `pw-play` together. The CLI records it as soon as the worker starts.
- `position`: the number of the sentence being read, counted from 0. `stream.py` writes it as it starts each sentence, and shrinks its pipe to `pw-play` to 4 KiB, so the number trails the sound by under 0.1 s.

Playing means the recorded worker is alive; paused means `position` is kept with no worker; stopped means neither. `pause` keeps `position`, `stop` deletes it, and the worker deletes it when it reads to the end. Playback commands hold a lock on `playback.lock`, so two clicks at once can't start two workers.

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
