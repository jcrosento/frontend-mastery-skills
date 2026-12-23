#!/usr/bin/env node
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { redactData } from './artifacts.mjs';
import { collect, pageUrl } from './blueprint-source.mjs';
import { makePlan } from './blueprint-plan.mjs';
import { render } from './blueprint-view.mjs';
import { checkDeployment, connectorTask, limitEvidence, validRepo } from './blueprint-connectors.mjs';
import { settings } from './blueprint-brand.mjs';

export async function run(args) {
  const { values, positionals } = parseArgs({ args, allowPositionals: true, options: {
    pages: { type: 'string' }, deployment: { type: 'string' }, render: { type: 'string' }, help: { type: 'boolean' },
    repository: { type: 'string' }, 'connector-task': { type: 'boolean' }, 'public-only': { type: 'boolean' },
    brand: { type: 'string' }
  } });
  const limit = Number(values.pages ?? 25);
  const usage = 'blueprint.mjs (<public-url> [--pages 1..100] [--repository owner/name | --public-only | --connector-task] | --render <blueprint.json>) [--deployment <observations.json>] [--brand <brand.json>]';
  if (values.help) return usage;
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 ||
      [values.repository, values['public-only'], values['connector-task'], values.deployment].filter(v => v !== undefined).length > 1 ||
      (values.repository !== undefined && !validRepo(values.repository)) ||
      (values.render && (values.repository || values['connector-task'] || values['public-only'])) ||
      (values.render ? positionals.length || values.pages !== undefined : positionals.length !== 1)) throw new Error(usage);
  if (values['connector-task']) return connectorTask(positionals[0]);

  const plan = redactData(values.render
    ? JSON.parse(readFileSync(values.render, 'utf8'))
    : makePlan(await collect(positionals[0], limit)));
  if (plan.version !== 1 || !pageUrl(plan.entry)) throw new Error('Expected a v1 site blueprint.');
  if (values.deployment) plan.deployment = redactData(JSON.parse(readFileSync(values.deployment, 'utf8')));
  else if (!values.render && !values['public-only']) plan.deployment = await checkDeployment(plan.entry, values.repository);
  if (plan.deployment) plan.deployment = redactData(limitEvidence(plan.deployment));
  plan.settings = settings(plan, values.brand ? redactData(JSON.parse(readFileSync(values.brand, 'utf8'))) : plan.settings);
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
    console.error(/^(blueprint\.mjs|Brand origin|Invalid brand field|Use a six-digit|Inconsistent blueprint|Supply a public|Use the final public)/.test(error.message) ? error.message :
      'Blueprint failed. Check the public URL and redirects, Chromium installation or local plan format.');
    process.exitCode = 1;
  });
}
