# Herdr controls

The [Herdr](https://herdr.dev) app has no status bar of its own. `herdr/install.py` adds one along the bottom of the window, with the read-aloud controls on the right, as the VS Code extension's status bar had them. Back to the [README](../README.md).

## Install

Herdr must be running:

```sh
python3 herdr/install.py
```

It copies `herdr/mods/read-aloud/` to `~/.config/herdr-app/mods/read-aloud/` and gives the layout on screen a 32 px status row at the bottom of its work column: Herdr's own `workspace-status` (machine, branch, agents) on the left, the controls on the right. Herdr replaces its own layouts on every start, so a layout of Herdr's own (`main`) is first cloned to `my-main`, which Herdr switches to. Running it again updates the controls and keeps the row.

## The controls

From the left:

| Control | What it does | Terminal |
|---|---|---|
| The chat's title | The chat (or file) the controls act on; in red, replies aren't arriving (below) | `claude-can-speak status` |
| Refresh (↻) | Saves the chat's newest reply from its transcript | `claude-can-speak refresh` |
| Text (≡) | Opens or closes the Reading pane (below) | `herdr-app do read-aloud.reading` |
| Speaker | Reading replies on or off | `claude-can-speak on`, `claude-can-speak off` |
| Back, play or pause, next | The section before, play or pause, the next section | `claude-can-speak back`, `toggle`, `next` |
| `§ 2/6` | The section; click for the sections by their first sentence | `claude-can-speak sections`, `section <n>` |
| `p. 3/12` | While a PDF is read, the page; click for the pages | `claude-can-speak page <n>` |
| `1.25×` | The speed; click for steps, or slower and faster by 0.1 | `claude-can-speak speed <x>` |
| The voice | Click for the voices | `claude-can-speak voices`, `voice <name>` |

The controls read `claude-can-speak state` again when anything in `~/.config/claude-can-speak/` changes, and every second while playing.

**Voices and engines:** the voice menu lists Kokoro's and Supertonic's voices. Picking one of the other engine switches the engine (Supertonic is the light one on the CPU); the bar says so in yellow until the new engine answers, up to half a minute for Kokoro. When Herdr starts, the controls run `claude-can-speak start`, since nothing else restarts Supertonic after a reboot (Docker restarts Kokoro).

## The Reading pane

The text button (≡) opens the Reading pane beside the focused pane, and closes it again. It shows the reply (or file) being read, as it's spoken: one sentence a line, a gap between sections. The sentence being read has a faint highlight and the word being spoken a stronger one, and the section being read stays in view. Double-clicking anywhere on a sentence, or dragging across its text, plays from it (`claude-can-speak sentence <n>`). Herdr's text view doesn't report a double-click, so the pane counts the clicks on a sentence itself (two within 0.45 s). A very long text, such as a file, shows the sections around the one being read.

The word comes from timing: `stream.py` records when each sentence starts and how long its audio is, and the pane places the word by its share of the sentence's characters. The pane redraws when the next word starts, not on a timer.

## Replies not arriving

If a chat's Claude Code hook stops running (the plugin's folder moved, say), its replies stop arriving and play reads an older one. Within seconds of the chat's next turn, the title turns red: "Replies aren't arriving: run /reload-plugins in that chat, then ↻", and hovering it shows Claude Code's hook error. `/reload-plugins` in that chat fixes the hook; ↻ saves the reply it missed ([Usage](usage.md), "Replies not arriving").

## Following the focused chat

A Claude chat's terminal in Herdr is titled with the chat's title. When the focused pane is a Claude chat, the controls run `claude-can-speak focus` with that title and Herdr's process, as the VS Code extension did with the focused tab: replies from other chats are saved, not read, and play acts on the focused chat. Focusing any other pane leaves the last chat focused.

## Keys

The controls take Herdr commands, for `~/.config/herdr-app/keys.json`:

| Command | Same as |
|---|---|
| `read-aloud.toggle` | play or pause |
| `read-aloud.back`, `read-aloud.next` | back, next |
| `read-aloud.stop` | `claude-can-speak stop` |
| `read-aloud.faster`, `read-aloud.slower` | speed by 0.1 |
| `read-aloud.on`, `read-aloud.off` | reading replies on or off |
| `read-aloud.refresh` | the refresh button |
| `read-aloud.reading` | the text button |

From a terminal: `herdr-app do read-aloud.toggle`.

## Uninstall

Remove the `status` row from the layout file (`~/.config/herdr-app/layouts/my-main.json`), or only its `status-read-aloud` block, then:

```sh
rm -r ~/.config/herdr-app/mods/read-aloud
```
