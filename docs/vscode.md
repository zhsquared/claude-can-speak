# VS Code controls

A VS Code extension in `vscode/` adds two items at the right of the status bar:

- A speaker icon, crossed out when off: reading replies on or off. Click to switch; the same as `claude-can-speak on` and `off`. Turning off pauses the reply being read; play resumes it.
- A play or pause icon: pauses the reply being read, or plays the focused chat's last reply from its paused place. The same as `claude-can-speak toggle`. The tooltip names the chat and the sentence.

The Command Palette (Ctrl+Shift+P) has both as `Read Aloud: Turn Reading Replies On or Off` and `Read Aloud: Play or Pause`. To bind keys to them, open Keyboard Shortcuts (Ctrl+K Ctrl+S) or edit the file directly: `code ~/.config/Code/User/keybindings.json`.

## Several chats

While VS Code is open, only the focused chat's replies are read as they arrive; other chats' replies wait until you focus that chat and press play. The focused chat is the Claude tab you last clicked, or the chat you last sent a message in, whichever came last. See [Which chat is focused](how-it-works.md#which-chat-is-focused) for how a tab is matched to its chat and where that fails.

## Install

The extension needs the plugin's CLI at `~/.local/bin/claude-can-speak` (see [Install](install.md)); the setting `readAloud.cliPath` points elsewhere.

```sh
cd vscode
npx --yes @vscode/vsce package
code --install-extension read-aloud-0.1.0.vsix
```

After a change, package and install again, then run `Developer: Reload Window` from the Command Palette (Ctrl+Shift+P).

Uninstall:

```sh
code --uninstall-extension zhsquared.read-aloud
```
