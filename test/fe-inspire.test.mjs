import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnBounded } from '../scripts/run-bounded.mjs';
import * as js from '../skills/fe-pinterest/scripts/palette-core.mjs';
import { specCss, withColour } from '../skills/fe-layers/scripts/layers-core.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const script = join(root, 'skills/fe-inspire/scripts/inspire.py');

// fe-inspire is the one skill written in Python. Without Python this file fails rather than skips:
// a skipped test would let the skill reach users unchecked.
function findPython() {
  for (const name of ['python3', 'python']) {
    const found = spawnSync(name, ['-c', 'import sys; print("%d.%d" % sys.version_info[:2])'], { encoding: 'utf8' });
    const [major, minor] = String(found.stdout || '').trim().split('.').map(Number);
    if (found.status === 0 && (major > 3 || (major === 3 && minor >= 9))) return name;
  }
  return null;
}
const python = findPython();
const env = { ...process.env, PYTHONDONTWRITEBYTECODE: '1', FE_SCAN_STAMP: '2026-01-01' };
for (const name of ['PINTEREST_ACCESS_TOKEN', 'PINTEREST_APP_ID', 'PINTEREST_APP_SECRET', 'PINTEREST_REFRESH_TOKEN', 'FE_INSPIRE_API_BASE']) delete env[name];
const run = (args, options = {}) => spawnBounded(python, args, { cwd: root, env, timeoutMs: 170_000, ...options });

function pipe(args, input) {
  return new Promise((done, fail) => {
    const child = spawn(python, args, { cwd: join(root, 'test/python'), env, stdio: ['pipe', 'pipe', 'pipe'] });
    let out = ''; let err = '';
    child.stdout.on('data', chunk => { out += chunk; }); child.stderr.on('data', chunk => { err += chunk; });
    child.on('error', fail);
    child.on('close', code => (code === 0 ? done(out) : fail(new Error(`python exited ${code}: ${err.slice(-600)}`))));
    child.stdin.end(input);
  });
}

// The same numbers every run, so a failure can be found again.
function seeded(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function makeBoards() {
  const rand = seeded(20261130); const int = (lo, hi) => lo + Math.floor(rand() * (hi - lo + 1));
  const pin = (i, parts) => ({ file: `ref-${String(i).padStart(2, '0')}`, colours: parts.map(([rgb, w]) => ({ rgb, w, pin: i })) });
  const calm = Array.from({ length: 8 }, (_, i) => pin(i, [[[238, 230, 216], 0.6], [[196, 98 + i, 59], 0.2], [[46, 32, 24], 0.15], [[138, 154, 123], 0.05]]));
  const boards = [
    calm,
    [...calm.slice(0, 4), ...Array.from({ length: 4 }, (_, i) => pin(i + 4, [[[12, 10, 30], 0.8], [[0, 255, 200], 0.2]]))],
    calm.slice(0, 3),
    Array.from({ length: 7 }, (_, i) => pin(i, [[[240, 240, 238], 0.7], [[30, 30, 32], 0.3]])),
    Array.from({ length: 12 }, (_, i) => pin(i, [[[18, 20, 28], 0.7], [[60 + i, 120, 220], 0.2], [[230, 230, 235], 0.1]])),
  ];
  for (let b = 0; b < 120; b++) {
    const base = Array.from({ length: int(1, 5) }, () => [int(0, 255), int(0, 255), int(0, 255)]);
    boards.push(Array.from({ length: int(4, 30) }, (_, i) => {
      const weights = Array.from({ length: int(1, 5) }, () => rand() + 0.01); const total = weights.reduce((sum, w) => sum + w, 0);
      return pin(i, weights.map(w => [rand() < 0.7 ? base[int(0, base.length - 1)].map(v => Math.max(0, Math.min(255, v + int(-18, 18)))) : [int(0, 255), int(0, 255), int(0, 255)], w / total]));
    }));
  }
  return boards;
}
function makePictures() {
  const rand = seeded(7); const int = (lo, hi) => lo + Math.floor(rand() * (hi - lo + 1));
  return Array.from({ length: 10 }, (_, n) => {
    const bands = Array.from({ length: int(1, 6) }, () => [int(0, 255), int(0, 255), int(0, 255)]);
    const rgba = [];
    for (let y = 0; y < 48; y++) for (let x = 0; x < 32; x++) {
      const band = bands[Math.floor(y / 48 * bands.length)];
      rgba.push(...band.map(v => Math.max(0, Math.min(255, v + int(-6, 6)))), n === 3 && x < 8 ? 0 : 255); // picture 3 has a see-through edge
    }
    return rgba;
  });
}

// Deep equality that lets the last digits of a float differ: the two languages round the same sums differently.
function differences(a, b, path = '') {
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) <= 1e-9 ? [] : [`${path}: ${a} vs ${b}`];
  if (Array.isArray(a) && Array.isArray(b)) return a.length !== b.length ? [`${path}: ${a.length} items vs ${b.length}`] : a.flatMap((item, i) => differences(item, b[i], `${path}[${i}]`));
  if (a && b && typeof a === 'object' && typeof b === 'object') {
    const keys = Object.keys(a); const other = Object.keys(b);
    return keys.join() !== other.join() ? [`${path}: keys ${keys} vs ${other}`] : keys.flatMap(key => differences(a[key], b[key], `${path}.${key}`));
  }
  return a === b ? [] : [`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`];
}

