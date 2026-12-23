#!/usr/bin/env node
/*
 * Counts how many prompts you send to Claude Code each day and shows the number on the GitHub profile.
 * Only "date = count" ever leaves this computer: no prompts, no code, no project names.
 *
 *   node claude-activity.mjs --install     copy to ~/.claude/hooks, add a Stop hook, count recent history, sync
 *   node claude-activity.mjs --status      show what is stored here
 *   node claude-activity.mjs --sync        send now
 *   node claude-activity.mjs --uninstall   remove the hook
 *
 * Needs Node 18+ and GitHub CLI (gh auth login).
 */
import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const REPO = 'TreConTapViet/TreConTapViet';
const EVERY = 10 * 60 * 1000; // at most one sync per 10 minutes
const HOME = os.homedir();
const STATE = path.join(HOME, '.nmzint-claude-activity.json'); // outside ~/.claude, so a synced config folder never mixes machines
const CLAUDE = path.join(HOME, '.claude');
const TARGET = path.join(CLAUDE, 'hooks', 'claude-activity.mjs');
const SETTINGS = path.join(CLAUDE, 'settings.json');
const COMMAND = 'node "$HOME/.claude/hooks/claude-activity.mjs" --hook';

const day = (time = Date.now()) => new Date(new Date(time).getTime() + 7 * 36e5).toISOString().slice(0, 10); // Vietnam time
const readJson = (file, fallback) => { try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return fallback; } };
function writeJson(file, value) {
  const target = fs.existsSync(file) ? fs.realpathSync(file) : file; // write through symlinks used by config sync
  const temp = `${target}.${process.pid}.tmp`;
  fs.writeFileSync(temp, JSON.stringify(value, null, 2) + '\n');
  fs.renameSync(temp, target);
}
const load = () => readJson(STATE, { machine: randomBytes(3).toString('hex'), days: {}, sent: '', sentAt: 0 });

function sync(state, force) {
  const usage = Object.entries(state.days).sort().slice(-366).map(([d, n]) => `${d}=${n}`).join(',');
  if (!usage || (!force && (usage === state.sent || Date.now() - state.sentAt < EVERY))) return null;
  state.sentAt = Date.now(); // also throttles retries while offline
  writeJson(STATE, state);
  const run = spawnSync('gh', ['workflow', 'run', 'contributions.yml', '-R', REPO, '--ref', 'main', '-f', `machine=${state.machine}`, '-f', `usage=${usage}`],
    { encoding: 'utf8', timeout: 25000, windowsHide: true });
  if (run.status === 0) { state.sent = usage; writeJson(STATE, state); return true; }
  return (run.error?.code === 'ENOENT' ? 'GitHub CLI (gh) is not installed.' : (run.stderr || String(run.error || 'unknown error')).trim());
}

/** Count earlier prompts from the prompt history and the transcripts. They are read on this computer and never sent. */
function history() {
  const days = {}, root = path.join(CLAUDE, 'projects');
  const files = fs.existsSync(root) ? fs.readdirSync(root, { recursive: true }).map(String).filter((f) => f.endsWith('.jsonl')) : [];
  for (const file of files) {
    for (const line of fs.readFileSync(path.join(root, file), 'utf8').split('\n')) {
      if (!line.includes('"user"')) continue;
      let entry; try { entry = JSON.parse(line); } catch { continue; }
      if (entry.type !== 'user' || entry.isMeta || entry.isSidechain || !entry.timestamp) continue;
      const content = entry.message?.content;
      const typed = typeof content === 'string' ? content : Array.isArray(content) && !content.some((c) => c.type === 'tool_result') && content.find((c) => c.type === 'text')?.text;
      if (!typed || /^\s*<(command-|local-command|system-reminder|task-notification)/.test(typed)) continue;
      const d = day(entry.timestamp); days[d] = (days[d] || 0) + 1;
    }
  }
  // history.jsonl keeps typed prompts for good, transcripts are deleted after a month: use whichever saw more that day
  const typed = {}, log = path.join(CLAUDE, 'history.jsonl');
  for (const line of fs.existsSync(log) ? fs.readFileSync(log, 'utf8').split('\n') : []) {
    let entry; try { entry = JSON.parse(line); } catch { continue; }
    const time = new Date(entry?.timestamp ?? NaN);
    if (isNaN(time) || !entry.display || /^\s*[/!]/.test(entry.display)) continue;
    const d = day(time); typed[d] = (typed[d] || 0) + 1;
  }
  for (const [d, n] of Object.entries(typed)) days[d] = Math.max(days[d] || 0, n);
  return days;
}

function editSettings(add) {
  const exists = fs.existsSync(SETTINGS), settings = exists ? readJson(SETTINGS, null) : {};
  if (!settings) { console.error(`${SETTINGS} is not valid JSON. Fix it first; nothing was changed.`); process.exit(1); }
  if (exists) fs.copyFileSync(SETTINGS, `${SETTINGS}.bak`);
  const hooks = (settings.hooks ??= {});
  const stop = (hooks.Stop || []).map((g) => ({ ...g, hooks: (g.hooks || []).filter((h) => !String(h.command).includes('claude-activity.mjs')) })).filter((g) => g.hooks.length);
  if (add) stop.push({ hooks: [{ type: 'command', command: COMMAND, async: true, timeout: 40 }] });
  if (stop.length) hooks.Stop = stop; else delete hooks.Stop;
  if (!Object.keys(hooks).length) delete settings.hooks;
  writeJson(SETTINGS, settings);
}

const mode = process.argv[2];
if (mode === '--hook') {
  try { const s = load(), d = day(); s.days[d] = (s.days[d] || 0) + 1; writeJson(STATE, s); sync(s, false); } catch { /* never disturb Claude Code */ }
} else if (mode === '--install') {
  fs.mkdirSync(path.dirname(TARGET), { recursive: true });
  const self = fileURLToPath(import.meta.url);
  if (path.resolve(self) !== path.resolve(TARGET)) fs.copyFileSync(self, TARGET);
  editSettings(true);
  const s = load(); for (const [d, n] of Object.entries(history())) s.days[d] = Math.max(s.days[d] || 0, n);
  writeJson(STATE, s);
  const total = Object.values(s.days).reduce((a, b) => a + b, 0), result = sync(s, true);
  console.log(`Installed. ${total} prompts on ${Object.keys(s.days).length} days counted on this computer.`);
  console.log(result === true ? 'Sent. The profile updates in about a minute.' : result ? `Not sent yet: ${result}` : 'Nothing to send yet. It starts with your next prompt.');
} else if (mode === '--sync') {
  const result = sync(load(), true); console.log(result === true ? 'Sent.' : result || 'Nothing to send yet.'); if (typeof result === 'string') process.exitCode = 1;
} else if (mode === '--status') {
  console.log(JSON.stringify(load(), null, 2));
} else if (mode === '--uninstall') {
  editSettings(false); fs.rmSync(TARGET, { force: true }); console.log('Removed. Counts stay in ' + STATE);
} else {
  console.log('Use --install, --status, --sync or --uninstall.');
}
