# Install

## Requirements

- Linux with PipeWire (`pw-play`). On an Android phone, see [Install on an Android phone](phone.md).
- Docker, runnable by your user without `sudo`.
- `python3` and `curl`.
- `pdftotext` (package `poppler-utils`), only to read PDFs.
- Claude Code, in the terminal or the VS Code extension.

## Steps

1. Clone the repo. Claude Code runs the plugin straight from this folder, so keep the clone where it is; the checked-out branch is what runs.

   ```sh
   git clone https://github.com/zhsquared/claude-can-speak.git claude-can-speak.repo
   cd claude-can-speak.repo
   ```

2. Start the speech server. The first start downloads the Kokoro-FastAPI image (about 4.9 GB). The container restarts with Docker, so it is ready at every login.

   ```sh
   bin/claude-can-speak start
   until curl -sf http://127.0.0.1:8880/health; do sleep 1; done
   ```

3. Add the marketplace and install the plugin at user scope, which covers the terminal and VS Code.

   ```sh
   claude plugin marketplace add "$PWD"
   claude plugin install read-aloud@zhsquared
   ```

   Inside Claude Code, the same steps are `/plugin marketplace add <folder>`, then `/plugin install read-aloud@zhsquared` and "Install for you".

   With only the VS Code extension, `claude` isn't on the terminal's `PATH`; use the extension's copy, `~/.vscode/extensions/anthropic.claude-code-<version>-linux-x64/resources/native-binary/claude`.

4. Put the CLI on the terminal's `PATH`. Claude's Bash tool already has it while the plugin is enabled.

   ```sh
   ln -s "$PWD/bin/claude-can-speak" ~/.local/bin/claude-can-speak
   ```

5. Turn speech on and hear a sample.

   ```sh
   claude-can-speak on
   claude-can-speak test
   ```

6. Start a new Claude Code session: hooks load when a session starts.

## Uninstall

```sh
claude-can-speak off
claude plugin uninstall read-aloud@zhsquared
claude plugin marketplace remove zhsquared
claude-can-speak stop-container
rm ~/.local/bin/claude-can-speak
rm -rf ~/.config/claude-can-speak
docker image rm ghcr.io/remsky/kokoro-fastapi-cpu:v0.10.0
```
