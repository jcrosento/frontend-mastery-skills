import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnBounded } from '../scripts/run-bounded.mjs';
import { NEEDED, RULE_PATH, check, inspireNote, planFor, readProject, ruleText, setup, skillsPath } from '../skills/fe-master/scripts/project.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const skillsDir = join(root, 'skills');
const script = join(skillsDir, 'fe-master/scripts/project.mjs');
const front = name => readFileSync(join(skillsDir, name, 'SKILL.md'), 'utf8').match(/description: "(.*)"/)[1];

function project(pkg, files = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'fe-project-'));
  if (pkg) writeFileSync(join(dir, 'package.json'), JSON.stringify(pkg));
  for (const [path, text] of Object.entries(files)) { mkdirSync(dirname(join(dir, path)), { recursive: true }); writeFileSync(join(dir, path), text); }
  return dir;
}

test('day to day: the phrases are where an agent will meet them, and everything the rule names exists', () => {
  assert.match(front('fe-master'), /improve this project/i, 'fe-master must be picked for "Improve this project"');
  assert.match(front('fe-pinterest'), /Pinterest board/, 'fe-pinterest must be picked for "Pinterest board"');
  const rule = ruleText('.agents/skills');
  assert.match(rule, /^---\ndescription: .+\nalwaysApply: true\n---\n/, 'Cursor applies a rule to every chat only with alwaysApply: true');
  assert.match(front('fe-inspire'), /inspiration/i, 'fe-inspire must be picked for "Inspiration"');
  for (const phrase of ['## "Improve this project"', '## "Pinterest board"', '## "Inspiration"']) assert.ok(rule.includes(phrase), phrase);
  assert.equal(rule.includes('{{'), false);
  // The lines that keep a phrase from doing damage. Each is a promise made to the user, so each is pinned.
  for (const promise of [
    'Never commit to the default branch.',
    'UI only. Do not change server code, the database schema, auth, environment values or any network call',
    'You do not grade your own work.',
    'If its number did not move, undo that commit and say so.',
    'Stop here and wait for "approve".',
    'Never open pinterest.com with a script or a browser tool, and never guess a palette by eye',
    'Layout and behaviour do not.',
    'the tools refuse the name `localhost`',
    'Never fetch behance.net or pinterest.com with a script or a browser tool.',
    'do not edit the files to change the verdict',
    'stop until the user says "approve"',
  ]) assert.ok(rule.includes(promise), `the rule lost a promise: ${promise}`);
  const improve = rule.slice(rule.indexOf('## "Improve this project"'), rule.indexOf('## "Pinterest board"'));
  assert.ok(improve.indexOf('project.mjs check') < improve.indexOf('project.mjs brief') && improve.indexOf('project.mjs brief') < improve.indexOf('Tell the user, before editing'), 'check, then brief, then tell, then edit');
  const board = rule.slice(rule.indexOf('## "Pinterest board"'), rule.indexOf('## "Inspiration"'));
  const inspire = rule.slice(rule.indexOf('## "Inspiration"'));
  assert.ok(inspire.indexOf('inspire.py doctor') < inspire.indexOf('inspire.py collect') && inspire.indexOf('inspire.py collect') < inspire.indexOf('says "approve"') && inspire.indexOf('says "approve"') < inspire.indexOf('inspire.py plan') && inspire.indexOf('inspire.py plan') < inspire.indexOf('inspire.py judge'), 'doctor, collect, approve, plan, then judge the build');
  assert.ok(inspire.indexOf('inspire.py judge') < inspire.indexOf('fe-second-eye'), 'the measured verdict comes before the opinion, and does not replace it');
  assert.ok(board.indexOf('palette.mjs') < board.indexOf('wait for "approve"') && board.indexOf('wait for "approve"') < board.indexOf('layers.mjs colour'), 'nothing is applied before the user approves the guide');
  assert.ok(rule.split('\n').length < 80, 'the rule is loaded in every chat, so it stays short');
  const skills = readdirSync(skillsDir);
  for (const name of new Set(rule.match(/\bfe-[a-z-]+\b/g))) assert.ok(skills.includes(name), `the rule names ${name}, which is not a skill`);
  for (const [, path] of rule.matchAll(/\.agents\/skills\/([\w./-]+\.(?:mjs|md|py))/g)) assert.ok(existsSync(join(skillsDir, path)), `the rule names ${path}, which does not exist`);
  for (const name of NEEDED) assert.ok(skills.includes(name), name);
  for (const name of new Set(rule.match(/\bfe-[a-z-]+\b/g))) assert.ok(NEEDED.includes(name), `check must look for ${name}, because the rule uses it`);
});

