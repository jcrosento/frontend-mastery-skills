import { readFileSync } from 'node:fs';
import { compareDeployment } from './blueprint-plan.mjs';

const escape = s => String(s ?? '').replace(/[&<>"']/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const list = (items, draw) => items.map(draw).join('');
const number = i => String(i + 1).padStart(2, '0');
const rows = items => list(items, ([title, body], i) =>
  `<div class="row"><span class="num">${number(i)}</span><h3>${escape(title)}</h3><p>${escape(body)}</p></div>`);
const panel = (item, id, i) => `<article id="${id}">
  <header><span class="num">${number(i)}</span><h3>${escape(item.name)}</h3></header>
  <p>${escape(item.job)}</p>
  <ol>${list(item.sections, block => `<li>${escape(block)}</li>`)}</ol>
  <p><b>Next step</b> ${escape(item.action)}</p>
  <p><b>Test</b> ${escape(item.check)}</p>
  <small>${escape(item.source)}</small>
</article>`;

export function render(p) {
  const names = p.templates.map(t => t.name);
  const branches = [...new Set(p.routes.map(r => r.branch))];
  const paths = new Set(p.routes.map(r => r.path));
  if (!p.routes.length || paths.size !== p.routes.length || new Set(names).size !== names.length ||
      p.routes.some(r => !r.branch || !r.path?.startsWith('/') || !r.template || !names.includes(r.template))) {
    throw new Error('Inconsistent blueprint assignments');
  }
  const view = {
    site: escape(p.site), goal: escape(p.goal), date: escape(p.captured.slice(0, 10)),
    routes: p.routes.length, branches: branches.length, templates: names.length,
    findings: rows(p.findings), brand: rows(p.brand), steps: rows(p.steps),
    sources: rows(p.deployment ? [compareDeployment(p.entry, p.deployment), ...p.connections] : p.connections),
    coverage: list(p.coverage, x => `<p>${escape(x)}</p>`),
    palette: list(p.palette, ([name, hex, usage]) => {
      if (!/^#[a-f0-9]{6}$/i.test(hex)) throw new Error('Use six-digit colors');
      return `<div><i style="background:${hex}"></i><b>${escape(name)}</b><code>${hex}</code><small>${escape(usage)}</small></div>`;
    }) || '<p>No solid samples. Identify roles in the source stylesheet.</p>',
    type: [p.typeLabels, ...p.type].map(row =>
      `<div>${list(row, cell => `<span>${escape(cell)}</span>`)}</div>`).join(''),
    options: list(branches, branch => `<option>${escape(branch)}</option>`),
    map: list(branches, branch => `<section class="branch"><h3>${escape(branch)}</h3>${
      list(p.routes.filter(r => r.branch === branch), r =>
        `<div class="route"><div><strong>${escape(r.label || r.heading || r.title || 'Check page')}</strong>
        <code>${escape(r.path)}</code>${r.note ? `<small>${escape(r.note)}</small>` : ''}</div>
        <span>${escape(r.status || 'Unknown')}</span><a href="#t${names.indexOf(r.template)}">${escape(r.template)} ↘</a></div>`)
    }</section>`),
    components: list(p.components, (item, i) => panel(item, 'c' + i, i)),
    contracts: list(p.templates, (item, i) => panel(item, 't' + i, i)),
    shell: list([['Navigation', p.nav], ['Footer', p.footer]], ([label, links]) =>
      `<div><b>${label}</b>${list(links, l => `<code>${escape(l)}</code>`) || '<p>Verify manually.</p>'}</div>`)
  };
  const file = new URL('../templates/blueprint.html', import.meta.url);
  return readFileSync(file, 'utf8').replace(/\{\{(\w+)\}\}/g, (_, name) => view[name]);
}
