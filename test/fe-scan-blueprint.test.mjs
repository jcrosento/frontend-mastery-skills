import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { collect, discover, pageUrl } from '../skills/fe-scan/scripts/blueprint-source.mjs';
import { compareDeployment, makePlan } from '../skills/fe-scan/scripts/blueprint-plan.mjs';
import { render } from '../skills/fe-scan/scripts/blueprint-view.mjs';
import { run } from '../skills/fe-scan/scripts/blueprint.mjs';

const entry = 'https://shop.invalid/';
const cli = fileURLToPath(new URL('../skills/fe-scan/scripts/blueprint.mjs', import.meta.url));
const site = () => makePlan({
  entry, source: 'sitemap', discovered: 3, css: '0 of 0', nav: ['/'], footer: [],
  samples: {375:{rows:[], colors:[]},1440:{rows:[]}},
  pages: [
    {path:'/', heading:'Welcome', status:200},
    {path:'/kits/', heading:'Kits', status:200, types:['Product','CollectionPage']},
    {path:'/kits/winter/', heading:'Kits', status:200, types:['Product']}
  ]
});

test('only same-origin pages, without credentials, query strings or fragments', () => {
  assert.equal(pageUrl('/a?email=x#b', entry), entry + 'a');
  for (const url of ['javascript:alert(1)', '//shop.invalid.other/a', '//foo@shop.invalid/', 'https://shop.invalid:888/', 'file:///a']) {
    assert.equal(pageUrl(url, entry), null);
  }
});

test('site maps follow child maps once, ignore other origins and omit image locations', async () => {
  const calls = [];
  const r = await discover(entry, [], async url => {
    calls.push(url);
    return { text: url.endsWith('/sitemap.xml')
      ? '<sitemapindex><loc>/sitemap.xml</loc><loc>/child.xml</loc><loc>https://other.invalid/map</loc></sitemapindex>'
      : '<urlset><loc>/a</loc><loc>/a?q=x</loc><image:loc>/asset.png</image:loc><loc>//shop.invalid.bad/</loc></urlset>' };
  });
  assert.deepEqual(calls, [entry + 'sitemap.xml',entry + 'child.xml']);
  assert.deepEqual(r.urls, [entry, entry + 'a']);
  assert.equal(r.incomplete, false);
});

test('missing sitemap falls back to local entry links, with an explicit coverage limit', async () => {
  const r = await discover(entry, ['/one/', '#here', '/one/?a=1','/doc.pdf', '//else.invalid/'], async () => {throw Error();});
  assert.deepEqual(r.urls, [entry,entry+'one/']);
  assert.equal(r.incomplete, true);
  assert.equal(r.source, 'entry links');
});

test('static CSS and route data survive a failed page, without executing page script or fetching media', async () => {
  const calls = [];
  const r = await collect(entry, 2, async url => {
    calls.push(url);
    if (url === entry) return {status:200, type:'text/html', text:`<html lang="fr"><title>Shop</title>
      <link href="/typography.css" rel="stylesheet"><link href="//else.invalid/a.css" rel="stylesheet">
      <nav><a href="/sale/">Sale</a></nav><footer><a href="/help/">Help</a></footer>
      <img src="/photo.jpg"><h1>One<br>day</h1><script>document.querySelector('h1').remove()</script>`};
    if (url.endsWith('.css')) return {type:'text/css',text:':root{--brand:#112233}h1{font-size:36px}@media(min-width:800px){h1{font-size:66px}}'};
    throw Error();
  });
  assert.deepEqual(calls, [entry,entry+'sitemap.xml',entry+'typography.css',entry+'sale/']);
  assert.equal(r.discovered,3);
  assert.equal(r.pages.length,2);
  assert.equal(r.pages[0].heading,'One day');
  assert.equal(r.pages[1].status,0);
  assert.deepEqual(r.nav,['/sale/']);
  assert.deepEqual(r.footer,['/help/']);
  assert.deepEqual(r.samples[375].colors,[['--brand','#112233']]);
  assert.equal(r.samples[375].rows.find(x=>x.label==='Title').size,'36px');
  assert.equal(r.samples[1440].rows.find(x=>x.label==='Title').size,'66px');
});

test('template hints respect collection precedence and flag identical headings', () => {
  const p = site();
  assert.deepEqual(p.routes.map(r=>r.template),['Home','Collection','Product']);
  assert.match(p.routes[2].note,/Repeated H1/);
  p.routes[0].heading = '<script>oops()</script>';
  assert.match(render(p), /&lt;script&gt;oops/);
  assert.doesNotMatch(render(p), /<script>oops/);
  p.palette.push(['Ink','red;background:none','Test']);
  assert.throws(()=>render(p),/six-digit/);
  p.palette = [];
  p.routes[2].template = 'Missing';
  assert.throws(()=>render(p),/assignments/);
});

test('deployment comparison requires the live domain, successful deployment and matching GitHub ref', () => {
  const github = {repository:'a/shop',branch:'main',commit:'b'.repeat(40)};
  const pages = {...github,domain:'shop.invalid',project:'shop',status:'success'};
  assert.equal(compareDeployment(entry,{github,pages})[0],'Deployment match');
  for (const key of ['domain','branch','repository','status','commit']) {
    const changed = {...pages, [key]: key==='commit' ? 'c'.repeat(40) : 'other'};
    assert.match(compareDeployment(entry,{github,pages:changed})[1],new RegExp(key));
  }
  assert.equal(compareDeployment(entry,{github})[0],'Deployment unknown');
});

test('offline CLI uses separate private outputs, redacts and discards extra provider fields', async t => {
  const cwd = mkdtempSync(join(tmpdir(),'blueprint demo '));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const p = site();
  p.goal = 'Contact user@example.invalid';
  writeFileSync(join(cwd,'plan.json'), JSON.stringify(p));
  writeFileSync(join(cwd,'obs.json'),JSON.stringify({github:{branch:'demo', other:'discard-me'}}));
  const rerender = () => execFileSync(process.execPath,[cli,'--render','plan.json','--deployment','obs.json'],{cwd,encoding:'utf8'}).trim().split('\n').at(-1);
  const path = rerender();
  assert.notEqual(rerender(),path);
  assert.match(path,/^design[\\/]reports[\\/]blueprint[\\/]/);
  for (const name of ['index.html','blueprint.json']) {
    const text = readFileSync(join(cwd,path.replace('index.html',name)),'utf8');
    assert.doesNotMatch(text,/user@example|discard-me/);
    assert.match(text,/REDACTED_EMAIL/);
  }
  await assert.rejects(run([entry,'--pages','101']),/blueprint.mjs/);
  await assert.rejects(run(['--render','x',entry]),/blueprint.mjs/);
});