test('day to day: the project is read from its files, and a backend is guarded before anything else', () => {
  const empty = project(null);
  const site = project({ name: 'inn', scripts: { dev: 'astro dev' }, devDependencies: { astro: '5' } });
  const app = project({ name: 'ledger', scripts: { dev: 'vite --port 5199', test: 'vitest run' }, dependencies: { react: '19', 'drizzle-orm': '1' }, devDependencies: { vite: '6' } }, { 'server/index.ts': '', 'design/layers/home/spec.json': '{}', 'design/layers/draft/spec.draft.json': '{}' });
  try {
    assert.equal(readProject(empty).empty, true);
    assert.equal(planFor(readProject(empty), 's').length, 1, 'nothing to measure in an empty folder');
    writeFileSync(join(empty, 'index.html'), '<!doctype html>');
    const plain = readProject(empty);
    assert.deepEqual([plain.empty, plain.framework, plain.profile, plain.dev.url], [false, 'plain HTML', 'site', 'http://127.0.0.1:3000'], 'plain files are a site that can be served');
    const s = readProject(site);
    assert.deepEqual([s.profile, s.framework, s.dev.url, s.backend.length], ['site', 'Astro', 'http://127.0.0.1:4321', 0]);
    const sitePlan = planFor(s, '.agents/skills');
    assert.equal(sitePlan.some(step => /fe-guard/.test(step)), false);
    assert.ok(sitePlan.some(step => step.includes('node .agents/skills/fe-ux-audit/scripts/ux-audit.mjs http://127.0.0.1:4321/ --device mobile --allow-loopback-fixture')));
    assert.ok(sitePlan.some(step => /do not invent a new look/.test(step)));
    const a = readProject(app);
    assert.deepEqual([a.profile, a.dev.url, a.react, a.tests], ['app', 'http://127.0.0.1:5199', true, true]);
    assert.deepEqual(a.backend, ['package drizzle-orm', 'folder server/']);
    assert.deepEqual(a.has.specs, ['design/layers/home/spec.json'], 'a draft is not an approved look');
    const plan = planFor(a, '.agents/skills');
    const at = pattern => plan.findIndex(step => pattern.test(step));
    assert.ok(at(/Set up fe-guard first/) > -1 && at(/Set up fe-guard first/) < at(/app-map\.mjs/) && at(/app-map\.mjs/) < at(/npm test/) && at(/npm test/) < at(/Start the app/), plan.join('\n'));
    assert.ok(plan.some(step => step.includes('layers.mjs gate http://127.0.0.1:5199 --spec design/layers/home/spec.json')));
    assert.deepEqual(planFor(a, 'x'), planFor(readProject(app), 'x'), 'the same project gives the same steps');
    for (const steps of [plan, sitePlan, planFor(plain, 's')]) assert.doesNotMatch(steps.join(' '), /https?:\/\/localhost/, 'the tools refuse the name localhost, so no step may print it as an address');
    for (const [, skill, file] of plan.join('\n').matchAll(/\.agents\/skills\/([\w-]+)\/scripts\/([\w.-]+)/g)) assert.ok(existsSync(join(skillsDir, skill, 'scripts', file)), `${skill}/${file}`);
  } finally { for (const dir of [empty, site, app]) rmSync(dir, { recursive: true, force: true }); }
});

