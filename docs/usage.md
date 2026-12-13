# Usage

## Turn speech on or off

Speech is off until you turn it on. On, each reply is read as it arrives; off, replies are saved and read only when you press play (`claude-can-speak toggle`). The switch takes effect on the next reply, with no restart.

- Terminal: `claude-can-speak on`, `claude-can-speak off`, `claude-can-speak status`.
- Inside Claude Code: `/read-aloud:ccs on`, `/read-aloud:ccs off`, `/read-aloud:ccs status`. Claude runs the CLI and answers in one line, and that answer is read aloud too while speech is on.

## Pause, resume, replay

```sh
claude-can-speak pause
claude-can-speak resume
claude-can-speak toggle
claude-can-speak replay
```

- `pause` stops the reply and keeps its place; `resume` starts again at the beginning of the paused sentence. Sentences already heard are saved, so they start at once; a sentence not yet made takes about 1 s.
- `toggle` pauses while a reply plays, and otherwise resumes; after a reply ends, it reads it again from the start.
- `replay` reads the last reply again from the start.
- `claude-can-speak status` shows the sentence being read or paused at, and the chat.

## Sections

A section is a paragraph or a list; a heading belongs to the text under it.

```sh
claude-can-speak back
claude-can-speak next
claude-can-speak sections
claude-can-speak section 3
```

- `back` goes to the start of the section being read, or to the section before while that section's first sentence plays.
- `next` goes to the next section.
- `sections` lists each section by its first sentence; `section <n>` plays section n.
- All of them start playing, also from a pause, and act on the reply playing, else on the focused chat's reply.

`claude-can-speak sentence <n>` plays the reply from sentence n, counted from 1; the Herdr Reading pane's double-click runs it.

## Speed

```sh
claude-can-speak speed 1.5
claude-can-speak speed +0.1
claude-can-speak speed -0.1
claude-can-speak speed
```

The speed is from 0.25 to 4, for all chats; `speed` alone shows it. A reply that is playing restarts its current sentence at the new speed.

## Several chats

Each chat keeps its own last reply and its own paused place, and one reply plays at a time.

- With VS Code open and the [status bar controls](vscode.md) installed, only the focused chat's replies are read as they arrive. Other chats' replies wait: focus that chat and press play.
- Without VS Code, every reply is read.
- `resume`, `toggle` and `replay` act on the focused chat, else on the chat whose reply came last. Give a session id to pick another: `claude-can-speak replay <session id>`.

## Replies not arriving

Each chat's Claude Code hook saves its replies. If the hook doesn't run (the plugin's folder moved, say), play keeps reading an older reply. `claude-can-speak status` then says so:

```
replies      : not arriving: its Claude Code hook didn't run. Run /reload-plugins
               in that chat, then: claude-can-speak refresh
```

`/reload-plugins`, typed in that chat, makes Claude Code find the plugin again. `claude-can-speak refresh [chat]` saves the chat's newest reply from its transcript, as the hook would have, without playing it. The check reads the end of the chat's transcript: a turn that ended more than 10 seconds after the hook last ran means the hook didn't run.

## Read a file

```sh
claude-can-speak read notes.md
claude-can-speak read --restart notes.md
```

- `read` reads a markdown or text file aloud. Pause, sections, speed and voice work as for a reply.
- A file keeps its place for 30 days: `read` on the same file resumes at the sentence it stopped at. `read --restart`, a file whose text changed, and a file read to the end start from the top.
- Reading a file gives it the controls, and while it plays it keeps them: replies are saved, not read, and sending a message does not stop it.
- Once the file is paused, sending a message or switching to a Claude tab in VS Code hands the controls to that chat. `read` the file again to go on.
- In VS Code, the [status bar extension](vscode.md#read-a-file) has a button and commands for the open file.

### PDFs

```sh
claude-can-speak read paper.pdf
claude-can-speak read --page 37 book.pdf
claude-can-speak page 40
```

- `read` takes a PDF too; it needs `pdftotext` (package `poppler-utils`). The whole PDF is one text, so its place is kept like any file's.
- `read --page <n>` starts at page n, and `page <n>` jumps there while the PDF is the file being read. Pages count from the PDF's first page, as a PDF viewer numbers them. `claude-can-speak status` shows the page.
- Wrapped lines are joined; page numbers, headers and footers, and stray short lines such as figure labels are left out. Equations, tables and reference lists are read as they come out of the PDF, which is rough.
- A scanned or handwritten PDF is refused: it needs OCR first.
- A long book takes about 10 s the first time; its text is then kept until the file changes.

## Stop speech

- Send your next message: the voice stops as soon as you submit it, unless a file is being read.
- A new reply replaces the one still being read.
- `claude-can-speak stop` or `/read-aloud:ccs stop` stops the current reply and forgets its place. It stops only this tool's playback, not other audio.
- `claude-can-speak off` pauses it, keeping its place, and turns speech off; play resumes it.

## Speak any text

```sh
claude-can-speak say "Text to read aloud."
claude-can-speak test
```

## Voices

```sh
claude-can-speak voices
claude-can-speak voice af_bella
```

`voices` lists Kokoro's English voices that have a quality grade, best first, with the grade and kind (US or British, female or male), then Supertonic's (`supertonic_f5`, `supertonic_f1`; see `CCS_SHERPA_VOICES` in [Configuration](configuration.md)). Kokoro's 18 ungraded voices are older or community voices, and `voice` accepts them too. The default is `af_heart`, grade A. A reply that is playing restarts its current sentence in the new voice.

**The voice picks the engine.** Supertonic's voices run on sherpa-onnx, Kokoro's in their container, one at a time. `voice` with a voice of the other engine pauses a reply that is playing, stops one engine, starts the other, waits for it, and resumes. Supertonic is the light one: on a 12-core laptop already busy with other work, it made speech 1.7 times faster than real time with about 1.3 seconds of CPU per second of speech, where Kokoro kept up with real time at about 3.4. Switching to Supertonic took 9 seconds there; back to Kokoro, 26, while it loads its model.

## Speech server

```sh
claude-can-speak start
claude-can-speak stop-server
claude-can-speak status
```

`start` runs the engine of the voice set: the container `kokoro`, or for a Supertonic voice the Supertonic server, after stopping the other engine. `stop-server` (or `stop-container`) stops the Supertonic server and removes the container ([phone.md](phone.md)).

## What gets read

- The whole reply, however long.
- Code blocks and tables are skipped.
- YAML frontmatter, HTML comments and tags, checkbox marks and `[key:: value]` fields are skipped.
- A `$$` math block is read as "equation".
- A markdown link reads its text; a bare URL is read as "link".
- A file path is read as its last part: `lib/claude-can-speak/clean.py` becomes "clean.py".
- Headings and list items are read as separate sentences.
