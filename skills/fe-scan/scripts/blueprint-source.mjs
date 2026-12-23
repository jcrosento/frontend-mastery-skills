// Static, public HTML only. Node fetches the documents. Chromium parses inert HTML
// and samples CSS, with page scripts, service workers and all browser requests off.
import { safeFetch } from './network-policy.mjs';

export function pageUrl(value, base) {
  try {
    const u = new URL(value, base);
    if (!['https:', 'http:'].includes(u.protocol) || u.username || u.password ||
        (base && u.origin !== new URL(base).origin)) return null;
    u.search = ''; u.hash = '';
    return u.href;
  } catch { return null; }
}

async function read(url) {
  const r = await safeFetch(url, { maxRedirects: 0, signal: AbortSignal.timeout(12000) });
  if (!r.ok) {
    await r.body?.cancel();
    return { status: r.status, text: '' };
  }
  const chunks = [];
  let total = 0;
  for await (const chunk of r.body) {
    total += chunk.length;
    if (total > 2_000_000) throw new Error('Document exceeds 2 MB');
    chunks.push(chunk);
  }
  return { status: r.status, text: Buffer.concat(chunks).toString('utf8'), type: r.headers.get('content-type') || '' };
}

export async function discover(entry, links, get = read) {
  const root = new URL('/sitemap.xml', entry).href;
  const pending = new Set([root]), found = new Set();
  let attempted = 0, incomplete = false;
  for (const map of pending) {
    if (++attempted > 10 || found.size >= 5000) { incomplete = true; break; }
    let xml;
    try { xml = (await get(map)).text; } catch { incomplete = true; continue; }
    const index = /<sitemapindex\b/i.test(xml);
    if (!index && !/<urlset\b/i.test(xml)) { incomplete = true; continue; }
    for (const [, raw] of xml.matchAll(/<loc>\s*([^<]*?)\s*<\/loc>/gi)) {
      const url = pageUrl(raw.replaceAll('&amp;', '&'), entry);
      if (!url) continue;
      if (index) { pending.add(url); continue; }
      found.add(url);
      if (found.size === 5000) { incomplete = true; break; }
    }
  }
  const source = found.size ? 'sitemap' : 'entry links';
  if (!found.size) for (const link of links) {
    const url = pageUrl(link, entry);
    if (url && !/\.(?:png|webp|svg|avif|jpe?g|zip|gif|mp4|pdf|xml|css|js)$/i.test(new URL(url).pathname)) found.add(url);
  }
  return { source, incomplete, urls: [...new Set([entry, ...found])] };
}

// This function runs in a blank, offline document. Never attach the parsed DOM.
function describe(html) {
  const doc = new DOMParser().parseFromString(html, 'text/html');
  const all = selector => [...doc.querySelectorAll(selector)];
  const clean = el => el?.textContent?.replace(/\s+/g, ' ').trim().slice(0, 150) || '';
  all('h1 br').forEach(br => br.replaceWith(' '));
  const types = [];
  for (const script of all('script[type="application/ld+json"]')) {
    try {
      const data = JSON.parse(script.textContent);
      for (const item of [].concat(data?.['@graph'] || data)) {
        if (item?.['@type']) types.push(...[].concat(item['@type']).filter(t => typeof t === 'string'));
      }
    } catch { /* A broken schema is not a classification signal. */ }
  }
  const links = selector => all(selector).map(a => a.getAttribute('href')).slice(0, 500);
  return {
    page: { title: clean(doc.querySelector('title')), heading: clean(doc.querySelector('h1')),
      lang: doc.documentElement.lang, types: [...new Set(types)].slice(0, 12) },
    nav: links('header a[href], nav a[href]'), footer: links('footer a[href]'),
    links: links('a[href]'), styles: links('link[rel~="stylesheet"][href]')
  };
}

function sample() {
  const rows = [];
  for (const [label, selector] of Object.entries({ Body: 'body', Title: 'h1', Section: 'h2',
    Paragraph: 'main p,article p,p', Navigation: 'nav a,header a', Action: 'main button,main .btn,button,[role="button"]' })) {
    const el = [...document.querySelectorAll(selector)].find(el => el.getClientRects().length);
    if (!el) continue;
    const s = getComputedStyle(el);
    rows.push({ label, font: s.fontFamily.split(',')[0].replace(/['"]/g, ''), size: s.fontSize,
      weight: s.fontWeight, line: s.lineHeight, text: s.color, fill: s.backgroundColor });
  }
  const root = getComputedStyle(document.documentElement);
  const colors = [...root].filter(n => n.startsWith('--')).map(n => [n, root.getPropertyValue(n).trim()])
    .filter(([, v]) => /^#[a-f\d]{6}$/i.test(v)).slice(0, 80);
  return { rows, colors };
}

export async function collect(input, limit, get = read) {
  const entry = pageUrl(input);
  if (!entry) throw new Error('Supply a public HTTP(S) page without credentials.');
  const first = await get(entry);
  if (!first.text || !/html/i.test(first.type)) throw new Error('Use the final public HTML address. The entry was unavailable or redirected.');
  const { chromium } = await import('playwright');
  const browser = await chromium.launch();
  try {
    const context = await browser.newContext({ javaScriptEnabled: false, serviceWorkers: 'block', offline: true });
    await context.route('**/*', route => route.abort());
    const parser = await context.newPage();
    const home = await parser.evaluate(describe, first.text);
    const { urls, source, incomplete } = await discover(entry, home.links, get);
    const probe = await context.newPage();
    // Keep original cascade order. Serve cached CSS only, with no external loads.
    const sheets = {};
    for (const href of [...new Set(home.styles)].slice(0, 8)) {
      const css = pageUrl(href, entry);
      if (!css) continue;
      try {
        const r = await get(css);
        if (r.type?.includes('text/css')) sheets[css] = r.text;
      } catch { /* Count omissions in coverage. */ }
    }
    await probe.setContent('<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><body></body>');
    await probe.evaluate(({ html, sheets, entry }) => {
      const doc = new DOMParser().parseFromString(html, 'text/html');
      doc.querySelectorAll('script,meta,base,iframe,object,embed,noscript').forEach(n => n.remove());
      for (const link of doc.querySelectorAll('link')) {
        let css;
        try {
          const url = new URL(link.getAttribute('href'), entry);
          url.search = ''; url.hash = '';
          css = sheets[url.href];
        } catch { /* Ignore malformed href. */ }
        if (!css) { link.remove(); continue; }
        const style = doc.createElement('style');
        style.media = link.media;
        style.textContent = css;
        link.replaceWith(style);
      }
      document.documentElement.replaceWith(document.adoptNode(doc.documentElement));
    }, { html: first.text, sheets, entry });
    const samples = {};
    for (const width of [375, 1440]) {
      await probe.setViewportSize({ width, height: 900 });
      samples[width] = await probe.evaluate(sample);
    }
    const paths = values => [...new Set(values.map(v => pageUrl(v, entry)).filter(Boolean).map(v => new URL(v).pathname))];
    const pages = [];
    for (const url of urls.slice(0, limit)) {
      const path = new URL(url).pathname;
      try {
        const result = url === entry ? first : await get(url);
        const info = url === entry ? home : result.type?.includes('html') && await parser.evaluate(describe, result.text);
        pages.push({ path, status: result.status, ...info?.page });
      } catch { pages.push({ path, status: 0 }); }
    }
    return { entry, source, incomplete, discovered: urls.length, pages, samples,
      css: Object.keys(sheets).length + ' of ' + new Set(home.styles).size,
      nav: paths(home.nav), footer: paths(home.footer) };
  } finally { await browser.close(); }
}