test('day to day: a site of plain pages with a booking backend, its own rules and a written design system is read for what it is', () => {
  const tours = project(null, { 'index.html': '<!doctype html>', 'tours/index.html': '<!doctype html>', 'functions/api/pay.js': '', 'apps-script/Code.gs': '', 'AGENTS.md': '# Rules', 'DESIGN.md': '# Design', 'assets/css/style.css': 'a{color:#0a6e7c}' });
  const bare = project(null, { 'index.html': '<!doctype html>', 'functions/api/pay.js': '' });
  try {
    const read = readProject(tours);
    assert.deepEqual([read.framework, read.profile, read.has.design, read.has.rules], ['plain HTML', 'app', 'DESIGN.md', ['AGENTS.md']]);
    assert.deepEqual(read.backend, ['folder functions/', 'folder apps-script/']);
    const plan = planFor(read, '.agents/skills');
    const at = pattern => plan.findIndex(step => pattern.test(step));
    assert.equal(at(/app-map\.mjs --strict/), -1, 'the route reader finds nothing on plain pages and exits 2, so it must not be a step');
    assert.ok(at(/every folder with an index\.html is a page/) > -1, plan.join('\n'));
    assert.ok(at(/own rules \(AGENTS\.md\)/) > -1 && at(/own rules/) < at(/UI only/) && at(/written down in DESIGN\.md/) > -1 && at(/written down in DESIGN\.md/) < at(/Start the app/), 'the project\'s rules and its look are read before anything is opened');
    assert.ok(at(/is not a UI finding/) > at(/ux-audit\.mjs/), 'a backend that is not running is named right after the audit that will trip on it');
    assert.equal(at(/No approved look yet/), -1, 'a written design system is an approved look');
    assert.ok(at(/DESIGN\.md is the approved look/) > -1);
    const plainPlan = planFor(readProject(bare), 's');
    assert.ok(plainPlan.some(step => /No approved look yet/.test(step)) && !plainPlan.some(step => /written down|own rules/.test(step)), 'nothing is claimed that the files do not show');
  } finally { for (const dir of [tours, bare]) rmSync(dir, { recursive: true, force: true }); }
});

