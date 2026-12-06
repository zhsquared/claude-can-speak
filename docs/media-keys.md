# Media keys and GNOME's media panel

While a reply plays or is paused, a player named "Read Aloud" shows in GNOME's media panel (click the date in the top bar), and the keyboard's media keys control it:

- Play/Pause key, or the panel's play button: pause or resume (`claude-can-speak toggle`).
- Next key, or the panel's next button: next section (`claude-can-speak next`).
- Previous key, or the panel's back button: back a section (`claude-can-speak back`).

The panel shows the first sentence of the section being read, and the chat's title under it.

## When it shows

The CLI starts the player, `lib/claude-can-speak/mpris.py`, when a reply starts reading. It leaves about 10 s after playback stops or a reply ends, and the panel drops it. So the Play key can't start a reply from stopped; use the [status bar](vscode.md) or `claude-can-speak toggle`.

## Other players

If another player is also open (Spotify, a video in a browser), GNOME sends the media keys to one of them, usually the one that played last.

## Check it from a terminal

```sh
gdbus call --session --dest org.mpris.MediaPlayer2.read_aloud \
  --object-path /org/mpris/MediaPlayer2 \
  --method org.freedesktop.DBus.Properties.GetAll org.mpris.MediaPlayer2.Player
```

This prints the player's state while it is on the bus. Errors from the player go to `~/.config/claude-can-speak/claude-can-speak.log`.

## How it works

`mpris.py` is an MPRIS player (`org.mpris.MediaPlayer2.read_aloud`) written with `dbus-python` and GLib. Each button runs the CLI; the player reads `claude-can-speak state` every second while a reply plays and every 3 s otherwise, and signals what changed. Its `Rate` is the reading speed, which GNOME doesn't show but other MPRIS tools can set. The CLI records its pid in `mpris.pid` and starts it only when that process isn't running; a second copy exits because the bus name is taken.
