#!/usr/bin/env node
// Run from the root of the project being worked on:
//   node <skills>/fe-master/scripts/project.mjs setup [--force]   write the always-on Cursor rule; keep private folders out of git
//   node <skills>/fe-master/scripts/project.mjs check             is everything the day-to-day phrases need here, and does it run?
//   node <skills>/fe-master/scripts/project.mjs brief [--json]    what kind of project this is, and the steps "Improve this project" runs
//   node <skills>/fe-master/scripts/project.mjs --selftest
// setup writes .cursor/rules/frontend-mastery.mdc and adds lines to .gitignore. check and brief write nothing.
// Exit 0 ok or READY, 1 NOT READY, 2 could not run.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir, tmpdir } from 'node:os';
import { dirname, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
export const SKILLS_DIR = resolve(HERE, '..', '..');
export const RULE_PATH = join('.cursor', 'rules', 'frontend-mastery.mdc');
const MARK = 'frontend-mastery-skills rule';
const IGNORED = ['design/reports/', 'design/pins/', 'design/saved/', '.agents/node_modules/'];
// The skills the day-to-day phrases reach. A partial install that lacks one of these would stop halfway.
export const NEEDED = ['fe-master', 'fe-scan', 'fe-audit', 'fe-ux-audit', 'fe-responsive', 'fe-guard', 'fe-build', 'fe-foundations', 'fe-system', 'fe-pinterest', 'fe-inspire', 'fe-layers', 'fe-second-eye', 'fe-last-eye', 'fe-memory'];
const INSTALL = 'npx skills add jcrosento/frontend-mastery-skills -a cursor -y';

const BACKEND_PACKAGES = /^(prisma|@prisma\/client|drizzle-orm|mongoose|mongodb|pg|mysql2|better-sqlite3|@neondatabase\/serverless|@supabase\/supabase-js|firebase|firebase-admin|express|fastify|hono|koa|@trpc\/server|next-auth|@auth\/core|@clerk\/.+|lucia|stripe|convex|@vercel\/postgres|@upstash\/redis)$/;
const BACKEND_FOLDERS = ['server', 'api', 'backend', 'prisma', 'supabase', 'drizzle', 'convex', 'functions', 'apps-script', 'app/api', 'pages/api', 'src/app/api', 'src/pages/api', 'src/server'];
const FRAMEWORKS = [['next', 'Next.js', 3000], ['astro', 'Astro', 4321], ['@remix-run/react', 'Remix', 5173], ['nuxt', 'Nuxt', 3000], ['@sveltejs/kit', 'SvelteKit', 5173], ['gatsby', 'Gatsby', 8000], ['vite', 'Vite', 5173], ['react-scripts', 'Create React App', 3000]];

// A product whose screens are not served by a JavaScript dev server. The file that proves it, and how it is usually started.
const OTHER_STACKS = [['manage.py', 'Django', 'python manage.py runserver', 8000], ['artisan', 'Laravel', 'php artisan serve', 8000], ['config/routes.rb', 'Rails', 'bin/rails server', 3000], ['mix.exs', 'Phoenix', 'mix phx.server', 4000]];
// Where a front end usually sits when the root package.json is only the workspace.
const FRONT_FOLDERS = ['web', 'frontend', 'client', 'app', 'site', 'www', 'ui', 'dashboard', 'admin'];
const LOCKS = [['pnpm-lock.yaml', 'pnpm'], ['yarn.lock', 'yarn'], ['bun.lockb', 'bun'], ['bun.lock', 'bun'], ['package-lock.json', 'npm']];

// The package manager whose lock file is here or in a folder above (a workspace keeps one lock at its root).
export function packageManager(root) {
  let folder = resolve(root);
  for (let level = 0; level < 5; level += 1) {
    const hit = LOCKS.find(([file]) => existsSync(join(folder, file)));
    if (hit) return hit[1];
    if (existsSync(join(folder, '.git')) || dirname(folder) === folder) break;
    folder = dirname(folder);
  }
  return 'npm';
}

// The folders of a workspace that hold a front end: [{ path, framework }].
export function frontEnds(root, pkg) {
  const at = (...parts) => join(root, ...parts);
  const patterns = [...(Array.isArray(pkg?.workspaces) ? pkg.workspaces : pkg?.workspaces?.packages || [])];
  if (existsSync(at('pnpm-workspace.yaml'))) for (const line of readFileSync(at('pnpm-workspace.yaml'), 'utf8').split(/\r?\n/)) { const hit = line.match(/^\s*-\s*['"]?([^'"#\s]+)/); if (hit) patterns.push(hit[1]); }
  patterns.push('apps/*', 'packages/*', ...FRONT_FOLDERS);
  const folders = new Set();
  for (const pattern of patterns) {
    const clean = pattern.replace(/^\.\//, '').replace(/\/\*\*?$/, '/*');
    if (clean.startsWith('!') || clean.includes('..')) continue;
    if (clean.endsWith('/*')) { const parent = clean.slice(0, -2); if (!parent.includes('*') && existsSync(at(parent))) for (const entry of readdirSync(at(parent), { withFileTypes: true })) if (entry.isDirectory() && !entry.name.startsWith('.') && entry.name !== 'node_modules') folders.add(`${parent}/${entry.name}`); }
    else if (!clean.includes('*') && existsSync(at(clean))) folders.add(clean);
  }
  const out = [];
  for (const folder of [...folders].sort()) {
    let sub = null; try { sub = JSON.parse(readFileSync(at(folder, 'package.json'), 'utf8')); } catch { continue; }
    const deps = Object.keys({ ...sub.dependencies, ...sub.devDependencies });
    const hit = FRAMEWORKS.find(([name]) => deps.includes(name));
    if (hit) out.push({ path: folder, framework: hit[1] });
  }
  return out;
}

// How the skills folder is written in a command typed from the project root.
export function skillsPath(root, skillsDir = SKILLS_DIR) {
  const rel = relative(resolve(root), skillsDir);
  if (rel && !rel.startsWith('..')) return rel.split(sep).join('/');
  return skillsDir.startsWith(homedir()) ? `~${skillsDir.slice(homedir().length).split(sep).join('/')}` : skillsDir.split(sep).join('/');
}

// Reads the project from its files. Nothing is run.
export function readProject(root) {
  const at = (...parts) => join(root, ...parts);
  let pkg = null; try { pkg = existsSync(at('package.json')) ? JSON.parse(readFileSync(at('package.json'), 'utf8')) : null; } catch { pkg = null; }
  const deps = pkg ? Object.keys({ ...pkg.dependencies, ...pkg.devDependencies }) : [];
  const hit = FRAMEWORKS.find(([name]) => deps.includes(name));
  const other = OTHER_STACKS.find(([file]) => existsSync(at(file)));
  const backend = [...(other ? [`${other[1]} serves the pages`] : []), ...deps.filter(name => BACKEND_PACKAGES.test(name)).map(name => `package ${name}`), ...BACKEND_FOLDERS.filter(folder => existsSync(at(folder))).map(folder => `folder ${folder}/`)];
  const script = pkg?.scripts?.dev ? 'dev' : pkg?.scripts?.start ? 'start' : null;
  const port = Number((String(pkg?.scripts?.[script] || '').match(/(?:--port[= ]|-p |PORT=)(\d{2,5})/) || [])[1]) || (hit ? hit[2] : 3000);
  const plain = !script && !other && existsSync(at('index.html')); // a site of plain files: served as it is, nothing to build
  const manager = packageManager(root); const run = manager === 'npm' || manager === 'bun' ? `${manager} run` : manager;
  const folders = path => (existsSync(at(path)) ? readdirSync(at(path), { withFileTypes: true }).filter(entry => entry.isDirectory()).map(entry => entry.name) : []);
  // A written design system the project already keeps (the open DESIGN.md form). It is the look; nothing here replaces it.
  const design = ['DESIGN.md', 'docs/DESIGN.md', 'docs/design/DESIGN.md', 'design/DESIGN.md'].find(path => existsSync(at(path))) || null;
  const rules = ['AGENTS.md', 'CLAUDE.md'].filter(path => existsSync(at(path)));
  const specs = folders('design/layers').filter(name => existsSync(at('design/layers', name, 'spec.json'))).map(name => `design/layers/${name}/spec.json`);
  // The other stack serves the screens; a "dev" script beside it only builds the assets, so it is not the address to open.
  const dev = other ? { command: other[2], url: `http://127.0.0.1:${other[3]}`, guessed: true } : script ? { command: `${run} ${script}`, url: `http://127.0.0.1:${port}` } : plain ? { command: 'npx --yes serve -l tcp://127.0.0.1:3000 .', url: 'http://127.0.0.1:3000' } : null;
  return {
    empty: !pkg && !plain && !other, name: pkg?.name || null, framework: other ? other[1] : hit ? hit[1] : plain ? 'plain HTML' : null, react: deps.includes('react'),
    profile: backend.length ? 'app' : 'site', backend, manager, other: Boolean(other),
    fronts: hit || other || plain ? [] : frontEnds(root, pkg),
    dev,
    tests: Boolean(pkg?.scripts?.test && !/no test specified/.test(pkg.scripts.test)),
    has: { booking: existsSync(at('assets/js/booking.js')) || existsSync(at('booking/index.html')), specs, design, rules, guides: folders('design/style-guide').map(name => `design/style-guide/${name}`), guard: existsSync(at('design/guard.json')), lessons: existsSync(at('design/LESSONS.md')), rule: existsSync(at(RULE_PATH)) },
  };
}

// The ordered steps for "Improve this project". Every line is a command or a named skill, so two runs do the same thing.
export function planFor(project, skills) {
  if (project.fronts?.length) {
    const from = front => `cd ${front.path} && node ${/^[/~]/.test(skills) ? skills : `${'../'.repeat(front.path.split('/').length)}${skills}`}/fe-master/scripts/project.mjs brief`;
    return [project.fronts.length === 1
      ? `This folder is a workspace and its front end is in ${project.fronts[0].path} (${project.fronts[0].framework}). Run the brief from there and follow those steps: ${from(project.fronts[0])}`
      : `This folder is a workspace with more than one front end: ${project.fronts.map(front => `${front.path} (${front.framework})`).join(', ')}. Ask the user which one to improve, then run the brief from that folder, for example: ${from(project.fronts[0])}`];
  }
  if (project.empty) return ['There is no package.json and no index.html here, so there is nothing to measure yet. Ask the user what to build; a new site starts with fe-master (site profile) and, if they have a reference site, fe-layers read. If a product is here but something else serves it (Flask, Go, .NET), ask the user for the command that starts it and its address: every audit script takes an address.'];
  if (!project.dev) return ['package.json has no "dev" or "start" script, so no screen can be opened. Ask the user how the project is run before anything else.'];
  const url = project.dev.url; const run = (skill, file, rest = '') => `node ${skills}/${skill}/scripts/${file}${rest ? ` ${rest}` : ''}`;
  const steps = [`Read design/LESSONS.md and design/memory/ if they exist (fe-memory), so a past miss is not repeated.`];
  if (project.has.rules?.length) steps.push(`This project has its own rules (${project.has.rules.join(', ')}). Read them first. Where they are stricter than these steps (which files may change, which checks run, who merges), they win.`);
  if (project.has.design) steps.push(`The look is written down in ${project.has.design}. Read it before any change: its tokens, type and "never" list are the look. Add no colour, font, radius or spacing it does not name; a change to the look goes into that file first, on the user's word.`);
  if (project.profile === 'app') {
    steps.push(`Backend found (${project.backend.slice(0, 3).join(', ')}). UI only from here on.`);
    steps.push(project.has.guard ? `${run('fe-guard', 'guard.mjs', '--audit')}  must report no holes.` : 'Set up fe-guard first, in its own commit (design/guard.json from its template), then run guard.mjs --audit. No UI change before this passes.');
    if (project.framework === 'plain HTML') steps.push('The screens are the .html files: index.html is the home page and every folder with an index.html is a page. The route reader (app-map.mjs) is for JavaScript apps; do not run it here.');
    else if (!project.other) steps.push(`${run('fe-scan', 'app-map.mjs', '--strict')}  the screens and links, read from the code.`);
    if (project.tests) steps.push(`${project.manager || 'npm'} test  on the untouched branch. If it fails now, say so and stop: a broken start cannot be judged.`);
  }
  if (project.has.booking) {
    steps.push('Booking flow: run fe-audit section 5 with fe-ux-audit. Follow each advertised route from the landing page to its calendar on mobile and desktop. Use fixtures for checkout. Check the total, due now, balance and mandatory fees. Separate tracking repairs from the layout test. Report missing funnel counts as unknown and measure verified paid bookings per eligible session.');
  }
  if (project.dev.guessed) steps.push(`${project.framework} serves this product's pages, so the checks run against it, not against a JavaScript dev server. The usual command is below; if the project's README names another command or port, use that and swap the address in every step.`);
  steps.push(`Start the app: ${project.dev.command}  and wait for ${url}  (the tools refuse the name "localhost", so keep the number; if nothing answers there, use http://[::1]:${new URL(url).port} instead)`);
  steps.push(`${run('fe-ux-audit', 'ux-audit.mjs', `${url}/ --device mobile --allow-loopback-fixture`)}  then the same for the two screens used most. This is the "before".`);
  if (project.framework === 'plain HTML' && project.backend.length) steps.push('Served as plain files, the backend is not running. A failed request to it (a 404 on /api/... and the console errors that follow) is expected here and is not a UI finding; leave it out of the ranking.');
  for (const spec of project.has.specs) steps.push(`${run('fe-layers', 'layers.mjs', `gate ${url} --spec ${spec} --allow-loopback-fixture`)}  follow its VERDICT line exactly.`);
  if (!project.has.specs.length && project.has.design) steps.push(`No layers spec, and none is needed: ${project.has.design} is the approved look. Fix what the audit found inside it. "Pinterest board" and "Inspiration" are for a new look, which here is a rebrand the user asks for by name.`);
  else if (!project.has.specs.length) steps.push('No approved look yet (no design/layers/<name>/spec.json). Fix what the audit found; do not invent a new look. A look comes from "Pinterest board" or from fe-layers read on a reference site.');
  if (project.profile === 'site') steps.push('fe-responsive on the home page (320 to 1920 wide), then fe-audit to rank what was found. fe-seo and fe-perf need the deployed address, not the dev server: name them as not checked.');
  steps.push('Rank the findings by severity, take the top three, and continue with step 3 of the rule.');
  return steps;
}

export function ruleText(skills) {
  return readFileSync(join(HERE, '..', 'templates', 'frontend-mastery.mdc'), 'utf8').replaceAll('{{SKILLS}}', skills);
}

export function setup(root, { skillsDir = SKILLS_DIR, force = false } = {}) {
  const target = join(root, RULE_PATH); const wrote = [];
  if (existsSync(target) && !readFileSync(target, 'utf8').includes(MARK) && !force) return { ok: false, reason: `${RULE_PATH} exists and was not written by this script. Move it, or pass --force to replace it.` };
  const text = ruleText(skillsPath(root, skillsDir));
  if (!existsSync(target) || readFileSync(target, 'utf8') !== text) { mkdirSync(dirname(target), { recursive: true }); writeFileSync(target, text); wrote.push(RULE_PATH); }
  const ignore = join(root, '.gitignore'); const now = existsSync(ignore) ? readFileSync(ignore, 'utf8') : '';
  const lines = now.split(/\r?\n/).map(line => line.trim()); const missing = IGNORED.filter(line => !lines.includes(line));
  if (missing.length) { writeFileSync(ignore, `${now}${now && !now.endsWith('\n') ? '\n' : ''}${now.includes('# front-end skills') ? '' : '# front-end skills: scan output, saved pins, saved pages and the scripts\' own packages stay out of git\n'}${missing.join('\n')}\n`); wrote.push('.gitignore'); }
  return { ok: true, wrote };
}

// "Inspiration" is the one phrase that needs Python. It is reported beside READY and never blocks the other two.
export function inspireNote(skillsDir = SKILLS_DIR, names = ['python3', 'python']) {
  const script = join(skillsDir, 'fe-inspire', 'scripts', 'inspire.py');
  if (!existsSync(script)) return { ok: false, line: 'NOTE   "Inspiration" cannot run: fe-inspire is not installed.' };
  for (const name of names) {
    const found = spawnSync(name, ['-c', 'import sys; print("%d.%d" % sys.version_info[:2])'], { encoding: 'utf8', timeout: 20_000 });
    const [major, minor] = String(found.stdout || '').trim().split('.').map(Number);
    if (found.status !== 0 || !(major > 3 || (major === 3 && minor >= 9))) continue;
    const self = spawnSync(name, ['-B', script, '--selftest'], { encoding: 'utf8', timeout: 120_000 });
    const last = String(self.stdout || self.stderr || '').trim().split('\n').pop().slice(0, 140);
    return self.status === 0
      ? { ok: true, line: `OK     "Inspiration" can run here too (Python ${major}.${minor}; ${last}).` }
      : { ok: false, line: `NOTE   "Inspiration" cannot run: fe-inspire failed its own checks on Python ${major}.${minor} (${last}). Reinstall the skills: ${INSTALL}` };
  }
  return { ok: false, line: 'NOTE   "Inspiration" needs Python 3.9 or newer, which was not found here. The other two phrases are not affected.' };
}

// Each line is [name, ok, how to fix it]. `deep` also starts the browser and runs the installed scripts' own checks.
export async function check(root, { skillsDir = SKILLS_DIR, deep = true } = {}) {
  const skills = skillsPath(root, skillsDir); const out = [];
  const prefix = skills.replace(/\/skills$/, '') || '.';
  const packages = `npm i --prefix ${prefix} playwright axe-core && ${prefix}/node_modules/.bin/playwright install chromium   (on a fresh Linux machine that lacks browser libraries, add --with-deps)`;
  out.push(['Node 22 or newer', Number(process.versions.node.split('.')[0]) >= 22, 'Install Node 22 (nvm install 22).']);
  const missing = NEEDED.filter(name => !existsSync(join(skillsDir, name, 'SKILL.md')));
  out.push([`the ${NEEDED.length} skills the phrases use`, !missing.length, `${INSTALL}   (missing: ${missing.join(', ')})`]);
  const rule = join(root, RULE_PATH);
  const current = existsSync(rule) && readFileSync(rule, 'utf8') === ruleText(skills);
  out.push(['the always-on rule is in place and current', current, `node ${skills}/fe-master/scripts/project.mjs setup`]);
  const need = createRequire(join(skillsDir, 'fe-scan', 'scripts', 'x.mjs'));
  const find = name => { try { return need.resolve(name); } catch { return null; } };
  out.push(['axe-core is installed beside the skills', Boolean(find('axe-core')), packages]);
  const playwright = find('playwright');
  out.push(['playwright is installed beside the skills', Boolean(playwright), packages]);
  if (deep && playwright) {
    let launched = false; let why = '';
    try { const { chromium } = need('playwright'); const browser = await chromium.launch(); await browser.close(); launched = true; } catch (error) { why = String(error.message || error).split('\n')[0].slice(0, 140); }
    out.push(['the browser starts', launched, `${packages}${why ? `   (${why})` : ''}`]);
    if (launched && !missing.length) for (const [skill, file] of [['fe-layers', 'layers.mjs'], ['fe-pinterest', 'palette.mjs'], ['fe-ux-audit', 'ux-audit.mjs']]) {
      const result = spawnSync(process.execPath, [join(skillsDir, skill, 'scripts', file), '--selftest'], { encoding: 'utf8', timeout: 120_000 });
      out.push([`${skill} passes its own checks from where it is installed`, result.status === 0, `Reinstall the skills: ${INSTALL}   (${String(result.stderr || result.stdout || '').trim().split('\n').pop().slice(0, 120)})`]);
    }
  }
  return out;
}

function selftest() {
  const root = mkdtempSync(join(tmpdir(), 'fe-project-'));
  const write = (path, text) => { mkdirSync(dirname(join(root, path)), { recursive: true }); writeFileSync(join(root, path), text); };
  try {
    const empty = readProject(root);
    write('index.html', '<!doctype html>'); const plain = readProject(root);
    write('functions/api/pay.js', ''); const booking = planFor(readProject(root), 's');
    write('DESIGN.md', '# Design'); write('AGENTS.md', '# Rules'); const locked = planFor(readProject(root), 's');
    for (const name of ['DESIGN.md', 'AGENTS.md', 'index.html']) rmSync(join(root, name)); rmSync(join(root, 'functions'), { recursive: true });
    write('package.json', JSON.stringify({ name: 'site', scripts: { dev: 'astro dev' }, devDependencies: { astro: '5' } }));
    const site = readProject(root);
    write('package.json', JSON.stringify({ name: 'app', scripts: { dev: 'vite --port 5199', test: 'vitest' }, dependencies: { react: '19', '@prisma/client': '6' }, devDependencies: { vite: '6' } }));
    write('design/layers/home/spec.json', '{}');
    const app = readProject(root); const steps = planFor(app, '.agents/skills');
    const first = setup(root); const rule = readFileSync(join(root, RULE_PATH), 'utf8'); const again = setup(root);
    writeFileSync(join(root, RULE_PATH), 'my own rule'); const mine = setup(root);
    const work = mkdtempSync(join(tmpdir(), 'fe-workspace-'));
    const put = (path, text) => { mkdirSync(dirname(join(work, path)), { recursive: true }); writeFileSync(join(work, path), text); };
    put('package.json', JSON.stringify({ name: 'mono', private: true, workspaces: ['apps/*'], scripts: { dev: 'turbo dev' } })); put('pnpm-lock.yaml', '');
    put('apps/web/package.json', JSON.stringify({ name: 'web', scripts: { dev: 'next dev' }, dependencies: { next: '15', react: '19' } }));
    put('apps/api/package.json', JSON.stringify({ name: 'api', dependencies: { hono: '4' } }));
    const mono = readProject(work); const web = readProject(join(work, 'apps', 'web'));
    put('apps/docs/package.json', JSON.stringify({ name: 'docs', devDependencies: { astro: '5' } })); const two = readProject(work);
    rmSync(work, { recursive: true, force: true });
    write('manage.py', '#!/usr/bin/env python'); const django = readProject(root); const djangoSteps = planFor(django, 's'); rmSync(join(root, 'manage.py'));
    const checks = [
      ['a workspace points at the folder that holds its one front end, with a command that works from there', mono.fronts.length === 1 && mono.fronts[0].path === 'apps/web' && planFor(mono, '.agents/skills').length === 1 && planFor(mono, '.agents/skills')[0].includes('cd apps/web && node ../../.agents/skills/fe-master/scripts/project.mjs brief')],
      ['a workspace with two front ends asks which one, and never picks', two.fronts.length === 2 && /Ask the user which one/.test(planFor(two, 's')[0])],
      ['an app inside a workspace runs with the workspace\'s package manager', web.manager === 'pnpm' && web.dev.command === 'pnpm dev' && web.framework === 'Next.js'],
      ['a product served by another stack is measured at that stack\'s address, UI only', django.framework === 'Django' && !django.empty && django.profile === 'app' && django.dev.url === 'http://127.0.0.1:8000' && djangoSteps.some(step => /UI only/.test(step)) && djangoSteps.some(step => step.includes('ux-audit.mjs http://127.0.0.1:8000/')) && !djangoSteps.some(step => /app-map/.test(step))],
      ['a site of plain pages with a backend folder is not sent to the route reader, and its unanswered backend calls are not findings', !booking.some(step => /app-map\.mjs --strict/.test(step)) && booking.some(step => /every folder with an index\.html is a page/.test(step)) && booking.some(step => /is not a UI finding/.test(step)) && booking.findIndex(step => /UI only/.test(step)) < booking.findIndex(step => /Start the app/.test(step))],
      ['a project with a written design system and its own rules is told to follow them, not to find a new look', locked.some(step => /The look is written down in DESIGN\.md/.test(step)) && locked.some(step => /own rules \(AGENTS\.md\).*they win/.test(step)) && !locked.some(step => /No approved look yet/.test(step)) && booking.some(step => /No approved look yet/.test(step)) && !booking.some(step => /written down/.test(step))],
      ['a folder with no package.json is called empty and gets no measuring steps', empty.empty && planFor(empty, 's').length === 1],
      ['a folder of plain HTML files is a site that can be served and measured', !plain.empty && plain.framework === 'plain HTML' && planFor(plain, 's').some(step => /ux-audit\.mjs http:\/\/127\.0\.0\.1:3000\//.test(step))],
      ['no step names "localhost" as an address: the tools refuse that name', !/https?:\/\/localhost/.test([...planFor(plain, 's'), ...steps].join(' '))],
      ['a project with no backend is a site, on its framework\'s port', site.profile === 'site' && site.framework === 'Astro' && site.dev.url === 'http://127.0.0.1:4321'],
      ['a database package makes it an app, and the port comes from the dev script', app.profile === 'app' && app.dev.url === 'http://127.0.0.1:5199' && app.backend.includes('package @prisma/client')],
      ['an app is guarded before any screen is opened', steps.findIndex(s => /fe-guard/.test(s)) > -1 && steps.findIndex(s => /fe-guard/.test(s)) < steps.findIndex(s => /Start the app/.test(s))],
      ['an approved spec is gated', steps.some(s => s.includes('layers.mjs gate http://127.0.0.1:5199 --spec design/layers/home/spec.json'))],
      ['setup writes an always-on rule that names the three phrases', first.ok && /alwaysApply: true/.test(rule) && rule.includes('"Improve this project"') && rule.includes('"Pinterest board"') && rule.includes('"Inspiration"') && !rule.includes('{{')],
      ['a machine without Python is told so, in a line that does not stop the other phrases', /^NOTE {3}"Inspiration" needs Python 3\.9 or newer/.test(inspireNote(SKILLS_DIR, ['no-such-python-here']).line)],
      ['setup twice changes nothing, and private folders are ignored once', again.ok && again.wrote.length === 0 && readFileSync(join(root, '.gitignore'), 'utf8').split('design/pins/').length === 2],
      ['a rule somebody else wrote is not replaced', !mine.ok && readFileSync(join(root, RULE_PATH), 'utf8') === 'my own rule'],
    ];
    checks.forEach(([name, ok]) => console.log(`${ok ? 'PASS' : 'FAIL'} ${name}`));
    const failed = checks.filter(([, ok]) => !ok).length;
    console.log(`\n${checks.length - failed}/${checks.length} selftest checks passed`);
    return failed ? 1 : 0;
  } finally { rmSync(root, { recursive: true, force: true }); }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2); const root = process.cwd(); const command = args[0];
  if (args.includes('--selftest')) process.exit(selftest());
  if (resolve(root) === resolve(SKILLS_DIR, '..') && existsSync(join(root, 'scripts', 'grade-skills.mjs'))) { console.error('This is the skills repository itself. Run this from the project you are working on.'); process.exit(2); }
  const skills = skillsPath(root);
  if (command === 'setup') {
    const result = setup(root, { force: args.includes('--force') });
    if (!result.ok) { console.error(result.reason); process.exit(2); }
    console.log(result.wrote.length ? `WROTE ${result.wrote.join(' and ')}` : 'Nothing to change: the rule and .gitignore are already current.');
    console.log(`Next: node ${skills}/fe-master/scripts/project.mjs check`);
    process.exit(0);
  }
  if (command === 'check') {
    const lines = await check(root, { deep: !args.includes('--quick') });
    const bad = lines.filter(([, ok]) => !ok);
    for (const [name, ok] of lines) console.log(`${ok ? 'OK  ' : 'MISS'}  ${name}`);
    if (!bad.length) { console.log('READY  "Improve this project" and "Pinterest board" can run here.'); console.log(inspireNote().line); process.exit(0); }
    console.log('NOT READY  Run these, in order, then check again:');
    [...new Set(bad.map(([, , fix]) => fix))].forEach((fix, i) => console.log(`  ${i + 1}. ${fix}`));
    process.exit(1);
  }
  if (command === 'brief') {
    const project = readProject(root); const steps = planFor(project, skills);
    if (args.includes('--json')) { console.log(JSON.stringify({ project, steps }, null, 2)); process.exit(0); }
    console.log(`PROJECT ${project.name || '(unnamed)'}  ${project.empty ? 'empty' : `${project.framework || 'unknown framework'}${project.react ? ', React' : ''}  profile: ${project.profile}`}`);
    if (project.backend.length) console.log(`  backend   ${project.backend.join(', ')}`);
    if (project.fronts.length) console.log(`  workspace ${project.fronts.map(front => `${front.path} (${front.framework})`).join(', ')}`);
    else if (project.dev) console.log(`  runs with ${project.dev.command}  at ${project.dev.url}${project.dev.guessed ? '  (the usual command for this stack; the README may name another)' : ''}`);
    console.log(`  look      ${[...(project.has.design ? [`written in ${project.has.design}`] : []), ...project.has.specs].join(', ') || 'none approved yet'}${project.has.guides.length ? `; style guides: ${project.has.guides.join(', ')}` : ''}`);
    console.log('STEPS');
    steps.forEach((step, i) => console.log(`  ${i + 1}. ${step}`));
    process.exit(0);
  }
  console.error('Usage: node project.mjs setup | check | brief   (run from the project root)'); process.exit(2);
}
