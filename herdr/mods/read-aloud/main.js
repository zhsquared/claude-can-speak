// Read-aloud's controls for Herdr's status bar. Each control runs a claude-can-speak command, and the
// block shows what `claude-can-speak state` prints. With props.menu set, it draws that popup menu instead.
import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { exec, theme, props, home, checking, nextCommand, watchFolder, window, openOverlay, closeOverlay, focused, panes, run as runCommand } from "herdr";

const CLI = "claude-can-speak";
const SPEEDS = ["0.75", "1", "1.1", "1.25", "1.5", "1.75", "2"];
const IDLE_MS = 5000, PLAYING_MS = 1000, SETTLE_MS = 150;
const ICONS = "mods/read-aloud";

// Commands for keys.json: read-aloud.<name>.
const COMMANDS = {
  toggle: ["toggle"], back: ["back"], next: ["next"], stop: ["stop"],
  faster: ["speed", "+0.1"], slower: ["speed", "-0.1"], on: ["on"], off: ["off"], refresh: ["refresh"],
};

function parseState(text) {
  const state = {};
  for (const line of text.split("\n")) {
    const at = line.indexOf("=");
    if (at > 0) state[line.slice(0, at)] = line.slice(at + 1);
  }
  return state;
}

async function cli(args) {
  const r = await exec(CLI, args, { timeout: 60000 });
  if (r.code !== 0) throw new Error((r.stderr || r.stdout).trim() || `${CLI} ${args[0]} failed`);
  return r.stdout;
}

export default class ReadAloud extends View {
  init(_props, cx) {
    this.menu = props()?.menu ?? null;
    this.state = {};
    this.items = [];
    if (checking()) return;
    if (this.menu) {
      this.loadMenu(cx);
      return;
    }
    // Docker restarts Kokoro after a reboot, but nothing restarts Supertonic, so the voice's engine
    // starts with Herdr.
    cx.spawn(async cx => {
      await cli(["start"]).catch(() => {});
      this.refresh(cx);
    });
    // claude-can-speak keeps a chat focused while the process that focused it runs: here, Herdr,
    // the parent of the shell exec starts.
    cx.spawn(async () => {
      this.pid = (await exec("sh", ["-c", "echo $PPID"]).catch(() => null))?.stdout.trim();
    });
    cx.timer.every(PLAYING_MS, cx => {
      if (window()?.visible === false) return;
      this.reportFocus(cx);
      if (this.state.playing === "yes" || Date.now() - (this.readAt ?? 0) >= IDLE_MS) this.refresh(cx);
    });
    cx.spawn(async cx => this.watch(cx));
    cx.spawn(async cx => {
      for (;;) {
        const c = await nextCommand();
        if (COMMANDS[c]) this.run(COMMANDS[c], cx);
        else if (c.startsWith("voice-")) this.switchVoice(c.slice("voice-".length), cx);
      }
    });
  }

  // claude-can-speak keeps its state in ~/.config/claude-can-speak; a change there is read again.
  async watch(cx) {
    const dir = `${home()}/.config/claude-can-speak`;
    for (;;) {
      try {
        await watchFolder(dir);
      } catch {
        return;
      }
      await cx.sleep(SETTLE_MS);
      this.refresh(cx);
    }
  }

  // As the VS Code extension did with the focused tab: a Claude chat's terminal title is the chat's
  // title, which claude-can-speak matches to the chat. Another pane leaves the last chat focused.
  reportFocus(cx) {
    const f = focused(), pane = f?.pane ? panes().find(p => p.pane === f.pane) : null;
    if (!this.pid || pane?.app !== "claude-code" || !pane.title || pane.title === this.focusTitle) return;
    this.focusTitle = pane.title;
    this.run(["focus", pane.title, this.pid], cx);
  }

  refresh(cx) {
    if (this.reading) return;
    this.reading = true;
    cx.spawn(async cx => {
      try {
        this.state = parseState(await cli(["state"]));
        this.error = null;
      } catch (e) {
        this.error = String(e?.message ?? e).split("\n")[0];
      } finally {
        this.reading = false;
        this.readAt = Date.now();
        cx.notify();
      }
    });
  }

  run(args, cx) {
    cx.spawn(async cx => {
      try {
        await cli(args);
        this.error = null;
      } catch (e) {
        this.error = String(e?.message ?? e).split("\n")[0];
      }
      this.refresh(cx);
    });
  }

  // A voice of the other engine takes a while (Kokoro loads its model), so the switch runs here,
  // with a note in the bar, rather than in the menu's popup.
  switchVoice(voice, cx) {
    this.note = `Starting ${voice.startsWith("supertonic_") ? "Supertonic" : "Kokoro"} for ${voice}…`;
    cx.notify();
    cx.spawn(async cx => {
      try {
        await cli(["voice", voice]);
        this.error = null;
      } catch (e) {
        this.error = String(e?.message ?? e).split("\n")[0];
      }
      this.note = null;
      this.refresh(cx);
    });
  }

  open(menu, height) {
    openOverlay({ mod: "read-aloud", kind: "popup", width: menu === "page" ? 160 : 320, height, props: { menu } });
  }

