// Shared by the agent's Cloudflare connector and the standalone Node CLI.
// Only the exact domain's deployment metadata may cross the connector boundary.
import { pageUrl } from './blueprint-source.mjs';

export async function lookupPages(host, get, account) {
  if (!account) {
    const labels = host.split('.');
    // An exact zone also lets the agent select an account in a multi-account session.
    for (let i = 0; i < Math.min(4, labels.length - 1); i++) {
      const zone = labels.slice(i).join('.');
      const response = await get('/zones', { name: zone });
      const matches = response.result.filter(z => z.name === zone);
      if (matches.length > 1) return null;
      if (matches.length) { account = matches[0].account?.id; break; }
    }
  }
  if (!account || !/^[a-f0-9]{32}$/i.test(account)) return null;
  const hits = [];
  for (let page = 1; page <= 20; page++) {
    const data = await get('/accounts/' + account + '/pages/projects', { page, per_page: 10 });
    if (!data.success || !Array.isArray(data.result)) return null;
    for (const project of data.result) {
      if (![...(project.domains || []), project.subdomain].some(d => d?.toLowerCase() === host)) continue;
      const d = project.canonical_deployment;
      const meta = d?.deployment_trigger?.metadata;
      const config = project.source?.type === 'github' && project.source.config;
      const repository = config?.owner && config?.repo_name ? config.owner + '/' + config.repo_name : undefined;
      const production = d?.environment === 'production' && meta?.branch === project.production_branch;
      hits.push({ project: project.name, domain: host, repository, branch: project.production_branch,
        commit: production ? meta.commit_hash : undefined, status: production ? d.latest_stage?.status : undefined });
    }
    const last = data.result_info?.total_pages;
    if (last ? page >= last : data.result.length < 10) return hits.length === 1 ? hits[0] : null;
  }
  return null;
}

export function connectorTask(input) {
  const url = pageUrl(input);
  if (!url) throw new Error('Use a public website URL.');
  const host = new URL(url).hostname;
  // The host is the only interpolated input. No scanned markup or provider response is code.
  return `async () => (${lookupPages.toString()})(${JSON.stringify(host)}, (path, query) => cloudflare.request({method:'GET', path, query}))`;
}

async function api(url, token) {
  const headers = { Accept: 'application/json', 'User-Agent': 'frontend-mastery-blueprint' };
  if (token) headers.Authorization = 'Bearer ' + token;
  const response = await fetch(url, { headers, method:'GET', redirect:'error', signal:AbortSignal.timeout(10000) });
  if (!response.ok) throw new Error('Metadata unavailable.');
  return response.json();
}

export function validRepo(value) {
  return typeof value === 'string' && /^[a-z0-9-]+\/[a-z0-9_.-]+$/i.test(value) &&
    !['.', '..'].includes(value.split('/')[1]);
}

// Use CLI credentials only for their fixed provider origins. An explicit --repository
// is useful on non-Pages hosts. No repository is inferred from page text.
export async function checkDeployment(entry, repository, env = process.env, request = api) {
  const host = new URL(entry).hostname;
  const evidence = { checkedAt: new Date().toISOString(), pages: {}, github: {} };
  const account = env.CLOUDFLARE_ACCOUNT_ID;
  if (env.CLOUDFLARE_API_TOKEN && account) {
    try {
      evidence.pages = await lookupPages(host, (path, query) =>
        request('https://api.cloudflare.com/client/v4' + path + '?' + new URLSearchParams(query),
          env.CLOUDFLARE_API_TOKEN), account) || {};
    } catch { /* No credentials, raw errors or unrelated project data in the report. */ }
  }
  const repo = repository ?? evidence.pages.repository;
  if (validRepo(repo)) {
    const url = 'https://api.github.com/repos/' + repo;
    const token = env.GH_TOKEN || env.GITHUB_TOKEN;
    try {
      const metadata = await request(url, token);
      if (metadata.full_name?.toLowerCase() !== repo.toLowerCase()) return evidence;
      const branch = evidence.pages.branch || metadata.default_branch;
      if (!branch || typeof branch !== 'string' || ['.', '..'].includes(branch)) return evidence;
      const ref = await request(url + '/branches/' + encodeURIComponent(branch), token);
      if (ref.name === branch) evidence.github = { repository: metadata.full_name, branch, commit: ref.commit?.sha };
    } catch { /* An inaccessible branch is unknown. */ }
  }
  return evidence;
}

export function limitEvidence(value) {
  const pick = (data, keys) => Object.fromEntries(keys.filter(k => typeof data?.[k] === 'string').map(k => [k, data[k]]));
  return { ...pick(value, ['checkedAt']),
    github: pick(value?.github, ['repository','branch','commit']),
    pages: pick(value?.pages, ['repository','branch','commit','domain','project','status']) };
}
