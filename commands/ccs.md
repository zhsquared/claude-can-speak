---
description: Control read-aloud (status, on, off, stop)
argument-hint: [status|on|off|stop]
allowed-tools: Bash(claude-can-speak:*)
---

The user invoked the read-aloud control command with argument: "$ARGUMENTS"

With the Bash tool, run `claude-can-speak status` if the argument is empty, or
`claude-can-speak <argument>` if it is `status`, `on`, `off` or `stop`. For any
other argument, run nothing and list those four.

Reply with the command's result in one short line.
