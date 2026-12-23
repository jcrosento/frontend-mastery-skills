#!/usr/bin/env node
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { redactData } from './artifacts.mjs';
import { collect, pageUrl } from './blueprint-source.mjs';
import { makePlan } from './blueprint-plan.mjs';
import { render } from './blueprint-view.mjs';

export async function run(args) {
  const { values, positionals } = parseArgs({ args, allowPositionals: true, options: {
    pages: { type: 'string' }, deployment: { type: 'string' }, render: { type: 'string' }, help: { type: 'boolean' }
  } });
  const limit = Number(values.pages ?? 25);
  const usage = 'blueprint.mjs (<public-url> [--pages 1..100] | --render <blueprint.json>) [--deployment <observations.json>]';
  if (values.help) return usage;
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 ||
      (values.render ? positionals.length || values.pages !== undefined : positionals.length !== 1)) throw new Error(usage);

  const plan = redactData(values.render
    ? JSON.parse(readFileSync(values.render, 'utf8'))
    : makePlan(await collect(positionals[0], limit)));
  if (plan.version !== 1 || !pageUrl(plan.entry)) throw new Error('Expected a v1 site blueprint.');
  if (values.deployment) plan.deployment = redactData(JSON.parse(readFileSync(values.deployment, 'utf8')));
  if (plan.deployment) {
    const { github = {}, pages = {} } = plan.deployment;
    const pick = (data, keys) => Object.fromEntries(keys.filter(k => typeof data[k] === 'string').map(k => [k, data[k]]));
    plan.deployment = { github: pick(github, ['repository', 'branch', 'commit']),
      pages: pick(pages, ['repository', 'branch', 'commit', 'domain', 'project', 'status']) };
  }
  const html = render(plan);
  const host = new URL(plan.entry).hostname.replace(/[^a-z0-9.-]/gi, '_');
  if (!host || /^\.+$/.test(host)) throw new Error('Invalid host');
  const parent = join('design', 'reports', 'blueprint', host);
  mkdirSync(parent, { recursive: true });
  const out = mkdtempSync(join(parent, new Date().toISOString().slice(0, 10) + '-'));
  writeFileSync(join(out, 'blueprint.json'), JSON.stringify(plan, null, 2) + '\n');
  writeFileSync(join(out, 'index.html'), html);
  return `${plan.routes.length} routes · ${plan.templates.length} templates · review draft\n${join(out, 'index.html')}`;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  run(process.argv.slice(2)).then(console.log).catch(error => {
    // Do not echo the input URL, a rejected location or a page's response.
    console.error(error.message.startsWith('blueprint.mjs') ? error.message :
      'Blueprint failed. Check the public URL and redirects, Chromium installation or local plan format.');
    process.exitCode = 1;
  });
}
