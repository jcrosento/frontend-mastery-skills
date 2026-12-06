#!/usr/bin/env node
// Gate a proposed IA (proposed.json) against repo inventory.
//   node gate.mjs --root . --proposed design/sitemap/proposed.json [--inventory design/sitemap/CURRENT.json] [--strict]
import { existsSync, readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildInventory } from './inventory.mjs';

function parseArgs(argv) {
  const args = { root: '.', proposed: 'design/sitemap/proposed.json', inventory: null, strict: false, out: null };
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === '--root' && argv[i + 1]) args.root = argv[++i];
    else if (argv[i] === '--proposed' && argv[i + 1]) args.proposed = argv[++i];
    else if (argv[i] === '--inventory' && argv[i + 1]) args.inventory = argv[++i];
    else if (argv[i] === '--out' && argv[i + 1]) args.out = argv[++i];
    else if (argv[i] === '--strict') args.strict = true;
    else if (argv[i] === '--selftest') return { selftest: true };
    else if (argv[i] === '--help') {
      console.log('usage: gate.mjs --root <dir> --proposed <proposed.json> [--inventory CURRENT.json] [--strict] [--out dir]');
      process.exit(0);
    }
  }
  return args;
}

function normPath(p) {
  if (!p) return '/';
  let s = p.trim();
  if (!s.startsWith('/')) s = `/${s}`;
  if (!s.endsWith('/') && !s.includes('.')) s = `${s}/`;
  return s;
}

export function runGate({ root, proposed, inventory, strict = false }) {
  const errors = [];
  const warnings = [];

  if (!proposed?.products?.length) errors.push('proposed.json: products[] is empty');
  if (!proposed?.flows?.length) errors.push('proposed.json: flows[] is empty');
  if (!proposed?.nav?.header?.length) errors.push('proposed.json: nav.header is empty');

  const rules = {
    maxDepthFromHome: proposed?.rules?.maxDepthFromHome ?? 4,
    maxHeaderItems: proposed?.rules?.maxHeaderItems ?? 7,
    requireHomeLinkToMoney: proposed?.rules?.requireHomeLinkToMoney !== false
  };

  const routes = new Set((inventory?.routes || []).map(r => normPath(r.path)));
  const frozen = new Set((proposed?.frozenPaths || []).map(normPath));

  if (proposed?.nav?.header?.length > rules.maxHeaderItems) {
    warnings.push(`nav.header has ${proposed.nav.header.length} items (max ${rules.maxHeaderItems})`);
  }

  const ctaCount = (proposed?.nav?.header || []).filter(i => i.cta).length;
  if (ctaCount > 1) warnings.push(`nav.header has ${ctaCount} CTA buttons (recommend 1)`);
  if (ctaCount === 0) warnings.push('nav.header has no CTA item marked cta: true');

  const money = (proposed?.products || []).filter(p => p.priority === 'money');
  const keywords = new Map();

  for (const p of proposed?.products || []) {
    const path = normPath(p.path);
    if (!p.id) errors.push(`product missing id at ${path}`);
    if (!p.primaryCta?.href) errors.push(`product ${p.id}: primaryCta.href missing`);
    if (routes.size && !routes.has(path)) {
      warnings.push(`product ${p.id}: path ${path} not in repo inventory (new or typo)`);
    }
    if (depth(path) > rules.maxDepthFromHome) {
      errors.push(`product ${p.id}: depth ${depth(path)} > maxDepthFromHome ${rules.maxDepthFromHome}`);
    }
    if (p.primaryKeyword) {
      const k = p.primaryKeyword.toLowerCase();
      if (keywords.has(k)) errors.push(`duplicate primaryKeyword "${p.primaryKeyword}" on ${p.id} and ${keywords.get(k)}`);
      else keywords.set(k, p.id);
    }
  }

  for (const f of frozen) {
    if (routes.size && !routes.has(f)) warnings.push(`frozen path ${f} not found in inventory`);
  }

  const home = inventory?.routes?.find(r => r.path === '/');
  const homeLinks = new Set((home?.outbound || []).map(normPath));

  if (rules.requireHomeLinkToMoney && home) {
    for (const p of money) {
      const path = normPath(p.path);
      if (!homeLinks.has(path)) {
        errors.push(`home page does not link to money product ${p.id} (${path})`);
      }
    }
  }

  for (const flow of proposed?.flows || []) {
    const steps = (flow.steps || []).map(normPath);
    if (steps.length < 2) errors.push(`flow ${flow.id}: needs at least 2 steps`);
    const max = flow.maxClicksFromHome ?? 99;
    if (steps[0] !== '/') warnings.push(`flow ${flow.id}: first step is not /`);
    const last = steps[steps.length - 1];
    if (routes.size && !routes.has(last) && !last.includes('#')) {
      warnings.push(`flow ${flow.id}: last step ${last} not in inventory`);
    }
    if (steps.length - 1 > max) errors.push(`flow ${flow.id}: ${steps.length - 1} clicks exceeds maxClicksFromHome ${max}`);
    for (const step of steps) {
      if (routes.size && step !== '/' && !step.includes('#') && !routes.has(step)) {
        errors.push(`flow ${flow.id}: step ${step} missing from repo`);
      }
    }
  }

  let verdict = 'PASS';
  if (errors.length) verdict = 'FAIL';
  else if (warnings.length) verdict = strict ? 'FAIL' : 'PASS_WITH_WARNINGS';
  return {
    verdict,
    errors,
    warnings,
    counts: { products: proposed?.products?.length || 0, money: money.length, flows: proposed?.flows?.length || 0, routes: routes.size }
  };
}

