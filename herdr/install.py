#!/usr/bin/env python3
"""Installs the read-aloud controls in Herdr's status bar.

Copies herdr/mods/read-aloud/ to ~/.config/herdr-app/mods/read-aloud/, then gives the layout on screen a
status row at the bottom of its work column: Herdr's workspace-status on the left, read-aloud on the right.
Herdr replaces its own layouts on every start, so a layout of Herdr's own is first cloned to my-<name>,
which Herdr switches to. Herdr must be running. Running it again updates the mod and keeps the row.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("HERDR_APP_HOME") or os.path.expanduser("~/.config/herdr-app")
SHIPPED = ("main", "terminals", "win98")
BLOCK = {"id": "status-read-aloud", "type": "block", "content": {"mod": "read-aloud"}, "size": {"px": 560}}
# 32 px matches the sidebar's footer, so the two line up.
ROW = {
    "id": "status", "type": "row", "resizable": False, "size": {"px": 32},
    "children": [{"id": "status-workspace", "type": "block", "content": {"mod": "workspace-status"}, "size": {"weight": 1}}],
}


def herdr(*args):
    return subprocess.run(["herdr-app", *args], check=True, capture_output=True, text=True).stdout


def find(node, node_id):
    if isinstance(node, dict):
        if node.get("id") == node_id:
            return node
        for child in node.get("children", []):
            found = find(child, node_id)
            if found:
                return found
    return None


def main():
    source = os.path.join(HERE, "mods", "read-aloud")
    target = os.path.join(HOME, "mods", "read-aloud")
    os.makedirs(target, exist_ok=True)
    for name in os.listdir(source):
        if name.endswith((".js", ".json", ".svg")):
            shutil.copyfile(os.path.join(source, name), os.path.join(target, name))
    print(f"Installed the read-aloud block in {target}.")

    name = json.loads(herdr("status"))["layout"]
    if name in SHIPPED:
        mine = f"my-{name}"
        if not os.path.exists(os.path.join(HOME, "layouts", f"{mine}.json")):
            herdr("do", "layout.clone", json.dumps({"name": name, "as": mine}))
        name = mine
    path = os.path.join(HOME, "layouts", f"{name}.json")
    with open(path, encoding="utf-8") as f:
        layout = json.load(f)

    row = find(layout, "status")
    if row is None:
        work = find(layout, "work")
        if work is None:
            sys.exit(f"{path} has no 'work' column to put a status row in")
        children = work.setdefault("children", [])
        row = json.loads(json.dumps(ROW))
        # The status row takes the place of the work column's bottom margin.
        at = next((i for i, c in enumerate(children) if c.get("id") == "work-bottom"), None)
        if at is None:
            children.append(row)
        else:
            children[at] = row
    if find(row, BLOCK["id"]) is None:
        row.setdefault("children", []).append(BLOCK)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(layout, indent=2) + "\n")
    print(f"The status row in {path} has the read-aloud controls.")


if __name__ == "__main__":
    main()
