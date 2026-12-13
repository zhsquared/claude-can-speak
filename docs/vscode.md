# VS Code controls

A VS Code extension in `vscode/` adds these items at the right of the status bar, left to right:

- A speaker icon, crossed out when off: reading replies on or off. Click to switch; the same as `claude-can-speak on` and `off`. Turning off pauses the reply being read; play resumes it.
- `<`: back a section (`claude-can-speak back`).
- A play or pause icon: pauses the reply being read, or plays the focused chat's last reply from its paused place (`claude-can-speak toggle`). The tooltip names the chat, the section and the sentence.
- `>`: next section (`claude-can-speak next`).
- A section counter such as "3/7": click for a list of the sections by their first sentence, and pick one to play it (`claude-can-speak section <n>`). The tooltip shows the section's first sentence.
- A page counter such as "3/20", only while a PDF is being read: click to go to a page (`claude-can-speak page <n>`).
- The speed, such as "1.25×": click for faster or slower by 0.1, or 1.0, 1.25, 1.5, 1.75 or 2.0 (`claude-can-speak speed <x>`).
- The voice, such as "af_heart": click for the server's graded English voices, best first, with grade and kind, or for the Supertonic server's voices by name (`claude-can-speak voice <name>`).

Back, next and the counter show only while the chat has a reply. Back, next and a picked section start playing, also from a pause.

The Command Palette (Ctrl+Shift+P) has every control under `Read Aloud:`, plus `Speed Up by 0.1` and `Slow Down by 0.1`. To bind keys to them, open Keyboard Shortcuts (Ctrl+K Ctrl+S) or edit the file directly: `code ~/.config/Code/User/keybindings.json`.

## Read a file

- `Read Aloud: Read This File` in the Command Palette (Ctrl+Shift+P) reads the file in the active editor from its saved place (`claude-can-speak read <file>`). `Read Aloud: Read This File from the Start` starts over (`claude-can-speak read --restart <file>`).
- A markdown file has a play button at the top right of its editor and of its preview, and `Read This File` in its right-click menu in the Explorer. A preview's file is found from the tab's label; when two open files share that name, use the editor or the Explorer.
- A PDF has the same button on its tab and the same Explorer entry. `Read Aloud: Go to Page…`, or a click on the page counter, jumps to a page (`claude-can-speak page <n>`). A long book takes about 10 s to prepare the first time; see [PDFs](usage.md#pdfs) for what is read and what is refused.
- The file on disk is read: save first to hear unsaved changes.
- The status bar controls then act on the file. [Read a file](usage.md#read-a-file) says when they go back to a chat.

## Several chats

While VS Code is open, only the focused chat's replies are read as they arrive; other chats' replies wait until you focus that chat and press play. The focused chat is the Claude tab you last clicked, or the chat you last sent a message in, whichever came last. See [Which chat is focused](how-it-works.md#which-chat-is-focused) for how a tab is matched to its chat and where that fails.

## Install

The extension needs the plugin's CLI at `~/.local/bin/claude-can-speak` (see [Install](install.md)); the setting `readAloud.cliPath` points elsewhere.

```sh
cd vscode
npx --yes @vscode/vsce package
code --install-extension read-aloud-0.6.0.vsix
```

After a change, package and install again, then run `Developer: Reload Window` from the Command Palette (Ctrl+Shift+P).

Uninstall:

```sh
code --uninstall-extension zhsquared.read-aloud
```
