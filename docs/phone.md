# Install on an Android phone

Runs on a Galaxy Z Fold 8 (Android 17, arm64) in Ubuntu 24.04 under [Termux](https://termux.dev) and `proot-distro`, with Claude Code in code-server. Docker can't run there, so two things differ from [Install](install.md):

- The speech server is Supertonic 3 through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), picked by a Supertonic voice and started by `claude-can-speak start` without Docker.
- Sound goes through PulseAudio in Termux; Ubuntu reaches it with Termux's `pacat`.

## Speed

Measured on the Fold 8 at speed 1.25, with Termux behind another app:

- While sound plays, Android gives Termux six of the eight cores, and Supertonic makes about 4 s of speech per second.
- While silent (the first sentence of each play), Android gives it four cores: about 1.5 s of speech per second, so the first sound comes about 1.4 s after play.
- The server holds about 430 MB of memory.

## Steps

1. In Termux (not Ubuntu), install PulseAudio and start it with a network socket on `127.0.0.1` only:

   ```sh
   pkg install pulseaudio
   pulseaudio --start --exit-idle-time=-1 --load="module-native-protocol-tcp listen=127.0.0.1 auth-ip-acl=127.0.0.1 auth-anonymous=1"
   ```

   `proot-distro` sets `PULSE_SERVER=127.0.0.1` in Ubuntu and puts Termux's commands on its `PATH`, so `pacat` works from Ubuntu with no setup. Stop it with `pulseaudio --kill`.

2. In Ubuntu, install the requirements, sherpa-onnx in its own environment, and the Supertonic model (129 MB to download):

   ```sh
   sudo apt install python3-venv python3-numpy curl poppler-utils
   python3 -m venv --system-site-packages ~/.local/opt/sherpa-onnx-2.0.3
   ~/.local/opt/sherpa-onnx-2.0.3/bin/pip install sherpa-onnx==2.0.3
   mkdir -p ~/.local/opt/tts-models && cd ~/.local/opt/tts-models
   curl -LO https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2
   echo "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427  sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2" | sha256sum -c
   tar -xjf sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2 && rm sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2
   ```

   These are the paths `CCS_SHERPA_PYTHON` and `CCS_SHERPA_MODEL` expect ([Configuration](configuration.md)).

3. Clone the repo, add the plugin and put the CLI on the `PATH`: steps 1, 3 and 4 of [Install](install.md). In code-server, the Claude Code extension's `claude` is under `~/.local/share/code-server/extensions/anthropic.claude-code-<version>-linux-arm64/resources/native-binary/`.

4. Choose a Supertonic voice, which picks the engine, and a speed:

   ```sh
   mkdir -p ~/.config/claude-can-speak
   cat >>~/.config/claude-can-speak/config.env <<'EOF'
   VOICE="supertonic_f5"
   SPEED="1.25"
   EOF
   ```

5. From a terminal in code-server (the Terminal menu, New Terminal), start the server and hear a sample:

   ```sh
   claude-can-speak start
   until curl -sf http://127.0.0.1:8880/health; do sleep 1; done
   claude-can-speak on
   claude-can-speak test
   ```

   `proot-distro` ends every process of a login session when that session closes. Started from code-server's terminal, the server runs as long as code-server does; started from a separate `proot-distro login`, it stops when that shell exits.

6. Install the VS Code extension into code-server, then reload the window (Command Palette, `Developer: Reload Window`). The phone's Ubuntu has no `npx`, so package it on a computer that has Node, in the clone's `vscode` folder (`npx --yes @vscode/vsce package`), copy `read-aloud-0.6.0.vsix` to the phone, and install it there:

   ```sh
   code-server --install-extension read-aloud-0.6.0.vsix
   ```

## Voices

`CCS_SHERPA_VOICES` picks which of Supertone's ten voices the server offers: `F1` to `F5` and `M1` to `M5`, default `F5,F1`. Each is named `supertonic_` and its lowercase name, such as `supertonic_f5`; the first is the server's default. `claude-can-speak voices` and the status bar's voice item list them. After changing the setting, run `claude-can-speak stop-server` and `claude-can-speak start`.

## Differences from the laptop

- No media panel or media keys: Android has no D-Bus session for them.
- Neither PulseAudio nor the server starts by itself: start both after Termux or code-server starts.
- `pacat` buffers 0.2 s, so a pause keeps a place up to 0.2 s past the last sound heard; with `pw-play` it is under 0.1 s.
