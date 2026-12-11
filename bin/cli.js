#!/usr/bin/env node
'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { execFileSync } = require('child_process');

const PKG_ROOT = path.resolve(__dirname, '..');
const RECORD_NAME = '.zagent-kit-install.json';
const VERSION = JSON.parse(fs.readFileSync(path.join(PKG_ROOT, 'package.json'), 'utf8')).version;

const HELP = `zagent-setup-kit ${VERSION}

Usage:
  zagent-setup-kit install [--target <dir>] [--apply] [--force]
  zagent-setup-kit uninstall [--target <dir>]
  zagent-setup-kit status [--target <dir>]
  zagent-setup-kit --version
  zagent-setup-kit --help

install   Copies templates, rules, skills, agents and kb into the target
          (default ~/.claude). Dry-run by default; pass --apply to write.
          Takes a timestamped tar.gz backup of the target first. Existing
          differing files are skipped unless --force.
uninstall Deletes exactly the files recorded at install time, but only if
          their sha256 still matches; user-modified files are left alone.
status    Shows the install record and drift since install.
`;

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--target') args.target = argv[++i];
    else if (a === '--apply') args.apply = true;
    else if (a === '--force') args.force = true;
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--version' || a === '-v') args.version = true;
    else if (a === '--help' || a === '-h') args.help = true;
    else args._.push(a);
  }
  return args;
}

function targetDir(args) {
  return path.resolve(args.target || path.join(os.homedir(), '.claude'));
}

function sha256(file) {
  return crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
}

function walk(dir, base, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) { if (entry.name !== '__pycache__' && entry.name !== '.git') walk(full, base, out); }
    else if (entry.isFile()) out.push(path.relative(base, full));
  }
  return out;
}

function plan(target) {
  const groups = [
    { name: 'CLAUDE.md', src: path.join(PKG_ROOT, 'templates', 'CLAUDE.md'), dest: path.join(target, 'CLAUDE.md'), onlyIfMissing: true },
    { name: 'rules', src: path.join(PKG_ROOT, 'templates', 'rules'), dest: path.join(target, 'rules') },
    { name: 'skills', src: path.join(PKG_ROOT, 'templates', 'skills'), dest: path.join(target, 'skills') },
    { name: 'agents', src: path.join(PKG_ROOT, 'templates', 'agents'), dest: path.join(target, 'agents') },
    { name: 'mcp', src: path.join(PKG_ROOT, 'templates', 'mcp'), dest: path.join(target, 'mcp') },
    { name: 'kb', src: path.join(PKG_ROOT, 'kb'), dest: path.join(target, 'kb') }
  ];
  const files = [];
  for (const g of groups) {
    if (g.onlyIfMissing) {
      files.push({ group: g.name, rel: path.basename(g.dest), src: g.src, dest: g.dest, onlyIfMissing: true });
    } else {
      for (const rel of walk(g.src, g.src, [])) {
        files.push({ group: g.name, rel: path.join(g.name, rel), src: path.join(g.src, rel), dest: path.join(g.dest, rel) });
      }
    }
  }
  return files;
}

function classify(file, force) {
  if (!fs.existsSync(file.dest)) return 'install';
  if (file.onlyIfMissing) return 'skip-exists';
  if (sha256(file.src) === sha256(file.dest)) return 'identical';
  return force ? 'overwrite' : 'skip-differs';
}

function backup(target) {
  if (!fs.existsSync(target)) return null;
  const dir = path.join(os.homedir(), '.claude-backups');
  fs.mkdirSync(dir, { recursive: true });
  const ts = new Date().toISOString().replace(/[:.]/g, '-');
  const archive = path.join(dir, `claude-backup-${ts}.tar.gz`);
  execFileSync('tar', ['-czf', archive, '-C', path.dirname(target), path.basename(target)]);
  return archive;
}

function printTable(rows) {
  const headers = ['ACTION', 'FILE'];
  const widths = [headers[0].length, headers[1].length];
  for (const r of rows) {
    widths[0] = Math.max(widths[0], r[0].length);
    widths[1] = Math.max(widths[1], r[1].length);
  }
  const line = (cells) => cells.map((c, i) => c.padEnd(widths[i])).join('  ').trimEnd();
  console.log(line(headers));
  console.log(line(widths.map((w) => '-'.repeat(w))));
  for (const r of rows) console.log(line(r));
}