function depth(path) {
  if (path === '/') return 0;
  return path.split('/').filter(Boolean).length;
}

function runSelftest() {
  const root = join(dirname(fileURLToPath(import.meta.url)), '..', 'templates', '_selftest-root');
  mkdirSync(join(root, 'a'), { recursive: true });
  mkdirSync(join(root, 'product'), { recursive: true });
  writeFileSync(join(root, 'index.html'), '<a href="/product/">p</a>');
  writeFileSync(join(root, 'product', 'index.html'), '<a href="/">home</a><a id="book"></a>');
  const inv = buildInventory({ root });
  const proposed = JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'templates', 'proposed.example.json'), 'utf8'));
  proposed.origin = 'https://example.com';
  proposed.products[0].path = '/product/';
  proposed.flows = [
    { id: 'book-primary', name: 'Home to booked', maxClicksFromHome: 3, steps: ['/', '/product/', '/product/#book'] }
  ];
  proposed.frozenPaths = [];
  const good = runGate({ root, proposed, inventory: inv });
  if (good.verdict !== 'PASS' && good.verdict !== 'PASS_WITH_WARNINGS') {
    console.error('selftest fail good case', good);
    process.exit(1);
  }
  proposed.products.push({ ...proposed.products[0], id: 'dup', primaryKeyword: proposed.products[0].primaryKeyword });
  const bad = runGate({ root, proposed, inventory: inv });
  if (!bad.errors.some(e => e.includes('duplicate primaryKeyword'))) {
    console.error('selftest fail dup keyword', bad);
    process.exit(1);
  }
  console.log('fe-sitemap gate: selftest ok');
  process.exit(0);
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1]);

if (process.argv.includes('--selftest')) runSelftest();

if (isMain) {
  const parsed = parseArgs(process.argv);
  if (parsed.selftest) process.exit(0);
  const root = resolve(parsed.root);
  const propPath = resolve(root, parsed.proposed);
  if (!existsSync(propPath)) {
    console.error(`missing ${propPath}`);
    process.exit(2);
  }
  const proposed = JSON.parse(readFileSync(propPath, 'utf8'));
  let inventory;
  const invPath = parsed.inventory ? resolve(root, parsed.inventory) : resolve(root, 'design/sitemap/CURRENT.json');
  if (existsSync(invPath)) inventory = JSON.parse(readFileSync(invPath, 'utf8'));
  else inventory = buildInventory({ root });

  const report = runGate({ root, proposed, inventory, strict: parsed.strict });

  const outDir = parsed.out ? resolve(root, parsed.out) : resolve(root, 'design/sitemap/reports', new Date().toISOString().slice(0, 10));
  mkdirSync(outDir, { recursive: true });
  writeFileSync(join(outDir, 'gate.json'), JSON.stringify(report, null, 2));
  const md = [
    `# Sitemap gate`,
    '',
    `**Verdict:** ${report.verdict}`,
    '',
    '## Errors',
    ...(report.errors.length ? report.errors.map(e => `- ${e}`) : ['- none']),
    '',
    '## Warnings',
    ...(report.warnings.length ? report.warnings.map(w => `- ${w}`) : ['- none']),
    '',
    `Products: ${report.counts.products} (money: ${report.counts.money}), flows: ${report.counts.flows}, repo routes: ${report.counts.routes}`
  ].join('\n');
  writeFileSync(join(outDir, 'gate.md'), md);

  console.log(`VERDICT ${report.verdict}  errors=${report.errors.length} warnings=${report.warnings.length}`);
  console.log(`Wrote ${join(outDir, 'gate.md')}`);
  process.exit(report.verdict === 'FAIL' ? 1 : 0);
}