// Recommendations are editable. Keep observed facts on each route separate.
const recipes = {
  Home: ['Orient a first visit', 'Promise · Main choice · Evidence · Common questions', 'Choose a path', 'Can someone identify the offer and next step on a phone?'],
  Collection: ['Narrow the choice', 'Scope · Filters · Comparable cards · Empty results', 'Open a detail', 'Back restores filters and position. Show the unit on every price.'],
  Product: ['Decide whether this fits', 'Identity · Media · Price and unit · Options · Availability · Details · Terms', 'Select an option', 'Check unavailable, pending, changed totals and retry with fixtures.'],
  Article: ['Answer a specific question', 'Title · Author and date · Answer · Evidence · Related content', 'Continue to a relevant page', 'Check reading width, heading order and source dates.'],
  Contact: ['Reach the right team', 'Reason · Channel · Response expectations · Alternative', 'Choose a channel', 'Check labels, errors and confirmation without contacting anyone.'],
  Policy: ['Understand a commitment', 'Scope and date · Summary · Terms · Contact', 'Return to the decision', 'Verify the current version and deep links.'],
  Page: ['Identify the primary task', 'Heading · Answer · Proof · Next step', 'Choose the next step', 'Review this page by hand before sharing a template.']
};

function classify({ path, types = [] }) {
  if (path === '/') return 'Home';
  if (/\b(privacy|terms|refund|legal|policy)\b/i.test(path)) return 'Policy';
  if (types.includes('ContactPage') || /\/contact\b/i.test(path)) return 'Contact';
  if (types.some(t => ['CollectionPage', 'ItemList'].includes(t))) return 'Collection';
  if (types.some(t => /Article$|BlogPosting/.test(t))) return 'Article';
  if (types.some(t => ['Product', 'TouristTrip', 'HotelRoom'].includes(t))) return 'Product';
  if (/^\/(blog|news|posts)\/.+/i.test(path)) return 'Article';
  if (/^\/(shop|products|blog|news|categories)\/?$/i.test(path)) return 'Collection';
  if (/^\/(product|products|shop)\/.+/i.test(path)) return 'Product';
  return 'Page';
}

export function contract(name, job, sections, action, check, source = 'Find the source component before editing.') {
  return { name, job, sections: sections.split(' · '), action, check, source };
}

const hex = rgb => {
  const m = rgb.match(/^rgb\((\d+), (\d+), (\d+)\)$/);
  return m && '#' + m.slice(1).map(n => Number(n).toString(16).padStart(2, '0')).join('').toUpperCase();
};

