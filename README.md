# read-aloud (claude-can-speak)

A Claude Code plugin that reads each finished reply aloud in a local voice. Speech comes from [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI), running in a Podman or Docker container on your machine, so nothing leaves it. It works in the terminal and in the VS Code extension, and sending your next message stops the voice.

Linux only: playback uses PipeWire's `pw-play`, or PulseAudio's `pacat` in Termux on Android, where a smaller voice, Supertonic, runs without a container.

## Docs

- [Install](docs/install.md): start the speech server, install the plugin, turn speech on, uninstall.
- [Install on an Android phone](docs/phone.md): Termux, PulseAudio and the Supertonic server.
- [Usage](docs/usage.md): the on/off switch, `/read-aloud:ccs`, pause and replay, reading a file, stopping speech, voices, what gets read.
- [VS Code controls](docs/vscode.md): the status bar switch and play/pause, following the focused chat, reading the open file.
- [Herdr controls](docs/herdr.md): a status bar for the Herdr app with the same controls, following the focused chat.
- [Herdr TUI controls](docs/tui.md): the state in the Herdr TUI's tab bar, two keys, a control panel, following the focused chat.
- [Media keys](docs/media-keys.md): GNOME's media panel and the keyboard's media keys.
- [How it works](docs/how-it-works.md): from a finished reply to sound.
- [Configuration](docs/configuration.md): voice, speed, server address, files.

## Credits and license

Based on [claude-can-speak](https://github.com/ra-yavuz/claude-can-speak) by Ramazan Yavuz. MIT; see [LICENSE](LICENSE). Third-party components are in [THIRD_PARTY.md](THIRD_PARTY.md).
