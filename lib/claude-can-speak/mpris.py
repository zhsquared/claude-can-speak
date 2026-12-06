#!/usr/bin/env python3
"""GNOME media controls for claude-can-speak: an MPRIS player on the session bus.

Usage: mpris.py <path of the claude-can-speak CLI>

The CLI starts it when a reply starts playing. It stays while a reply plays or
is paused and leaves the bus about 10 s after playback stops; GNOME shows a
player only while its bus name exists. Every method runs the CLI, and the
properties come from `claude-can-speak state`.
"""
import subprocess
import sys
import time

try:
    import dbus
    import dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
except ImportError as e:
    print(f"mpris.py: no media controls: {e}", file=sys.stderr)
    sys.exit(0)

BUS_NAME = "org.mpris.MediaPlayer2.read_aloud"
PATH = "/org/mpris/MediaPlayer2"
ROOT = "org.mpris.MediaPlayer2"
PLAYER = "org.mpris.MediaPlayer2.Player"
PROPS = "org.freedesktop.DBus.Properties"
LEAVE_AFTER_STOP_S = 10


def parse_state(text):
    state = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            state[key] = value
    return state


class Player(dbus.service.Object):
    def __init__(self, bus, cli, loop):
        super().__init__(bus, PATH)
        self.cli = cli
        self.loop = loop
        self.state = {}
        self.stopped_since = None

    def run(self, *args):
        try:
            return subprocess.run([self.cli, *args], capture_output=True,
                                  text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError) as e:
            print(f"mpris.py: {self.cli} {' '.join(args)}: {e}", file=sys.stderr)
            return ""

    def status(self):
        if self.state.get("playing") == "yes":
            return "Playing"
        return "Paused" if int(self.state.get("position") or 0) > 0 else "Stopped"

    def metadata(self):
        chat = self.state.get("chat", "") or "none"
        section = self.state.get("section", "0") or "0"
        # A track id is an object path, which allows only [A-Za-z0-9_].
        track = "".join(c if c.isalnum() else "_" for c in chat)
        return dbus.Dictionary({
            "mpris:trackid": dbus.ObjectPath(f"/read_aloud/{track}/section_{section}"),
            "xesam:title": self.state.get("section_text") or "Read Aloud",
            "xesam:artist": dbus.Array([self.state.get("title") or "Claude Code"],
                                       signature="s"),
        }, signature="sv")

    def player_props(self):
        return {
            "PlaybackStatus": self.status(),
            "Metadata": self.metadata(),
            "Rate": dbus.Double(float(self.state.get("speed") or 1.0)),
            "MinimumRate": dbus.Double(0.25),
            "MaximumRate": dbus.Double(4.0),
            "Volume": dbus.Double(1.0),
            "Position": dbus.Int64(0),
            "CanGoNext": True,
            "CanGoPrevious": True,
            "CanPlay": True,
            "CanPause": True,
            "CanSeek": False,
            "CanControl": True,
        }

    def root_props(self):
        return {
            "CanQuit": False,
            "CanRaise": False,
            "HasTrackList": False,
            "Identity": "Read Aloud",
            "SupportedUriSchemes": dbus.Array([], signature="s"),
            "SupportedMimeTypes": dbus.Array([], signature="s"),
        }

    def refresh(self):
        """Reads the state and signals the properties that changed."""
        text = self.run("state")
        if not text:
            return
        before = self.player_props()
        self.state = parse_state(text)
        after = self.player_props()
        changed = {k: v for k, v in after.items() if before[k] != v}
        if changed:
            self.PropertiesChanged(PLAYER, changed, dbus.Array([], signature="s"))

    def poll(self):
        """Refreshes, then leaves the bus once stopped long enough."""
        self.refresh()
        if self.status() == "Stopped":
            self.stopped_since = self.stopped_since or time.monotonic()
            if time.monotonic() - self.stopped_since >= LEAVE_AFTER_STOP_S:
                self.loop.quit()
                return False
        else:
            self.stopped_since = None
        # The sentence, and with it the title, changes every few seconds
        # while a reply plays; a pause changes nothing until a click.
        GLib.timeout_add(1000 if self.status() == "Playing" else 3000, self.poll)
        return False

    def act(self, *args):
        self.run(*args)
        self.refresh()

    # org.mpris.MediaPlayer2

    @dbus.service.method(ROOT)
    def Raise(self):
        pass

    @dbus.service.method(ROOT)
    def Quit(self):
        pass

    # org.mpris.MediaPlayer2.Player

    @dbus.service.method(PLAYER)
    def Next(self):
        self.act("next")

    @dbus.service.method(PLAYER)
    def Previous(self):
        self.act("back")

    @dbus.service.method(PLAYER)
    def Pause(self):
        self.act("pause")

    @dbus.service.method(PLAYER)
    def PlayPause(self):
        self.act("toggle")

    @dbus.service.method(PLAYER)
    def Stop(self):
        self.act("stop")

    @dbus.service.method(PLAYER)
    def Play(self):
        self.act("resume")

    @dbus.service.method(PLAYER, in_signature="x")
    def Seek(self, offset):
        pass

    @dbus.service.method(PLAYER, in_signature="ox")
    def SetPosition(self, track, position):
        pass

    @dbus.service.method(PLAYER, in_signature="s")
    def OpenUri(self, uri):
        pass

    @dbus.service.signal(PLAYER, signature="x")
    def Seeked(self, position):
        pass

    # org.freedesktop.DBus.Properties

    def props_of(self, interface):
        if interface == ROOT:
            return self.root_props()
        if interface == PLAYER:
            return self.player_props()
        raise dbus.exceptions.DBusException(
            f"no interface {interface}", name="org.freedesktop.DBus.Error.UnknownInterface")

    @dbus.service.method(PROPS, in_signature="ss", out_signature="v")
    def Get(self, interface, prop):
        props = self.props_of(interface)
        if prop not in props:
            raise dbus.exceptions.DBusException(
                f"no property {prop}", name="org.freedesktop.DBus.Error.UnknownProperty")
        return props[prop]

    @dbus.service.method(PROPS, in_signature="s", out_signature="a{sv}")
    def GetAll(self, interface):
        return self.props_of(interface)

    @dbus.service.method(PROPS, in_signature="ssv")
    def Set(self, interface, prop, value):
        # Rate is the reading speed; the CLI checks its range.
        if interface == PLAYER and prop == "Rate":
            self.act("speed", f"{float(value):g}")

    @dbus.service.signal(PROPS, signature="sa{sv}as")
    def PropertiesChanged(self, interface, changed, invalidated):
        pass


def main():
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    # The name is released as soon as `name` is garbage, so it stays bound
    # until main returns.
    try:
        name = dbus.service.BusName(BUS_NAME, bus, do_not_queue=True)  # noqa: F841
    except dbus.exceptions.NameExistsException:
        return  # another copy is already the player
    loop = GLib.MainLoop()
    player = Player(bus, sys.argv[1], loop)
    player.poll()
    loop.run()


if __name__ == "__main__":
    main()
