# Herdr TUI controls

The [Herdr](https://herdr.dev) TUI draws one bar, its tab bar, and Herdr ignores clicks on the bar's own entries. So `tui/install.py` puts read-aloud's state at the right end of the tab bar, binds two keys, and links a Herdr plugin that follows the focused chat; the clicks happen in a control panel. Back to the [README](../README.md).

## Install

Herdr's server must be running. The control panel needs [fzf](https://github.com/junegunn/fzf) (`sudo apt install fzf`).

```sh
python3 tui/install.py
```

It links `tui/` as the plugin `claude-can-speak.read-aloud` (`herdr plugin link`), adds the tab bar's entry and the two keys to `~/.config/herdr/config.toml`, and reloads Herdr's config. A setting already there is kept and reported. Running it again changes nothing.

## The bar

Herdr runs `claude-can-speak bar` every second and shows its line at the right end of the tab bar:

| Part | What it shows |
|---|---|
| 🔊 or 🔇 | Reading replies on or off |
| ▶ or ⏸ | Playing or paused |
| `§ 2/6` | The section |
| `p. 3/12` | While a PDF is read, the page |
| `1.25×` | The speed |
| `af_heart` | The voice |
| The title | The chat (or file) the controls act on, cut at 24 characters; "⚠ replies aren't arriving" when the chat's hook stopped ([Usage](usage.md), "Replies not arriving") |

`bar` reads only files. The title and the check that replies arrive start Python, so they refresh at most every 10 seconds; the time of the last check is in `$XDG_RUNTIME_DIR/claude-can-speak/`.

## Keys

After Herdr's prefix key (Ctrl+B unless changed):

| Key | What it does | Terminal |
|---|---|---|
| Space | Play or pause | `claude-can-speak toggle` |
| A | Opens the control panel | `claude-can-speak panel` |

## The control panel

A popup with the state on top, then one list: play or pause, back, next, stop, faster and slower by 0.1, reading replies on or off, refresh (save the chat's newest reply), then the sections by their first sentence, the PDF's pages, the speeds and the voices, with the current ones marked (●). A click or Enter runs an item and the list updates; typing filters it; Esc closes the panel. A voice of the other engine switches the engine in the background, which takes up to half a minute.

## Following the focused chat

On `pane.focused` and `pane.agent_detected`, the plugin's hook (`tui/focus`) asks Herdr for the current pane, since Herdr's "focused" on a pane is per tab. When that pane is a Claude chat, the hook runs `claude-can-speak focus --chat <session id> <pid>` with the session id that Herdr's own Claude Code hook reports and the pid of Herdr's server: replies from other chats are saved, not read, and play acts on the focused chat. Focusing any other pane leaves the last chat focused.

When Herdr's server starts, the plugin runs `claude-can-speak start`, since nothing else restarts Supertonic after a reboot (Kokoro's container runtime restarts it).

## Uninstall

```sh
herdr plugin unlink claude-can-speak.read-aloud
```

Then remove from `~/.config/herdr/config.toml` the `claude-can-speak bar` entry in `[ui] tab_bar_right` and the two `[[keys.command]]` blocks that run `claude-can-speak`, and run `herdr server reload-config`.