test('fe-inspire: Python 3.9 or newer is here to test with', () => {
  assert.ok(python, 'python3 (3.9 or newer) was not found. fe-inspire is written in Python; install it to run this gate.');
});

test('fe-inspire: its own Python tests pass', { skip: !python }, async () => {
  const result = await run(['-B', '-m', 'unittest', 'discover', '-s', 'test/python', '-p', 'test_*.py']);
  assert.equal(result.code, 0, `${result.stdout}\n${result.stderr}`.slice(-3000));
  const ran = Number((result.stderr.match(/Ran (\d+) tests/) || [])[1]);
  assert.ok(ran >= 100, `expected the whole suite to run, saw ${ran} tests`);
});

test('fe-inspire: the Python colour engine gives the same answer as fe-pinterest, value for value', { skip: !python }, async () => {
  const boards = makeBoards(); const pictures = makePictures();
  const py = JSON.parse(await pipe(['-B', 'parity.py'], JSON.stringify({ boards, pictures })));

  for (const [name, value] of Object.entries(py.constants)) assert.equal(value, js[name], `${name} differs between the two engines`);

  const verdicts = {}; const bad = [];
  boards.forEach((pins, n) => {
    const result = js.boardPalette(pins.map(p => ({ file: p.file, colours: p.colours.map(c => ({ lab: js.rgbToOklab(c.rgb), w: c.w, pin: c.pin })) })));
    verdicts[result.verdict] = (verdicts[result.verdict] || 0) + 1;
    const found = differences(JSON.parse(JSON.stringify(result)), py.boards[n].result, 'result');
    if (result.status !== 2) found.push(...differences(js.proposedTokens(result).color, py.boards[n].tokens.color, 'tokens.color'));
    // fe-pinterest ends its report with a VERDICT line; fe-inspire leaves that to its judge, except when there are too few.
    const report = js.formatReport('board', result);
    if ((result.status === 2 ? report : report.split('\nVERDICT')[0]) !== py.boards[n].report) found.push('the printed report differs');
    if (found.length) bad.push(`board ${n}: ${found.slice(0, 3).join('; ')}`);
  });
  assert.deepEqual(bad, [], bad.slice(0, 5).join('\n'));
  for (const verdict of ['COHERENT', 'MIXED', 'TOO FEW']) assert.ok(verdicts[verdict] > 0, `the boards must include a ${verdict} one, or that path is not compared`);

  pictures.forEach((rgba, n) => {
    const found = differences(JSON.parse(JSON.stringify(js.pinColours(rgba, n))), py.pictures[n], `picture ${n}`);
    assert.deepEqual(found, [], found.slice(0, 3).join('; '));
  });
  assert.ok(py.pictures.every(list => list.length > 0), 'every picture gave colours');
});

