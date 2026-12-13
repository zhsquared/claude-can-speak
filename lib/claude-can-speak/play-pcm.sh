#!/usr/bin/env bash
# Plays signed 16-bit mono 24 kHz audio from stdin: with PipeWire's player
# where it exists, else PulseAudio's (Termux on Android, reached through
# PULSE_SERVER). exec keeps the player in the caller's process group, so a
# pause that signals the group stops the sound at once.
if command -v pw-play >/dev/null 2>&1; then
  exec pw-play --rate 24000 --channels 1 --format s16 -
fi
# pacat buffers 2 s by default, which puts the saved place 2 s ahead of the
# sound; 200 ms keeps it near and played without underruns on the Fold 8.
exec pacat --rate=24000 --channels=1 --format=s16le --raw --latency-msec=200
