#!/usr/bin/env python3
"""Installs the read-aloud controls in the Herdr TUI.

Links this folder as a Herdr plugin (it follows the focused Claude chat), then adds to Herdr's
config the tab bar's read-aloud entry and two keys: prefix+space plays or pauses, prefix+a opens
the control panel. A setting already there is kept and reported. Herdr's server must be running.
Running it again changes nothing.
"""
import os
import shutil
import subprocess
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ID = "claude-can-speak.read-aloud"
BAR_COMMAND = "claude-can-speak bar"
BAR = f'{{ type = "command", command = "{BAR_COMMAND}", interval_seconds = 1 }}'
KEYS = [
    {"key": "prefix+space", "type": "shell", "command": "claude-can-speak toggle",
     "description": "read-aloud: play or pause"},
    {"key": "prefix+a", "type": "popup", "command": "claude-can-speak panel",
     "description": "read-aloud: controls", "width": "60%", "height": "70%"},
]


def config_path():
    # As Herdr finds it (src/config/io.rs).
    if os.environ.get("HERDR_CONFIG_PATH"):
        return os.environ["HERDR_CONFIG_PATH"]
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "herdr", "config.toml")


def herdr(*args):
    return subprocess.run(["herdr", *args], check=True, capture_output=True, text=True).stdout


def link_plugin():
    if PLUGIN_ID in herdr("plugin", "list"):
        print(f"plugin {PLUGIN_ID}: already linked")
        return
    herdr("plugin", "link", HERE)
    print(f"plugin {PLUGIN_ID}: linked from {HERE}")


def key_block(entry):
    lines = ["[[keys.command]]"]
    lines += [f'{name} = "{value}"' for name, value in entry.items()]
    return "\n".join(lines)


def bound_keys(keys):
    """Every key the config binds, built-in actions and commands alike."""
    bound = {}
    for name, value in keys.items():
        for key in value if isinstance(value, list) else [value]:
            if isinstance(key, str):
                bound[key] = name
    for entry in keys.get("command", []):
        key = entry.get("key")
        for one in key if isinstance(key, list) else [key]:
            bound[one] = entry.get("command")
    return bound


def add_settings(text):
    config = tomllib.loads(text)
    ui = config.get("ui", {})
    notes = []
    bar = ui.get("tab_bar_right")
    if bar is None:
        line = f"# Read-aloud's state, refreshed every second.\ntab_bar_right = [{BAR}]"
        lines = text.split("\n")
        if "[ui]" in (l.strip() for l in lines):
            at = [l.strip() for l in lines].index("[ui]")
            lines[at + 1:at + 1] = line.split("\n")
            text = "\n".join(lines)
        else:
            text = text.rstrip("\n") + f"\n\n[ui]\n{line}\n"
        notes.append("the tab bar: read-aloud's state at its right end")
    elif any(isinstance(e, dict) and e.get("command") == BAR_COMMAND for e in bar):
        notes.append("the tab bar: already shows read-aloud")
    else:
        notes.append(f"the tab bar has entries of its own: add {BAR} to [ui] tab_bar_right")

    bound = bound_keys(config.get("keys", {}))
    for entry in KEYS:
        key, command = entry["key"], entry["command"]
        if bound.get(key) == command:
            notes.append(f"{key}: already {command}")
        elif key in bound:
            notes.append(f"{key}: kept, it's bound to {bound[key]}")
        else:
            text = text.rstrip("\n") + "\n\n" + key_block(entry) + "\n"
            notes.append(f"{key}: {entry['description']}")
    tomllib.loads(text)
    return text, notes


def main():
    if not shutil.which("herdr"):
        sys.exit("herdr isn't on the PATH")
    link_plugin()
    path = config_path()
    text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    new, notes = add_settings(text)
    if new != text:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(new)
        os.replace(path + ".tmp", path)
    for note in notes:
        print(note)
    print(herdr("config", "check").strip())
    herdr("server", "reload-config")
    print("Herdr's config reloaded")
    if not shutil.which("fzf"):
        print("the control panel needs fzf: sudo apt install fzf")


if __name__ == "__main__":
    main()
