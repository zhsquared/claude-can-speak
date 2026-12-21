# How it works

## From reply to sound

1. Claude Code finishes a reply and runs the plugin's Stop hook, `lib/claude-can-speak/tts-speak.sh`, with the reply in `last_assistant_message`.
2. `clean.py` turns the markdown into plain sentences, one per line, with a blank line between sections (see [What gets read](usage.md#what-gets-read)). A section is a paragraph or a list; a heading belongs to the text under it.
3. The hook runs `claude-can-speak new-reply` with the chat's session id and transcript path. It saves the sentences under the chat, then, if speech is on (`~/.config/claude-can-speak/firehose.enabled` exists) and no other chat is focused in VS Code, stops any reply still playing, starts `speak-worker.sh` detached with `setsid`, and returns, so Claude Code never waits on speech.
4. The worker checks the server's `/health`, then pipes the sentences through `stream.py` into `play-pcm.sh`, which plays with `pw-play` (PipeWire), or with `pacat` (PulseAudio) where there is no `pw-play`, as in Termux on Android. `stream.py` sends one request per sentence to Kokoro-FastAPI (`/v1/audio/speech`, streamed 24 kHz 16-bit PCM) and fetches the next sentences while the current one plays.
5. When you send a message, the UserPromptSubmit hook, `interrupt.sh`, runs `claude-can-speak typed` with the chat's session id: the voice stops, and while VS Code is open that chat becomes the focused one.

## Reading a file

`claude-can-speak read <file>` runs `clean.py` on the file, saves the sentences in `chats/file-<hash of the file's path>/` with the file's name as `title`, moves the focus to that folder and starts the worker, as for a reply. While that worker runs, `new-reply` saves replies without reading them, and `typed` and `focus` leave the voice and the focus as they are.

A PDF goes through `pdf.py` instead of `clean.py`. `pdftotext` gives the text; `pdf.py` joins wrapped lines into paragraphs, drops page numbers, headers, footers and stray short lines, and writes `pages`: the first sentence of each page, which `read --page` and `page` start from. `stamp` holds the PDF's size and date, so the text is made again only when the file changes.

## Playback state

The CLI owns playback, and the hooks and the VS Code extension call it. The state is in `~/.config/claude-can-speak/`:

- `chats/<session id>/`: one folder per chat, removed after 30 days without a reply. A file read aloud has a folder of the same kind, `chats/file-<hash>/`, with `reply.txt`, `position` and `title`.
  - `reply.txt`: the chat's last reply.
  - `position`: the number of the sentence being read or paused at, counted from 0. `stream.py` writes it as it starts each sentence, and shrinks its pipe to the player to 4 KiB, so with `pw-play` the number trails the sound by under 0.1 s.
  - `transcript`: the path of the chat's transcript, where its title is read from.
  - `title`: the chat's title, cached until the transcript changes.
- `speaking.pid`: the worker's pid, which is also its process group, so `pause` and `stop` end the worker, `stream.py` and the player together. The CLI records it as soon as the worker starts.
- `speaking.chat`: the chat being read.
- `focus`: the chat focused in VS Code, and the pid of the extension that wrote it. It counts only while that process runs.
- `last-chat`: the chat you last sent a message in.
- `mpris.pid`: the media keys player, while it runs.

## Saved audio

`stream.py` saves each sentence's audio once it has arrived whole, in `~/.cache/claude-can-speak/<session id>/`, one file per sentence text, voice and speed. The next time that sentence plays (replay, resume, back, a section), it comes from disk and starts in about 0.05 s instead of about 1 s. Audio is made only while a reply is being read: `stream.py` fetches ahead, about twice as fast as the reply is read, until about a minute of audio is waiting, so a jump within that minute is instant. A sentence cut short by a pause isn't saved. A chat's new reply deletes its old audio, only the 10 chats played most recently keep theirs, and each of those keeps its newest 100 MB (about 35 minutes), which matters for a long file.

Playing means the recorded worker is alive; paused means a chat keeps `position` with no worker; stopped means neither. `pause` keeps `position`, `stop` deletes it, and the worker deletes it when it reads to the end. Playback commands hold a lock on `playback.lock`, so two clicks at once can't start two workers.

## Which chat is focused

The VS Code extension runs `claude-can-speak focus "<tab label>" <pid>` when a Claude tab gets focus. A tab shows its chat's title, cut to 24 characters and "…" when longer. The title is the chat's last rename (`custom-title` in the transcript), else the last title Claude Code generated (`ai-title`). When two chats share the label, or none matches (a new chat is labeled "Claude Code"; a chat in the sidebar or a terminal has no tab), the chat you last sent a message in is used.

On an Intel i5-1335U laptop CPU, plugged in, the first sound comes about 1 s after the reply, and synthesis runs about twice as fast as playback, so there are no gaps.

## Speech server

Kokoro-FastAPI, image `ghcr.io/remsky/kokoro-fastapi-cpu:v0.10.0`, runs as the container `kokoro` on `127.0.0.1:8880` only, with `--restart unless-stopped`, in Podman when it is installed (rootless; `start` enables `podman-restart.service` to honor the policy at login), else Docker; `CCS_RUNTIME` overrides. It keeps the Kokoro-82M model loaded and uses about 1.5 GB of RAM.

For a Supertonic voice (`supertonic_f5` and so on), `sherpa_server.py` serves instead ([phone.md](phone.md)): under systemd as the user unit `claude-can-speak-sherpa`, so it outlives whatever started it, and elsewhere as a detached process; its pid is in `server.pid`. One engine serves the port at a time: choosing a voice of the other engine stops one and starts the other. Kokoro's container is stopped, not removed, so switching back to it only waits for its model to load. It loads Supertonic 3 (int8) through sherpa-onnx once, then answers the same three requests on `127.0.0.1:8880`: `/health`, `/v1/audio/voices` and `/v1/audio/speech` in PCM. Supertonic makes 44.1 kHz audio; the server filters and resamples it to 24 kHz, so the player and the saved audio are the same as with Kokoro.

## Plugin layout

- `.claude-plugin/plugin.json`: the plugin, `read-aloud`.
- `.claude-plugin/marketplace.json`: the marketplace, `zhsquared`, listing this folder.
- `hooks/hooks.json`: the Stop and UserPromptSubmit hooks.
- `commands/ccs.md`: the `/read-aloud:ccs` command.
- `vscode/`: the VS Code extension with the status bar controls.
- `bin/claude-can-speak`: the CLI, on the `PATH` of Claude's Bash tool while the plugin is enabled.
- `lib/claude-can-speak/`: the hooks, the worker, `clean.py`, `pdf.py`, `stream.py` and `mpris.py` (the [media keys](media-keys.md) player).

Because the marketplace is a local folder, Claude Code reads the plugin straight from the clone. Edits take effect at the next session start or after `/reload-plugins`.