function cmdInstall(args) {
  const target = targetDir(args);
  const files = plan(target);
  const rows = [];
  const toWrite = [];
  for (const f of files) {
    const action = classify(f, args.force);
    rows.push([action, f.rel]);
    if (action === 'install' || action === 'overwrite') toWrite.push(f);
  }
  const mode = args.apply ? 'APPLY' : 'DRY-RUN (pass --apply to write)';
  console.log(`zagent-setup-kit install -> ${target}  [${mode}]`);
  printTable(rows);
  const counts = {};
  for (const r of rows) counts[r[0]] = (counts[r[0]] || 0) + 1;
  console.log('Summary: ' + Object.entries(counts).map(([k, v]) => `${k}=${v}`).join(' '));
  if (!args.apply) {
    console.log('Nothing was written.');
    return;
  }
  if (toWrite.length === 0) {
    console.log('Nothing to write.');
    return;
  }
  const archive = backup(target);
  if (archive) console.log(`Backup: ${archive}`);
  const record = { version: VERSION, timestamp: new Date().toISOString(), files: [] };
  for (const f of toWrite) {
    fs.mkdirSync(path.dirname(f.dest), { recursive: true });
    fs.copyFileSync(f.src, f.dest);
    if (path.basename(f.src) === 'kb') fs.chmodSync(f.dest, 0o755);
    record.files.push({ path: f.rel, sha256: sha256(f.dest) });
  }
  const recordPath = path.join(target, RECORD_NAME);
  let previous = null;
  if (fs.existsSync(recordPath)) {
    try { previous = JSON.parse(fs.readFileSync(recordPath, 'utf8')); } catch { previous = null; }
  }
  const merged = new Map();
  for (const e of (previous && previous.files) || []) merged.set(e.path, e);
  for (const e of record.files) merged.set(e.path, e);
  record.files = [...merged.values()];
  fs.writeFileSync(recordPath, JSON.stringify(record, null, 2) + '\n');
  console.log(`Installed ${toWrite.length} file(s). Record: ${recordPath}`);
}

function cmdUninstall(args) {
  const target = targetDir(args);
  const recordPath = path.join(target, RECORD_NAME);
  if (!fs.existsSync(recordPath)) {
    console.log(`No install record at ${recordPath}; nothing to uninstall.`);
    process.exitCode = 1;
    return;
  }
  const record = JSON.parse(fs.readFileSync(recordPath, 'utf8'));
  const removed = [];
  const modified = [];
  const missing = [];
  for (const entry of record.files) {
    const full = path.join(target, entry.path);
    if (!fs.existsSync(full)) { missing.push(entry.path); continue; }
    if (sha256(full) !== entry.sha256) { modified.push(entry.path); continue; }
    fs.unlinkSync(full);
    removed.push(entry.path);
  }
  console.log(`Removed ${removed.length} file(s):`);
  for (const p of removed) console.log(`  - ${p}`);
  if (modified.length) {
    console.log(`Left alone (modified since install), ${modified.length}:`);
    for (const p of modified) console.log(`  ! ${p}`);
  }
  if (missing.length) {
    console.log(`Already missing, ${missing.length}:`);
    for (const p of missing) console.log(`  ? ${p}`);
  }
  if (removed.length) fs.unlinkSync(recordPath);
  console.log(removed.length ? 'Install record deleted.' : 'Install record kept (nothing removed).');
}

function cmdStatus(args) {
  const target = targetDir(args);
  const recordPath = path.join(target, RECORD_NAME);
  console.log(`Target: ${target}`);
  if (!fs.existsSync(recordPath)) {
    console.log('Not installed (no ' + RECORD_NAME + ').');
    return;
  }
  const record = JSON.parse(fs.readFileSync(recordPath, 'utf8'));
  console.log(`Installed: version ${record.version} at ${record.timestamp}, ${record.files.length} file(s)`);
  const rows = [];
  let drift = 0;
  for (const entry of record.files) {
    const full = path.join(target, entry.path);
    let state;
    if (!fs.existsSync(full)) state = 'missing';
    else if (sha256(full) !== entry.sha256) state = 'modified';
    else state = 'ok';
    if (state !== 'ok') drift++;
    rows.push([state, entry.path]);
  }
  printTable(rows);
  console.log(drift === 0 ? 'No drift.' : `${drift} file(s) drifted.`);
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.version) { console.log(VERSION); return; }
  if (args.help || args._.length === 0) { console.log(HELP); return; }
  const cmd = args._[0];
  if (cmd === 'install') cmdInstall(args);
  else if (cmd === 'uninstall') cmdUninstall(args);
  else if (cmd === 'status') cmdStatus(args);
  else { console.error(`Unknown command: ${cmd}\n`); console.log(HELP); process.exitCode = 1; }
}

main();