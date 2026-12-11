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
const SPEEDS = ['1.0', '1.25', '1.5', '1.75', '2.0'];

const items = {};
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
  // A long PDF takes over 10 s to turn into text the first time it is read,
  // and a book's section list is over the default 1 MB of output.
  const timeout = args[0] === 'read' ? 60000 : 10000;
  return new Promise((resolve, reject) => {
    execFile(cliPath(), args, { timeout, maxBuffer: 16 << 20 }, (err, stdout, stderr) => {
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

function short(text, max = 60) {
  return text.length > max ? `${text.slice(0, max - 1)}…` : text;
}

function render() {
  const { power, back, play, next, section, page, speed, voice } = items;
  if (cliError) {
    power.text = '$(warning) Read Aloud';
    power.tooltip = `${cliError}\nSet readAloud.cliPath to the claude-can-speak CLI.`;
    for (const item of [back, play, next, section, page, speed, voice]) item.hide();
    return;
  }
  const on = state.speech === 'on';
  power.text = on ? '$(unmute)' : '$(mute)';
  power.tooltip = on
    ? 'Read aloud is on: replies in the focused chat are read as they arrive. Click to turn off.'
    : 'Read aloud is off: replies are saved, and read when you press play. Click to turn on.';

  speed.text = `${state.speed || '1.0'}×`;
  speed.tooltip = 'Reading speed. Click to change it.';
  speed.show();
  voice.text = `$(person) ${state.voice || 'af_heart'}`;
  voice.tooltip = `Voice: ${state.voice || 'af_heart'}. Click to change it.`;
  voice.show();

  const isFile = state.file === 'yes';
  const title = state.title ? `"${state.title}"` : 'this chat';
  const n = Number(state.sentences || 0);
  const at = Number(state.position || 0);
  const count = Number(state.section_count || 0);
  const sec = Number(state.section || 0);
  const where = `section ${sec} of ${count}, sentence ${at} of ${n}`;
  const hasReply = Boolean(state.chat) && n > 0;
  for (const item of [back, next, section]) {
    if (hasReply) item.show();
    else item.hide();
  }
  section.text = `$(list-flat) ${sec || 1}/${count}`;
  section.tooltip = `Section ${sec || 1} of ${count}: "${short(state.section_text || '')}". Click to pick a section.`;
  // Only a PDF has pages.
  const pages = Number(state.page_count || 0);
  if (pages > 0) {
    page.text = `$(book) ${state.page || 1}/${pages}`;
    page.tooltip = `Page ${state.page || 1} of ${pages}. Click to go to a page.`;
    page.show();
  } else {
    page.hide();
  }

  if (state.playing === 'yes') {
    play.text = '$(debug-pause)';
    play.tooltip = `Reading ${title}, ${where}. Click to pause.`;
  } else if (!hasReply) {
    play.text = '$(play)';
    play.tooltip = 'No reply to read yet in this chat.';
  } else if (at > 0) {
    play.text = '$(play)';
    play.tooltip = `Paused: ${title} at ${where}. Click to resume.`;
  } else {
    play.text = '$(play)';
    play.tooltip = isFile
      ? `Play ${title} from the start (${count} sections).`
      : `Play the last reply in ${title} (${count} sections).`;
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

function isMarkdownPreview(tab) {
  return tab && tab.input instanceof vscode.TabInputWebview
    && tab.input.viewType.endsWith('markdown.preview');
}

// The file a read command acts on: the one a menu passed, else the active
// tab's. A markdown preview tab carries no file, only a label such as
// "Preview notes.md", so its file is the one open document of that name.
function fileToRead(uri) {
  if (uri instanceof vscode.Uri) return uri;
  const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
  if (tab && tab.input && tab.input.uri instanceof vscode.Uri) return tab.input.uri;
  if (isMarkdownPreview(tab)) {
    const name = tab.label.replace(/^\[?Preview\]? /, '');
    const docs = vscode.workspace.textDocuments.filter(
      (d) => d.uri.scheme === 'file' && path.basename(d.uri.fsPath) === name);
    return docs.length === 1 ? docs[0].uri : undefined;
  }
  const editor = vscode.window.activeTextEditor;
  return editor && editor.document.uri;
}

// The CLI reads the file on disk, from its saved place unless restart is set.
function readFile(uri, restart) {
  const file = fileToRead(uri);
  if (!file || file.scheme !== 'file') {
    vscode.window.showWarningMessage(
      'Read Aloud: no saved file to read here. Focus the file\'s editor, or right-click the file in the Explorer.');
    return;
  }
  const doc = vscode.workspace.textDocuments.find((d) => d.uri.toString() === file.toString());
  if (doc && doc.isDirty) {
    vscode.window.showInformationMessage('Read Aloud: reading the saved file; unsaved changes are not read.');
  }
  vscode.window.setStatusBarMessage(
    `Read Aloud: preparing ${path.basename(file.fsPath)}…`,
    command('read', ...(restart ? ['--restart'] : []), file.fsPath));
}

async function goToPage() {
  const pages = Number(state.page_count || 0);
  if (!pages) {
    vscode.window.showWarningMessage('Read Aloud: no PDF is being read.');
    return;
  }
  const inRange = (v) => /^\d+$/.test(v) && Number(v) >= 1 && Number(v) <= pages;
  const value = await vscode.window.showInputBox({
    prompt: `Read from page (1 to ${pages})`,
    value: String(state.page || 1),
    validateInput: (v) => (inRange(v) ? undefined : `A page from 1 to ${pages}`),
  });
  if (value) command('page', value);
}

async function pickSection() {
  let out;
  try {
    out = await run('sections');
  } catch (e) {
    vscode.window.showWarningMessage(`Read Aloud: ${e.message.replace(/^claude-can-speak: /, '')}`);
    return;
  }
  const current = Number(state.section || 0);
  const choices = out.split('\n').filter(Boolean).map((line) => {
    const tab = line.indexOf('\t');
    const n = line.slice(0, tab);
    return {
      label: line.slice(tab + 1),
      description: Number(n) === current ? `section ${n}, current` : `section ${n}`,
      n,
    };
  });
  const pick = await vscode.window.showQuickPick(choices, {
    placeHolder: 'Play from a section',
    matchOnDescription: true,
  });
  if (pick) command('section', pick.n);
}

async function pickSpeed() {
  const choices = [
    { label: '$(add) Faster', description: '+0.1', value: '+0.1' },
    { label: '$(remove) Slower', description: '-0.1', value: '-0.1' },
    { label: '', kind: vscode.QuickPickItemKind.Separator },
    ...SPEEDS.map((v) => ({
      label: `${v}×`,
      description: v === state.speed ? 'current' : '',
      value: v,
    })),
  ];
  const pick = await vscode.window.showQuickPick(choices, {
    placeHolder: `Reading speed: ${state.speed || '1.0'}×`,
  });
  if (pick) command('speed', pick.value);
}

async function pickVoice() {
  let out;
  try {
    out = await run('voices');
  } catch (e) {
    vscode.window.showWarningMessage(`Read Aloud: ${e.message.replace(/^claude-can-speak: /, '')}`);
    return;
  }
  const voices = out.split('\n').filter(Boolean).map((line) => line.split('\t'));
  // A server that grades no voices (Supertonic) gives only names.
  const choices = voices.map(([name, grade, kind]) => {
    const details = [grade && `grade ${grade}`, kind, name === state.voice && 'current'];
    return { label: name, description: details.filter(Boolean).join(', ') };
  });
  const pick = await vscode.window.showQuickPick(choices, {
    placeHolder: voices.some(([, grade]) => grade) ? 'Voice, best graded first' : 'Voice',
    matchOnDescription: true,
  });
  if (pick) command('voice', pick.label);
}

function statusItem(id, name, priority, commandId) {
  const item = vscode.window.createStatusBarItem(id, vscode.StatusBarAlignment.Right, priority);
  item.name = name;
  item.command = commandId;
  return item;
}

function activate(context) {
  items.power = statusItem('readAloud.power', 'Read Aloud: On or Off', 106, 'readAloud.toggleSpeech');
  items.back = statusItem('readAloud.back', 'Read Aloud: Back a Section', 105, 'readAloud.back');
  items.play = statusItem('readAloud.play', 'Read Aloud: Play or Pause', 104, 'readAloud.playPause');
  items.next = statusItem('readAloud.next', 'Read Aloud: Next Section', 103, 'readAloud.next');
  items.section = statusItem('readAloud.section', 'Read Aloud: Section', 102, 'readAloud.pickSection');
  items.page = statusItem('readAloud.page', 'Read Aloud: Page', 101.5, 'readAloud.goToPage');
  items.speed = statusItem('readAloud.speed', 'Read Aloud: Speed', 101, 'readAloud.pickSpeed');
  items.voice = statusItem('readAloud.voice', 'Read Aloud: Voice', 100, 'readAloud.pickVoice');
  items.back.text = '$(chevron-left)';
  items.back.tooltip = 'Back a section. Click again at the start of a section for the one before.';
  items.next.text = '$(chevron-right)';
  items.next.tooltip = 'Next section.';
  items.power.text = '$(mute)';
  items.power.show();

  context.subscriptions.push(
    ...Object.values(items),
    vscode.commands.registerCommand('readAloud.toggleSpeech',
      () => command(state.speech === 'on' ? 'off' : 'on')),
    vscode.commands.registerCommand('readAloud.playPause', () => command('toggle')),
    vscode.commands.registerCommand('readAloud.back', () => command('back')),
    vscode.commands.registerCommand('readAloud.next', () => command('next')),
    vscode.commands.registerCommand('readAloud.pickSection', pickSection),
    vscode.commands.registerCommand('readAloud.pickSpeed', pickSpeed),
    vscode.commands.registerCommand('readAloud.pickVoice', pickVoice),
    vscode.commands.registerCommand('readAloud.faster', () => command('speed', '+0.1')),
    vscode.commands.registerCommand('readAloud.slower', () => command('speed', '-0.1')),
    vscode.commands.registerCommand('readAloud.readFile', (uri) => readFile(uri, false)),
    vscode.commands.registerCommand('readAloud.readFileFromStart', (uri) => readFile(uri, true)),
    vscode.commands.registerCommand('readAloud.goToPage', goToPage),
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

  // The top folder holds speaking.pid, focus, config.env and the on/off
  // switch, so a change there is worth a refresh at once.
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
