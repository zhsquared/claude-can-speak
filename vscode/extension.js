// Status bar controls for the read-aloud Claude Code plugin. The
// claude-can-speak CLI owns playback: every button runs it, and the items
// show what `claude-can-speak state` prints.
'use strict';

const vscode = require('vscode');
const { execFile } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const CCS_HOME = process.env.CCS_HOME || path.join(os.homedir(), '.config', 'claude-can-speak');

let power;
let play;
let state = {};
let cliError;
let refreshing = false;
let refreshAgain = false;
let timer;
let reportedTab;
let reportedLabel;

function cliPath() {
  const p = vscode.workspace.getConfiguration('readAloud').get('cliPath') || 'claude-can-speak';
  return p.startsWith('~/') ? path.join(os.homedir(), p.slice(2)) : p;
}

function run(...args) {
  return new Promise((resolve, reject) => {
    execFile(cliPath(), args, { timeout: 10000 }, (err, stdout, stderr) => {
      if (err) reject(new Error((stderr || err.message).trim()));
      else resolve(stdout);
    });
  });
}

function parseState(text) {
  const s = {};
  for (const line of text.split('\n')) {
    const i = line.indexOf('=');
    if (i > 0) s[line.slice(0, i)] = line.slice(i + 1);
  }
  return s;
}

function render() {
  if (cliError) {
    power.text = '$(warning) Read Aloud';
    power.tooltip = `${cliError}\nSet readAloud.cliPath to the claude-can-speak CLI.`;
    play.hide();
    return;
  }
  const on = state.speech === 'on';
  power.text = on ? '$(unmute)' : '$(mute)';
  power.tooltip = on
    ? 'Read aloud is on: replies in the focused chat are read as they arrive. Click to turn off.'
    : 'Read aloud is off: replies are saved, and read when you press play. Click to turn on.';

  const title = state.title ? `"${state.title}"` : 'this chat';
  const n = Number(state.sentences || 0);
  const at = Number(state.position || 0);
  if (state.playing === 'yes') {
    play.text = '$(debug-pause)';
    play.tooltip = `Reading ${title}, sentence ${at} of ${n}. Click to pause.`;
  } else if (!state.chat || n === 0) {
    play.text = '$(play)';
    play.tooltip = 'No reply to read yet in this chat.';
  } else if (at > 0) {
    play.text = '$(play)';
    play.tooltip = `Paused: ${title} at sentence ${at} of ${n}. Click to resume.`;
  } else {
    play.text = '$(play)';
    play.tooltip = `Play the last reply in ${title} (${n} sentences).`;
  }
  play.show();
}

// Runs one `state` at a time; a request that arrives meanwhile runs once after.
async function refresh() {
  if (refreshing) {
    refreshAgain = true;
    return;
  }
  refreshing = true;
  try {
    state = parseState(await run('state'));
    cliError = undefined;
  } catch (e) {
    cliError = e.message;
  }
  render();
  // The sentence number changes inside a chat's folder, which the watch on
  // the top folder does not see, so poll faster while a reply plays.
  clearTimeout(timer);
  timer = setTimeout(refresh, state.playing === 'yes' ? 1000 : 5000);
  refreshing = false;
  if (refreshAgain) {
    refreshAgain = false;
    refresh();
  }
}

function isClaudeTab(tab) {
  return tab && tab.input instanceof vscode.TabInputWebview
    && tab.input.viewType.endsWith('claudeVSCodePanel');
}

// Tells the CLI which chat is focused when a Claude tab becomes active or is
// renamed. Only the window you are in reports, and any other tab leaves the
// focused chat as it was.
function reportFocus() {
  if (!vscode.window.state.focused) return;
  const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
  if (!isClaudeTab(tab)) {
    reportedTab = undefined;
    return;
  }
  if (tab === reportedTab && tab.label === reportedLabel) return;
  reportedTab = tab;
  reportedLabel = tab.label;
  run('focus', tab.label, String(process.pid)).then(refresh, (e) => {
    cliError = e.message;
    render();
  });
}

async function command(...args) {
  try {
    await run(...args);
  } catch (e) {
    vscode.window.showWarningMessage(`Read Aloud: ${e.message.replace(/^claude-can-speak: /, '')}`);
  }
  refresh();
}

function activate(context) {
  power = vscode.window.createStatusBarItem('readAloud.power', vscode.StatusBarAlignment.Right, 101);
  power.name = 'Read Aloud: On or Off';
  power.command = 'readAloud.toggleSpeech';
  play = vscode.window.createStatusBarItem('readAloud.play', vscode.StatusBarAlignment.Right, 100);
  play.name = 'Read Aloud: Play or Pause';
  play.command = 'readAloud.playPause';
  power.text = '$(mute)';
  power.show();

  context.subscriptions.push(
    power,
    play,
    vscode.commands.registerCommand('readAloud.toggleSpeech',
      () => command(state.speech === 'on' ? 'off' : 'on')),
    vscode.commands.registerCommand('readAloud.playPause', () => command('toggle')),
    vscode.window.tabGroups.onDidChangeTabs(reportFocus),
    vscode.window.tabGroups.onDidChangeTabGroups(reportFocus),
    vscode.window.onDidChangeWindowState((e) => {
      if (!e.focused) return;
      reportedTab = undefined;
      reportFocus();
    }),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration('readAloud.cliPath')) refresh();
    }),
    { dispose: () => clearTimeout(timer) },
  );

  // The top folder holds speaking.pid, focus and the on/off switch, so a
  // change there is worth a refresh at once.
  try {
    fs.mkdirSync(CCS_HOME, { recursive: true });
    let pending;
    const watcher = fs.watch(CCS_HOME, () => {
      clearTimeout(pending);
      pending = setTimeout(refresh, 150);
    });
    context.subscriptions.push({ dispose: () => watcher.close() });
  } catch (e) {
    // Without the watch, the timer still refreshes.
  }

  reportFocus();
  refresh();
}

function deactivate() {}

module.exports = { activate, deactivate };
