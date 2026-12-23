#!/usr/bin/env node
/*
 * Counts your daily Claude Code prompts, and your daily commits with Claude in private repositories,
 * and shows the numbers on the GitHub profile.
 * Only "date = count" ever leaves this computer: no prompts, no code, no commit messages, no project names.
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
const OWNER = REPO.split('/')[0];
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
const run = (cmd, args) => spawnSync(cmd, args, { encoding: 'utf8', timeout: 15000, windowsHide: true, maxBuffer: 64e6 });
const lines = (r) => { if (r.status !== 0) throw new Error((r.stderr || String(r.error)).trim()); return r.stdout.split('\n').filter(Boolean); };
const load = () => readJson(STATE, { machine: randomBytes(3).toString('hex'), days: {}, sent: '', sentAt: 0 });

/** The project folder, when it is a clone of one of the owner's GitHub repositories. */
function repoOf(folder) {
  const url = run('git', ['-C', folder, 'remote', 'get-url', 'origin']);
  return url.status === 0 ? url.stdout.trim().match(/github\.com[:/](.+?)(?:\.git)?\/?$/)?.[1].toLowerCase() : undefined;
}

/**
 * Commits with Claude per day in the owner's private repositories: those on GitHub plus those still only on this computer.
 * Commit titles are used here to count a commit once, and are never sent. Returns null when GitHub cannot be reached.
 */
function privateCommits(state) {
  try {
    const since = new Date(Date.now() - 366 * 864e5).toISOString(), seen = new Set(), days = {};
    const claude = '(?im)^co-authored-by:.*(claude|anthropic)';
    const add = (date, title) => {
      const key = `${Date.parse(date)} ${title}`;
      if (!seen.has(key)) { seen.add(key); days[day(date)] = (days[day(date)] || 0) + 1; }
    };
    const repos = lines(run('gh', ['api', '--paginate', 'user/repos?visibility=private&affiliation=owner&per_page=100', '--jq', '.[]|select(.fork|not)|.full_name']));
    for (const repo of repos) {
      for (const sha of lines(run('gh', ['api', '--paginate', `repos/${repo}/branches?per_page=100`, '--jq', '.[].commit.sha']))) {
        const found = run('gh', ['api', '--paginate', `repos/${repo}/commits?sha=${sha}&since=${since}&per_page=100`,
          '--jq', `.[]|select(.author.login=="${OWNER}")|select(.commit.message|test("${claude}"))|[.commit.author.date,(.commit.message|split("\n")[0])]|@json`]);
        for (const line of lines(found)) add(...JSON.parse(line));
      }
    }
    const names = new Set(repos.map((r) => r.toLowerCase())), done = new Set();
    for (const folder of state.folders || []) {
      const repo = fs.existsSync(folder) && repoOf(folder);
      if (!names.has(repo) || done.has(folder)) continue;
      done.add(folder);
      const me = run('git', ['-C', folder, 'config', 'user.email']).stdout.trim().toLowerCase();
      const log = run('git', ['-C', folder, 'log', '--branches', `--since=${since}`, '--format=%aI%x1f%s%x1f%ae%x1f%b%x1e']);
      for (const entry of log.status === 0 ? log.stdout.split('\x1e') : []) {
        const [date, title, email, body] = entry.trim().split('\x1f');
        if (body && email.toLowerCase() === me && /^co-authored-by:.*(claude|anthropic)/im.test(body)) add(date, title);
      }
    }
    return days;
  } catch { return null; }
}

/** Remember the git project Claude Code is working in, to find commits that are not pushed yet. Stays on this computer. */
function remember(state, folder) {
  const top = folder && fs.existsSync(folder) && run('git', ['-C', folder, 'rev-parse', '--show-toplevel']);
  const root = top && top.status === 0 && top.stdout.trim();
  if (root && !(state.folders ??= []).includes(root)) state.folders.push(root);
}

function sync(state, force) {
  const usage = Object.entries(state.days).sort().slice(-366).map(([d, n]) => `${d}=${n}`).join(',');
  if (!usage || (!force && (usage === state.sent || Date.now() - state.sentAt < EVERY))) return null;
  state.sentAt = Date.now(); // also throttles retries while offline
  writeJson(STATE, state);
  const found = privateCommits(state); // null: leave the numbers on the profile as they are
  const commits = found && (Object.entries(found).sort().map(([d, n]) => `${d}=${n}`).join(',') || 'none');
  const sent = run('gh', ['workflow', 'run', 'contributions.yml', '-R', REPO, '--ref', 'main', '-f', `machine=${state.machine}`, '-f', `usage=${usage}`,
    ...(commits ? ['-f', `commits=${commits}`] : [])]);
  if (sent.status === 0) { state.sent = usage; state.commits = found ?? state.commits; writeJson(STATE, state); return true; }
  return (sent.error?.code === 'ENOENT' ? 'GitHub CLI (gh) is not installed.' : (sent.stderr || String(sent.error || 'unknown error')).trim());
}

/** Count earlier prompts from the prompt history and the transcripts. They are read on this computer and never sent. */
function history(folders) {
  const days = {}, root = path.join(CLAUDE, 'projects');
  const files = fs.existsSync(root) ? fs.readdirSync(root, { recursive: true }).map(String).filter((f) => f.endsWith('.jsonl')) : [];
  for (const file of files) {
    for (const line of fs.readFileSync(path.join(root, file), 'utf8').split('\n')) {
      const cwd = line.match(/"cwd":("(?:[^"\\]|\\.)*")/); if (cwd) folders.add(JSON.parse(cwd[1]));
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
  if (add) stop.push({ hooks: [{ type: 'command', command: COMMAND, async: true, timeout: 90 }] });
  if (stop.length) hooks.Stop = stop; else delete hooks.Stop;
  if (!Object.keys(hooks).length) delete settings.hooks;
  writeJson(SETTINGS, settings);
}

const mode = process.argv[2];
if (mode === '--hook') {
  try { const s = load(), d = day(); try { remember(s, JSON.parse(fs.readFileSync(0, 'utf8')).cwd); } catch { /* no input */ } s.days[d] = (s.days[d] || 0) + 1; writeJson(STATE, s); sync(s, false); } catch { /* never disturb Claude Code */ }
} else if (mode === '--install') {
  fs.mkdirSync(path.dirname(TARGET), { recursive: true });
  const self = fileURLToPath(import.meta.url);
  if (path.resolve(self) !== path.resolve(TARGET)) fs.copyFileSync(self, TARGET);
  editSettings(true);
  const s = load(), folders = new Set(); for (const [d, n] of Object.entries(history(folders))) s.days[d] = Math.max(s.days[d] || 0, n);
  for (const folder of folders) remember(s, folder);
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
