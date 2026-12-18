#!/usr/bin/env node
// Build a route inventory from index.html files and optional live sitemap.xml.
//   node inventory.mjs --root <dir> [--origin https://site.com] [--out design/sitemap/CURRENT.json] [--json]
import { existsSync, readFileSync, readdirSync, statSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SKIP = new Set(['node_modules', '.git', '.agents', 'artifacts', 'test', 'tests']);

function parseArgs(argv) {
  const args = { root: '.', origin: null, out: 'design/sitemap/CURRENT.json', json: false };
  for (let i = 2; i < argv.length; i += 1) {
    if (argv[i] === '--root' && argv[i + 1]) args.root = argv[++i];
    else if (argv[i] === '--origin' && argv[i + 1]) args.origin = argv[++i].replace(/\/$/, '');
    else if (argv[i] === '--out' && argv[i + 1]) args.out = argv[++i];
    else if (argv[i] === '--json') args.json = true;
    else if (argv[i] === '--help') {
      console.log('usage: inventory.mjs [--root <dir>] [--origin <url>] [--out <path>] [--json]');
      process.exit(0);
    }
  }
  return args;
}

function pathFromIndex(root, file) {
  const rel = relative(root, dirname(file)).split('\\').join('/');
  if (!rel || rel === '.') return '/';
  return `/${rel}/`;
}

function walkIndexHtml(root, dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (SKIP.has(name)) continue;
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) walkIndexHtml(root, full, out);
    else if (name === 'index.html') out.push(full);
  }
  return out;
}

function internalLinks(html, originPath) {
  const links = new Set();
  for (const m of html.matchAll(/\bhref\s*=\s*["']([^"'#?]+)["']/gi)) {
    let h = m[1].trim();
    if (!h || h.startsWith('mailto:') || h.startsWith('tel:') || h.startsWith('javascript:')) continue;
    if (h.startsWith('http')) {
      try {
        const u = new URL(h);
        links.add(u.pathname.endsWith('/') ? u.pathname : `${u.pathname}/`);
      } catch { /* ignore */ }
      continue;
    }
    if (!h.startsWith('/')) h = join(originPath, h).split('\\').join('/');
    if (!h.endsWith('/')) {
      const base = h.includes('.') ? h.slice(0, h.lastIndexOf('/') + 1) : `${h}/`;
      h = base.startsWith('/') ? base : `/${base}`;
    }
    links.add(h);
  }
  return [...links];
}

function depth(path) {
  if (path === '/') return 0;
  return path.split('/').filter(Boolean).length;
}

async function fetchSitemapUrls(origin) {
  const urls = [];
  try {
    const res = await fetch(`${origin}/sitemap.xml`, { redirect: 'follow' });
    if (!res.ok) return { urls, error: `sitemap.xml ${res.status}` };
    const text = await res.text();
    const locs = [...text.matchAll(/<loc>\s*(.*?)\s*<\/loc>/g)].map(m => m[1]);
    if (/<sitemapindex/i.test(text)) {
      for (const child of locs.slice(0, 8)) {
        try {
          const r2 = await fetch(child);
          const t2 = await r2.text();
          urls.push(...[...t2.matchAll(/<loc>\s*(.*?)\s*<\/loc>/g)].map(m => m[1]));
        } catch { /* skip */ }
      }
    } else urls.push(...locs);
    return { urls: [...new Set(urls)], error: null };
  } catch (e) {
    return { urls, error: String(e.message || e) };
  }
}

export function buildInventory({ root, origin = null, htmlFiles = null }) {
  const abs = resolve(root);
  const files = htmlFiles || walkIndexHtml(abs, abs);
  const routes = [];
  const inbound = Object.create(null);

  for (const file of files) {
    const path = pathFromIndex(abs, file);
    let html = '';
    try { html = readFileSync(file, 'utf8'); } catch { html = ''; }
    const links = internalLinks(html, path);
    routes.push({ path, file: relative(abs, file).split('\\').join('/'), depth: depth(path), outbound: links });
    for (const l of links) inbound[l] = (inbound[l] || 0) + 1;
  }

  for (const r of routes) r.inbound = inbound[r.path] || 0;
  routes.sort((a, b) => a.path.localeCompare(b.path));

  return {
    root: abs,
    origin,
    generatedAt: new Date().toISOString(),
    routeCount: routes.length,
    routes,
    sitemap: { fetched: false, urlCount: 0, urls: [], error: null }
  };
}

export async function buildInventoryAsync(args) {
  const inv = buildInventory(args);
  if (args.origin) {
    const sm = await fetchSitemapUrls(args.origin);
    inv.sitemap = { fetched: true, urlCount: sm.urls.length, urls: sm.urls.map(u => {
      try { return new URL(u).pathname; } catch { return u; }
    }), error: sm.error };
  }
  return inv;
}

function toMarkdown(inv) {
  const lines = [
    `# Route inventory`,
    '',
    `Root: \`${inv.root}\``,
    `Routes: **${inv.routeCount}**`,
    inv.origin ? `Origin: ${inv.origin}` : '',
    inv.sitemap.fetched ? `XML sitemap URLs: ${inv.sitemap.urlCount}${inv.sitemap.error ? ` (${inv.sitemap.error})` : ''}` : '',
    '',
    '| Path | Depth | Inbound | File |',
    '|------|-------|---------|------|',
    ...inv.routes.map(r => `| ${r.path} | ${r.depth} | ${r.inbound} | ${r.file} |`)
  ];
  return lines.filter(Boolean).join('\n');
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1]);

if (isMain) {
  const args = parseArgs(process.argv);
  const inv = await buildInventoryAsync({ root: args.root, origin: args.origin });
  const outPath = resolve(args.root, args.out);
  mkdirSync(dirname(outPath), { recursive: true });
  writeFileSync(outPath, JSON.stringify(inv, null, 2));
  writeFileSync(outPath.replace(/\.json$/i, '.md'), toMarkdown(inv));
  if (args.json) console.log(JSON.stringify({ routeCount: inv.routeCount, out: outPath }, null, 2));
  else console.log(`Wrote ${inv.routeCount} routes to ${outPath}`);
}