test('fe-inspire: a guide collected in Python is read unchanged by fe-layers, and thin evidence is called THIN', { skip: !python }, async () => {
  const dir = mkdtempSync(join(tmpdir(), 'fe-inspire-'));
  try {
    // The made-up saved pages the skill ships for its own checks, written out the way a browser saves them.
    const made = await run(['-B', '-c', [
      'import os, sys', `sys.path.insert(0, ${JSON.stringify(join(root, 'skills/fe-inspire/scripts'))})`,
      'from inspire_lib import samples',
      'owners = ["Ana Reyes", "Ben Cruz", "Cy Lim", "Dee Tan"]',
      'os.makedirs("saved")',
      'for n in range(8):',
      '    open("saved/p%d.html" % n, "w", encoding="utf-8").write(samples.behance_page("new" if n % 2 else "old", n, owner=owners[n % 4]))',
    ].join('\n')], { cwd: dir });
    assert.equal(made.code, 0, made.stderr);
    const collected = await run(['-B', script, 'collect', '--name', 'Clay Studio', '--behance', 'saved'], { cwd: dir });
    const out = `${collected.stdout}\n${collected.stderr}`;
    // The pages were saved without their pictures, so each project gives only the colours its page lists.
    // That is enough to write a guide and not enough to trust it: the judge must say THIN, not READY.
    assert.match(collected.stdout, /READ 8 Behance projects from 8 saved pages\./, out.slice(-1500));
    assert.match(collected.stdout, /\nCHECK pass  the look comes from more than one designer  8 Behance projects by 4 designers/);
    assert.match(collected.stdout, /\nCHECK fail  colour was measured from the pictures  8 of 8 references gave one listed colour only/);
    assert.match(collected.stdout, /\nVERDICT THIN  /, out.slice(-1500));
    assert.match(collected.stdout, /\nNEXT .+\n?$/, 'the last line tells the agent what to do next');
    assert.equal(collected.code, 1, 'the exit status is the verdict');

    const guide = join(dir, 'design/style-guide/clay-studio');
    assert.deepEqual(readdirSync(guide).sort(), ['inspiration.json', 'palette.json', 'style-guide.md', 'tokens.proposed.json']);
    const tokens = JSON.parse(readFileSync(join(guide, 'tokens.proposed.json'), 'utf8'));
    const spec = withColour({ name: 'clay', colour: { palette: ['#000000'] } }, tokens);
    for (const role of ['canvas', 'surface', 'border', 'text', 'text-muted', 'accent', 'on-accent']) assert.match(spec.colour.roles[role], /^#[0-9a-f]{6}$/, role);
    assert.match(specCss(spec), /--color-canvas: #[0-9a-f]{6};/);

    const judged = await run(['-B', script, 'judge', guide], { cwd: dir });
    assert.equal(judged.stdout.match(/\nVERDICT (\w+)/)[1], collected.stdout.match(/\nVERDICT (\w+)/)[1], 'judging the files again gives the verdict collect gave');

    const walk = folder => readdirSync(folder).flatMap(name => (statSync(join(folder, name)).isDirectory() ? walk(join(folder, name)) : [join(folder, name)]));
    assert.equal(walk(dir).some(path => /__pycache__|\.pyc$/.test(path)), false, 'no bytecode is left in the project');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('fe-inspire: the skill tells an agent only things that are true of the script', { skip: !python }, async () => {
  const skill = readFileSync(join(root, 'skills/fe-inspire/SKILL.md'), 'utf8');
  const help = (await run(['-B', script, '--help'])).stdout;
  for (const [, command] of skill.matchAll(/inspire\.py ([a-z]+)/g)) assert.match(help, new RegExp(`\\b${command}\\b`), `SKILL.md names "inspire.py ${command}", which the script does not have`);
  const collectHelp = (await run(['-B', script, 'collect', '--help'])).stdout + (await run(['-B', script, 'judge', '--help'])).stdout + (await run(['-B', script, 'plan', '--help'])).stdout;
  for (const [flag] of skill.matchAll(/--[a-z][a-z-]+/g)) assert.ok(collectHelp.includes(flag), `SKILL.md names ${flag}, which no command takes`);
  for (const promise of [
    'Never open pinterest.com with a script or a browser tool.',
    'Never fetch behance.net with a script or a browser tool',
    'No pin id, title, link, picture address or picture is written',
    'Stop here and wait for "approve".',
    'You do not grade your own work.',
    'Layout and behaviour do not',
  ]) assert.ok(skill.includes(promise), `the skill lost a promise: ${promise}`);
  // The honesty section stays until someone has run it on the real thing and says so here.
  assert.match(skill, /tested against a stand-in, not a live account/);
  assert.match(skill, /tested on made-up pages/);

  const selftest = await run(['-B', script, '--selftest']);
  assert.equal(selftest.code, 0, selftest.stdout.slice(-1500));
  assert.doesNotMatch(selftest.stdout, /^FAIL /m);

  // No script in this skill may name a way to open Behance or Pinterest's website.
  const lib = join(root, 'skills/fe-inspire/scripts/inspire_lib');
  for (const file of readdirSync(lib).filter(name => name.endsWith('.py') && name !== 'samples.py')) {
    const code = readFileSync(join(lib, file), 'utf8');
    assert.doesNotMatch(code, /import (requests|selenium|playwright|httpx|bs4|scrapy)|from (requests|selenium|playwright|httpx|bs4|scrapy)/, `${file} must stay on the standard library`);
  }
  // The Behance reader cannot open a connection: it imports nothing that could.
  const behance = readFileSync(join(lib, 'behance.py'), 'utf8');
  assert.doesNotMatch(behance, /^\s*(?:import|from)\s+(?:urllib|http|socket|ssl|ftplib|subprocess)\b/m, 'behance.py must not reach the network');
  assert.doesNotMatch(behance, /from \.net\b|from \. import [^\n]*\bnet\b/, 'behance.py must not use the network client');
  // Every client the scripts build is limited to Pinterest's API and its picture host.
  const clients = ['cli.py', 'pinterest.py'].flatMap(file => [...readFileSync(join(lib, file), 'utf8').matchAll(/Http\(allowed=\[([^\]]*)\]/g)].map(match => match[1]));
  assert.ok(clients.length >= 2, 'the clients were found to check');
  for (const allowed of clients) for (const host of allowed.split(',').map(text => text.trim()).filter(Boolean)) assert.ok(['pinterest.API_HOST', 'pinterest.IMAGE_HOST', 'API_HOST', 'IMAGE_HOST'].includes(host), `a client allows a host that is not Pinterest's: ${host}`);
  assert.equal(existsSync(join(lib, '__pycache__')), false, 'bytecode must not be left in the repository');
});
