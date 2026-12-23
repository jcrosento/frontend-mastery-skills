import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';
import { chromium } from 'playwright';
import { lookupPages, checkDeployment, limitEvidence, connectorTask } from '../skills/fe-scan/scripts/blueprint-connectors.mjs';
import { settings } from '../skills/fe-scan/scripts/blueprint-brand.mjs';
import { makePlan, compareDeployment } from '../skills/fe-scan/scripts/blueprint-plan.mjs';
import { run } from '../skills/fe-scan/scripts/blueprint.mjs';
import { ruleText } from '../skills/fe-master/scripts/project.mjs';

const host = 'www.demo.invalid', entry = 'https://' + host + '/';
const account = '1'.repeat(32), commit = '2'.repeat(40);
const project = {
  name:'store', domains:[host], source:{type:'github',config:{owner:'demo', repo_name:'store'}},
  production_branch:'release/v2', canonical_deployment:{
    environment:'production', deployment_trigger:{metadata:{branch:'release/v2', commit_hash:commit}},
    latest_stage:{status:'success'}
  }, latest_deployment:{environment:'preview'}, unrelated:'never capture'
};
const env = {CLOUDFLARE_API_TOKEN:'cf-test', CLOUDFLARE_ACCOUNT_ID:account, GH_TOKEN:'gh-test'};
const pages = (...projects) => ({success:true, result:projects, result_info:{total_pages:1}});

test('uses only the matching domain and the canonical deployment, resolves the production branch', async () => {
  const reads = [];
  const check = await checkDeployment(entry, undefined, env, async (url, token) => {
    reads.push([url,token]);
    if (reads.length === 1) return pages({...project,domains:[host+'.elsewhere']},project);
    if (reads.length === 2) return {full_name:'demo/store', default_branch:'main'};
    return {name:'release/v2',commit:{sha:commit}};
  });
  assert.deepEqual(reads, [
    ['https://api.cloudflare.com/client/v4/accounts/'+account+'/pages/projects?page=1&per_page=10','cf-test'],
    ['https://api.github.com/repos/demo/store','gh-test'],
    ['https://api.github.com/repos/demo/store/branches/release%2Fv2','gh-test']
  ]);
  assert.equal(compareDeployment(entry, check)[0],'Deployment match');
  assert.doesNotMatch(JSON.stringify(check),/never capture|cf-test|gh-test/);
});

test('agent lookup checks exact zone names, paginates and drops ambiguous assignments', async () => {
  const get = async (path, query) => {
    if (path === '/zones') return pages({name:'demo.invalid',account:{id:account}});
    assert.equal(path,'/accounts/'+account+'/pages/projects');
    return {...pages(query.page === 2 ? project : {...project,domains:[]}), result_info:{total_pages:2}};
  };
  assert.equal((await lookupPages(host,get)).commit,commit);
  assert.equal(await lookupPages(host,async()=>pages(project,project),account),null);
  assert.equal(await lookupPages(host,async()=>pages({...project,domains:['evil'+host]}),account),null);
  const code = await run([entry+'?secret=omit','--connector-task']);
  assert.equal(code,connectorTask(entry));
  assert.doesNotMatch(code,/secret|omit/);
  assert.match(code,/method:'GET'/);
});

test('a preview, the wrong deployment branch and missing credentials cannot prove production', async () => {
  for (const d of [{...project.canonical_deployment,environment:'preview'},
    {...project.canonical_deployment,deployment_trigger:{metadata:{branch:'dev',commit_hash:commit}}}]) {
    const match = await lookupPages(host,async()=>pages({...project,canonical_deployment:d}),account);
    assert.equal(match.commit,undefined);
  }
  let count = 0;
  const missing = await checkDeployment(entry, undefined, {}, () => count++);
  assert.equal(count,0);
  assert.equal(compareDeployment(entry,missing)[0],'Deployment unknown');
  const inaccessible = await checkDeployment(entry,undefined,env,async()=>{throw Error('raw account error');});
  assert.doesNotMatch(JSON.stringify(inaccessible),/raw account error/);
  assert.equal(compareDeployment(entry,inaccessible)[0],'Deployment unknown');
  const explicit = await checkDeployment(entry,'demo/store',{},async url=>url.endsWith('/store')?
    {full_name:'demo/store',default_branch:'main'}:{name:'main',commit:{sha:commit}});
  assert.equal(explicit.github.commit,commit);
  assert.equal(compareDeployment(entry,explicit)[0],'Deployment unknown');
  assert.deepEqual(limitEvidence({github:{branch:'a',extra:'discard'},pages:{},other:'x'}),{github:{branch:'a'},pages:{}});
  await assert.rejects(run([entry,'--repository','bad/../repo']),/blueprint.mjs/);
});

