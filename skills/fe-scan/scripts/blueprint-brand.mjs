// Only declarative settings. The workbench never imports remote fonts or writes to a site.
export const fields = {
  ink: ['Text', 'color'], paper: ['Background', 'color'],
  accent: ['Action', 'color'], link: ['Link', 'color'],
  display: ['Headings', 'font'], body: ['Body type', 'font'],
  size: ['Body size · px', 16, 22], gap: ['Spacing · px', 8, 40],
  radius: ['Corner radius · px', 0, 32], width: ['Container · px', 800, 1600],
  motif: ['Motif and rationale', 'text'], voice: ['Voice and imagery', 'text'],
  reference: ['Source and permission', 'text']
};

export function defaults(p) {
  const find = (pattern, fallback) => p.palette.find(([key]) => pattern.test(key))?.[1] || fallback;
  const font = (pattern, fallback) => {
    const row = p.type.find(([label]) => pattern.test(label));
    if (!row) return fallback;
    const name = (/^(?:Title|Body)$/i.test(row[0]) ? row[1] : row[0]).split(/\s+\d/)[0].trim();
    return /^[a-z][a-z0-9 -]{0,59}$/i.test(name) ? name : fallback;
  };
  return {
    ink: find(/^(body text|ink|--ink)$/i, '#172e34'),
    paper: find(/^(body fill|paper|--paper)$/i, '#faf9f3'),
    accent: find(/^(sun|--accent|--primary|action fill)$/i, '#ffc950'),
    link: find(/^(lagoon|--teal|--link)$/i, '#075e53'),
    display: font(/^(title$|.*· display$)/i, 'Georgia'),
    body: font(/^(body$|.*· body$)/i, 'Arial'),
    size: 16, gap: 20, radius: 8, width: 1200, motif: '', voice: '', reference: ''
  };
}

export function settings(p, input) {
  const origin = new URL(p.entry).origin;
  const result = { version: 1, origin };
  if (input && (input.origin !== origin || input.version !== 1)) throw new Error('Brand origin or version differs.');
  const values = input ?? defaults(p);
  for (const [key, [,kind, max]] of Object.entries(fields)) {
    const v = values[key];
    const ok = typeof kind === 'number' ? Number.isInteger(v) && v >= kind && v <= max :
      typeof v === 'string' && (kind === 'color' ? /^#[0-9a-f]{6}$/i.test(v) :
        kind === 'font' ? /^[a-z][a-z0-9 -]{0,59}$/i.test(v) : v.length <= 240);
    if (!ok) throw new Error(kind === 'color' ? 'Use a six-digit hex color for ' + key : 'Invalid brand field ' + key);
    result[key] = v;
  }
  return result;
}