test('day to day: a workspace, another package manager and a product served by another stack are each read for what they are', async () => {
  const mono = project({ name: 'mono', private: true, workspaces: { packages: ['apps/*', 'packages/*'] }, scripts: { dev: 'turbo dev' } }, {
    'pnpm-lock.yaml': '', 'pnpm-workspace.yaml': 'packages:\n  - "apps/*"\n  - \'tools/site\'\n',
    'apps/web/package.json': JSON.stringify({ name: 'web', scripts: { dev: 'next dev -p 3100', test: 'vitest' }, dependencies: { next: '15', react: '19', '@prisma/client': '6' } }),
    'apps/api/package.json': JSON.stringify({ name: 'api', dependencies: { hono: '4' } }),
    'packages/ui/package.json': JSON.stringify({ name: 'ui', dependencies: { react: '19' } }),
    'apps/broken/package.json': 'not json',
  });
  const yarn = project({ name: 'shop', scripts: { dev: 'vite' }, devDependencies: { vite: '6' } }, { 'yarn.lock': '' });
  const laravel = project({ name: 'crm', scripts: { dev: 'vite' }, devDependencies: { vite: '6' } }, { artisan: '#!/usr/bin/env php', 'index.html': '<!doctype html>' });
  const split = project(null, { 'frontend/package.json': JSON.stringify({ name: 'fe', scripts: { dev: 'vite' }, devDependencies: { vite: '6' } }), 'backend/main.py': '' });
  try {
    const one = readProject(mono);
    assert.deepEqual(one.fronts, [{ path: 'apps/web', framework: 'Next.js' }], 'a package with no framework, or one that cannot be read, is not a front end');
    assert.deepEqual(planFor(one, '.agents/skills'), ['This folder is a workspace and its front end is in apps/web (Next.js). Run the brief from there and follow those steps: cd apps/web && node ../../.agents/skills/fe-master/scripts/project.mjs brief']);
    assert.match(planFor(one, '/opt/skills')[0], /cd apps\/web && node \/opt\/skills\/fe-master/);
    const web = readProject(join(mono, 'apps', 'web'));
    assert.deepEqual([web.manager, web.dev.command, web.dev.url, web.profile], ['pnpm', 'pnpm dev', 'http://127.0.0.1:3100', 'app']);
    assert.ok(planFor(web, 's').some(step => step.startsWith('pnpm test  on the untouched branch')));
    mkdirSync(join(mono, 'tools', 'site'), { recursive: true }); writeFileSync(join(mono, 'tools', 'site', 'package.json'), JSON.stringify({ devDependencies: { astro: '5' } }));
    const two = planFor(readProject(mono), 's');
    assert.equal(two.length, 1);
    assert.match(two[0], /more than one front end: apps\/web \(Next\.js\), tools\/site \(Astro\)\. Ask the user which one to improve/);
    const brief = await spawnBounded(process.execPath, [script, 'brief'], { cwd: mono, timeoutMs: 30_000 });
    assert.match(brief.stdout, /^ {2}workspace apps\/web \(Next\.js\), tools\/site \(Astro\)$/m);
    assert.doesNotMatch(brief.stdout, /runs with/);

    assert.deepEqual([readProject(yarn).manager, readProject(yarn).dev.command], ['yarn', 'yarn dev']);
    const php = readProject(laravel); const steps = planFor(php, 's');
    assert.deepEqual([php.framework, php.profile, php.dev.command, php.dev.url], ['Laravel', 'app', 'php artisan serve', 'http://127.0.0.1:8000'], 'the asset server is not the address where the screens are');
    assert.ok(steps.some(step => step.includes('ux-audit.mjs http://127.0.0.1:8000/')) && steps.some(step => /README names another command or port/.test(step)));
    assert.equal(steps.some(step => /app-map/.test(step)), false, 'the route reader is for JavaScript projects');
    assert.ok(steps.findIndex(step => /UI only/.test(step)) < steps.findIndex(step => /Start the app/.test(step)));

    const halves = readProject(split);
    assert.deepEqual(halves.fronts, [{ path: 'frontend', framework: 'Vite' }], 'a front end beside a back end is found without a root package.json');
    assert.match(planFor(halves, '.agents/skills')[0], /cd frontend && node \.\.\/\.agents\/skills\/fe-master/);
  } finally { for (const dir of [mono, yarn, laravel, split]) rmSync(dir, { recursive: true, force: true }); }
});