const plan = () => makePlan({entry,source:'sitemap',discovered:1,css:'0 of 0',nav:[],footer:[],
  samples:{375:{rows:[],colors:[]},1440:{rows:[]}},pages:[{path:'/',heading:'A trip',status:200}]});

test('a saved brand is tied to the site and accepts only constrained tokens', () => {
  const p = plan();
  const defaults = settings(p);
  for (const override of [{origin:'https://other.invalid'}, {size:10}, {radius:-1}, {gap:4.2},
    {ink:'invalid'}, {display:'url(fake)'}, {body:'Georgia";'},{reference:'x'.repeat(241)}]) {
    assert.throws(()=>settings(p,{...defaults,...override}));
  }
  assert.equal(settings(p,{...defaults,radius:0}).radius,0);
});

test('brand preview handles contrast, downloads, offline reload, narrow screens and resets', async t => {
  const dir = mkdtempSync(join(tmpdir(),'brand-'));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const cli = fileURLToPath(new URL('../skills/fe-scan/scripts/blueprint.mjs',import.meta.url));
  const open = (...extra) => join(dir,execFileSync(process.execPath,[cli,'--render','plan.json',...extra],
    {cwd:dir,encoding:'utf8'}).trim().split('\n').at(-1));
  const p=plan();
  p.routes[0].heading = '</h4><img src=x> Test';
  writeFileSync(join(dir,'plan.json'), JSON.stringify(p));
  const browser=await chromium.launch();
  t.after(()=>browser.close());
  const page=await browser.newPage({offline:true,acceptDownloads:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url())) errors.push('Unexpected request');});
  await page.goto(pathToFileURL(open()).href);
  for(const width of [320,375,768,1024,1440]){
    await page.setViewportSize({width,height:900});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  }
  assert.equal(await page.locator('#specimen img').count(),0);
  const ink=page.locator('[name=ink]');
  await ink.fill('#faf9f3');
  assert.equal(await page.locator('#saveCSS').isDisabled(),true);
  await ink.fill('#14302f');
  assert.equal(await page.locator('#saveCSS').isDisabled(),false);
  await page.locator('[name=radius]').fill('22');
  await page.locator('[name=motif]').fill('Lines from the coast');
  await page.locator('[name=reference]').fill('</textarea><script>fail()</script>');
  for (const [id,file] of [['saveBrand','brand.json'],['saveCSS','brand.css']]) {
    const downloaded=page.waitForEvent('download',{timeout:4000});
    await page.locator('#'+id).click();
    await (await downloaded).saveAs(join(dir,file));
  }
  assert.match(readFileSync(join(dir,'brand.css'),'utf8'),/--site-radius: 22px/);
  await page.locator('button[type=reset]').click();
  assert.equal(await page.locator('[name=radius]').inputValue(),'8');
  await page.goto(pathToFileURL(open('--brand','brand.json')).href);
  assert.equal(await page.locator('[name=motif]').inputValue(),'Lines from the coast');
  assert.equal(await page.locator('#specimen').evaluate(el=>getComputedStyle(el).borderRadius),'22px');
  assert.deepEqual(errors,[]);
});

test('pasted URL default reaches both agent and installed rule ahead of edits', () => {
  const rule = ruleText('.agents/skills');
  for (const content of [rule, ...['../AGENTS.md','../skills/fe-master/SKILL.md'].map(p=>readFileSync(new URL(p,import.meta.url),'utf8'))]) {
    assert.match(content,/blueprint\.mjs/);
    assert.match(content,/GitHub and Cloudflare/);
    assert.match(content,/URL alone/i);
  }
  assert.ok(rule.indexOf('blueprint.mjs') < rule.indexOf('## "Improve this project"'));
});