  // A popup's items: [label, command arguments, current?].
  loadMenu(cx) {
    cx.spawn(async cx => {
      try {
        const state = parseState(await cli(["state"]));
        if (this.menu === "speed") {
          this.items = [["Slower by 0.1", ["speed", "-0.1"]], ["Faster by 0.1", ["speed", "+0.1"]],
            ...SPEEDS.map(s => [`${s}×`, ["speed", s], Number(s) === Number(state.speed)])];
        } else if (this.menu === "voice") {
          this.items = (await cli(["voices"])).split("\n").filter(Boolean).map(line => {
            const [id, grade, kind] = line.split("\t");
            return [[id, kind, grade].filter(Boolean).join("  ·  "), ["voice", id], id === state.voice];
          });
        } else if (this.menu === "section") {
          this.items = (await cli(["sections"])).split("\n").filter(Boolean).map(line => {
            const [n, text] = [line.slice(0, line.indexOf("\t")), line.slice(line.indexOf("\t") + 1)];
            return [`${n}. ${text}`, ["section", n], n === state.section];
          });
        } else if (this.menu === "page") {
          const count = Number(state.page_count) || 0;
          this.items = Array.from({ length: count }, (_, i) => [`Page ${i + 1}`, ["page", String(i + 1)], String(i + 1) === state.page]);
        }
      } catch (e) {
        this.error = String(e?.message ?? e).split("\n")[0];
      }
      cx.notify();
    });
  }

  button(id, child, onClick, t, title) {
    return div().id(id).h(24).px(6).flex().flex_none().items_center().gap(5).rounded(6).cursor_pointer()
      .text_color(t.muted).hover(s => s.bg(t.hover).text_color(t.foreground)).tooltip(title)
      .on_click(onClick).child(child);
  }

  renderMenu(t) {
    return v_flex().id("read-aloud-menu").size_full().p(4).gap(1).overflow_y_scrollbar().text_size(12.5).text_color(t.foreground)
      .when(Boolean(this.error), el => el.child(div().p(8).text_color(t.ansi1).child(this.error)))
      .when(!this.error && !this.items.length, el => el.child(div().p(8).text_color(t.dim).child("Loading…")))
      .children(this.items.map(([label, args, current], i) => div().id(`item-${i}`).flex_none().px(10).py(5).rounded(6).cursor_pointer()
        .when(Boolean(current), el => el.bg(t.selected))
        .hover(s => s.bg(t.hover))
        // Closing the popup ends its tasks, so it closes once the command is done; a voice goes to
        // the bar, since switching the engine takes a while.
        .on_click((_e, cx) => {
          if (args[0] === "voice") {
            runCommand(`read-aloud.voice-${args[1]}`);
            closeOverlay(props().overlay);
            return;
          }
          cx.spawn(async () => {
            await cli(args).catch(() => {});
            closeOverlay(props().overlay);
          });
        })
        .child(div().truncate().child(label))));
  }

  render() {
    const t = theme();
    if (this.menu) return this.renderMenu(t);
    const s = this.state, on = s.speech === "on", playing = s.playing === "yes";
    const sections = Number(s.section_count) || 0, pages = Number(s.page_count) || 0;
    // The chat's hook didn't run for its last turn (claude-can-speak state, "stale").
    const stale = s.stale === "yes";
    const label = this.note ?? (stale ? "Replies aren't arriving: run /reload-plugins in that chat, then ↻" : s.title);
    return h_flex().id("read-aloud").size_full().px(8).gap(2).items_center().justify_end().text_size(12).text_color(t.muted)
      .when(Boolean(this.error), el => el.child(div().flex_1().min_w(0).truncate().text_color(t.ansi1).child(this.error)))
      .when(!this.error && Boolean(label), el => el.child(div().id("ra-label").flex_1().min_w(0).truncate().text_right().pr(6)
        .text_color(this.note ? t.ansi3 : stale ? t.ansi1 : t.dim).when(stale && Boolean(s.hook_error), el => el.tooltip(s.hook_error)).child(label)))
      .child(this.button("ra-refresh", div().when(stale, el => el.text_color(t.ansi1)).child(svg(`${ICONS}/refresh.svg`).size(13)),
        (_e, cx) => this.run(["refresh"], cx), t, "Save this chat's newest reply"))
      .child(this.button("ra-power", svg(`${ICONS}/${on ? "on" : "off"}.svg`).size(14),
        (_e, cx) => this.run([on ? "off" : "on"], cx), t, on ? "Reading replies: on" : "Reading replies: off"))
      .child(this.button("ra-back", svg(`${ICONS}/back.svg`).size(13), (_e, cx) => this.run(["back"], cx), t, "Back a section"))
      .child(this.button("ra-play", svg(`${ICONS}/${playing ? "pause" : "play"}.svg`).size(14), (_e, cx) => this.run(["toggle"], cx), t, playing ? "Pause" : "Play"))
      .child(this.button("ra-next", svg(`${ICONS}/next.svg`).size(13), (_e, cx) => this.run(["next"], cx), t, "Next section"))
      .when(sections > 0, el => el.child(this.button("ra-section", `§ ${Math.max(1, Number(s.section) || 0)}/${sections}`, () => this.open("section", 320), t, "Play a section")))
      .when(pages > 0, el => el.child(this.button("ra-page", `p. ${Math.max(1, Number(s.page) || 0)}/${pages}`, () => this.open("page", 320), t, "Go to a page")))
      .child(this.button("ra-speed", `${s.speed || "1"}×`, () => this.open("speed", 300), t, "Speed"))
      .child(this.button("ra-voice", s.voice || "voice", () => this.open("voice", 320), t, "Voice"));
  }
}