export function makePlan(data) {
  const { entry, source, incomplete, discovered, pages, css, samples, nav, footer } = data;
  const routes = pages.map(page => {
    const template = classify(page);
    const parts = page.path.split('/').filter(Boolean);
    const branch = parts.length > 1 ? parts[0] : template;
    const notes = [];
    if (!page.status || page.status >= 300) notes.push('Check response');
    else if (!page.heading) notes.push('Check missing static H1');
    else if (pages.some(p => p !== page && p.heading === page.heading)) notes.push('Repeated H1');
    if (page.title && pages.some(p => p !== page && p.title === page.title)) notes.push('Repeated title');
    if (template === 'Page') notes.push('Classify manually');
    return { ...page, branch, template, note: notes.join(' · ') };
  });
  const colors = new Map();
  for (const row of samples[375].rows) for (const key of ['text','fill']) {
    const value = hex(row[key]);
    if (value && !colors.has(value)) colors.set(value, row.label + ' ' + key);
  }
  for (const [token, value] of samples[375].colors) {
    if (!colors.has(value.toUpperCase())) colors.set(value.toUpperCase(), token);
  }
  const type = samples[375].rows.map(row => {
    const large = samples[1440].rows.find(r => r.label === row.label);
    const spec = r => r.font + ' ' + r.weight + ' · ' + r.size + ' / ' + r.line;
    return [row.label, spec(row), large ? spec(large) : 'Not visible'];
  });
  return {
    version: 1, site: new URL(entry).hostname, entry, captured: new Date().toISOString(),
    goal: 'Define the audience, the decision they need to make and the event that proves success.',
    coverage: [source + ' plus entry · ' + pages.length + ' of ' + discovered + ' candidate URLs sampled.' +
      (incomplete ? ' Sitemap discovery incomplete.' : ''), 'Entry HTML and ' + css + ' linked stylesheets. Static CSS at 375 and 1440 px. Scripts and external fonts disabled. Verify in a rendered browser.'],
    findings: [
      ['Review the route list', routes.filter(r => r.note).length + ' pages flagged. Verify headings, languages and status before deciding what to reuse.'],
      ['Choose a pilot', 'Follow one high-value journey from entry to outcome. Record a baseline, constraints and unanswered questions.']
    ],
    palette: [...colors].slice(0,12).map(([value, label]) => [label, value, 'Observed sample']),
    type, typeLabels: ['Role', '375 px', '1440 px'],
    brand: [
      ['Identity', 'Confirm the wordmark, clear space, tone, approved photography and crop rules.'],
      ['Color', 'Assign text, surface, action, focus and status roles. Check each foreground against its actual surface.'],
      ['Rhythm', 'Choose one container, a spacing scale, radii and motion rules. Test narrow widths and reduced motion.']
    ],
    nav, footer, routes,
    components: [
      contract('Header', 'Identify the site and its main task', 'Skip link · Home link · Navigation · Action', 'Start the page task', 'Reserve room for focus and long labels.'),
      contract('Navigation', 'Expose the main branches', 'Current page · Branch links · Mobile toggle', 'Open a branch', 'Use the same labels on mobile. Test Escape and focus return.'),
      contract('Footer', 'Recover or get help', 'Key destinations · Contact · Policies · Ownership', 'Get support', 'Check every link and reading order at 320 px.')
    ],
    templates: [...new Set(routes.map(p => p.template))].map(name => contract(name, ...recipes[name])),
    steps: [
      ['Baseline', 'Record the audience, goal, constraints, existing URLs and mobile and desktop screenshots.'],
      ['Design', 'Review branch names, page assignments and brand roles. Prototype the shared shell and one complete journey.'],
      ['Preview', 'Compare old and new in an isolated preview. Test keyboard, touch, long text, loading, errors, SEO and performance.'],
      ['Rollout', 'Review affected URLs, redirects and rollback. After release approval compare the same metric and cohort.']
    ],
    connections: [
      ['GitHub', 'Confirm project rules and editable source files before implementation.'],
      ['Cloudflare', 'Confirm the preview policy and production branch before any push.']
    ]
  };
}

// A connector-enabled agent supplies these observations. Never accept credentials
// or a provider's full API response. Matching metadata is not release authority.
export function compareDeployment(entry, evidence) {
  const github = evidence?.github || {}, pages = evidence?.pages || {};
  const required = [github.repository, github.branch, github.commit, pages.project, pages.domain,
    pages.repository, pages.branch, pages.commit, pages.status];
  if (!required.every(v => typeof v === 'string' && v.trim()) ||
      ![github.commit, pages.commit].every(s => /^[a-f0-9]{40}$/i.test(s))) {
    return ['Deployment unknown', 'Confirm both full revisions, project, domain, status, repositories and branches.'];
  }
  const mismatch = [];
  if (new URL(entry).hostname !== pages.domain.toLowerCase()) mismatch.push('domain');
  if (github.repository.toLowerCase() !== pages.repository.toLowerCase()) mismatch.push('repository');
  if (github.branch !== pages.branch) mismatch.push('branch');
  if (github.commit.toLowerCase() !== pages.commit.toLowerCase()) mismatch.push('commit');
  if (pages.status !== 'success') mismatch.push('status');
  return mismatch.length
    ? ['Deployment differs', 'Reconcile ' + mismatch.join(', ') + ' before attributing the live page to this source.']
    : ['Deployment match', github.repository + ' on ' + github.branch + ' and Pages project ' + pages.project +
       ' agree on ' + github.commit.slice(0, 10) + ' for ' + pages.domain + '. Based on supplied metadata.'];
}