test('day to day: setup writes the rule once, keeps private folders out of git, and never replaces a rule it did not write', () => {
  const dir = project({ name: 'x' }, { '.gitignore': 'node_modules/\ndesign/reports/' });
  try {
    assert.deepEqual(setup(dir, { skillsDir: join(dir, '.agents/skills') }).wrote, [RULE_PATH, '.gitignore']);
    const rule = readFileSync(join(dir, RULE_PATH), 'utf8');
    assert.ok(rule.includes('node .agents/skills/fe-master/scripts/project.mjs check'), 'paths are written as typed from the project root');
    assert.equal(readFileSync(join(dir, '.gitignore'), 'utf8'), "node_modules/\ndesign/reports/\n# front-end skills: scan output, saved pins, saved pages and the scripts' own packages stay out of git\ndesign/pins/\ndesign/saved/\n.agents/node_modules/\n");
    assert.deepEqual(setup(dir, { skillsDir: join(dir, '.agents/skills') }).wrote, []);
    writeFileSync(join(dir, RULE_PATH), 'my own rule');
    assert.equal(setup(dir).ok, false);
    assert.equal(readFileSync(join(dir, RULE_PATH), 'utf8'), 'my own rule');
    assert.equal(setup(dir, { force: true }).ok, true);
    assert.match(skillsPath(dir, join(dir, '.cursor/skills')), /^\.cursor\/skills$/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('day to day: check says NOT READY with the line to run, and READY only when the browser starts and the installed scripts pass', { timeout: 240_000 }, async () => {
  const dir = project({ name: 'x' });
  const bare = join(dir, '.agents/skills'); mkdirSync(join(bare, 'fe-master'), { recursive: true }); writeFileSync(join(bare, 'fe-master/SKILL.md'), 'x');
  try {
    const lines = await check(dir, { skillsDir: bare });
    const failed = lines.filter(([, ok]) => !ok);
    assert.ok(failed.some(([name, , fix]) => /skills the phrases use/.test(name) && fix.includes('npx skills add jcrosento/frontend-mastery-skills') && fix.includes('fe-layers')));
    assert.ok(failed.some(([name, , fix]) => /playwright/.test(name) && fix.includes('npm i --prefix .agents playwright axe-core')));
    assert.ok(failed.some(([name, , fix]) => /rule/.test(name) && fix.endsWith('project.mjs setup')));

    // The real skills, a current rule: every line must hold, including a real browser start and each script's own checks.
    setup(dir);
    const ready = await check(dir);
    assert.deepEqual(ready.filter(([, ok]) => !ok), []);
    assert.ok(ready.some(([name]) => name === 'the browser starts') && ready.filter(([name]) => /passes its own checks/.test(name)).length === 3);
    const cli = await spawnBounded(process.execPath, [script, 'check', '--quick'], { cwd: dir, timeoutMs: 60_000 });
    assert.equal(cli.code, 0, cli.stdout + cli.stderr);
    assert.match(cli.stdout, /READY {2}"Improve this project" and "Pinterest board" can run here\./);
    writeFileSync(join(dir, RULE_PATH), `${readFileSync(join(dir, RULE_PATH), 'utf8')}\nextra`);
    const stale = await spawnBounded(process.execPath, [script, 'check', '--quick'], { cwd: dir, timeoutMs: 60_000 });
    assert.equal(stale.code, 1, 'a rule that no longer matches the installed skills is not ready');
    const inRepo = await spawnBounded(process.execPath, [script, 'setup'], { cwd: root, timeoutMs: 30_000 });
    assert.equal(inRepo.code, 2, 'setup must not write a rule into the skills repository itself');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('day to day: "Inspiration" is reported beside READY and a missing Python never blocks the other phrases', () => {
  const none = inspireNote(skillsDir, ['no-such-python-here']);
  assert.equal(none.ok, false);
  assert.match(none.line, /^NOTE {3}"Inspiration" needs Python 3\.9 or newer, which was not found here\. The other two phrases are not affected\.$/);
  const bare = mkdtempSync(join(tmpdir(), 'fe-bare-'));
  try { assert.match(inspireNote(bare).line, /fe-inspire is not installed/); } finally { rmSync(bare, { recursive: true, force: true }); }
  const here = inspireNote(skillsDir);
  assert.equal(here.ok, true, here.line);
  assert.match(here.line, /^OK {5}"Inspiration" can run here too \(Python 3\.\d+; \d+\/\d+ selftest checks passed/);
});

test('booking briefs require evidence on both static and backend sites without flagging unrelated pages', () => {
  for (const [files, expected] of [
    [{ 'booking/index.html': '' }, true],
    [{ 'functions/api/pay.js': '', 'assets/js/booking.js': '' }, true],
    [{ 'blog/booking-tips/index.html': '' }, false]
  ]) {
    const dir = project(null, { 'index.html': '<!doctype html>', ...files });
    try {
      const plan = planFor(readProject(dir), '.agents/skills');
      const review = plan.filter(step => step.startsWith('Booking flow:'));
      assert.equal(review.length, Number(expected));
      if (expected) {
        assert.match(review[0], /fixtures for checkout/);
        assert.match(review[0], /mandatory fees/);
        assert.match(review[0], /unknown.*verified paid bookings per eligible session/);
        assert.ok(plan.indexOf(review[0]) < plan.findIndex(step => step.includes('Start the app')));
      }
    } finally { rmSync(dir, { recursive: true, force: true }); }
  }
});
