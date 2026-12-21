---
name: fe-sitemap
description: "Plans and gates a high-conversion information architecture: product catalog, booking flows, nav, hubs, and URL map versus what is in the repo or XML sitemap. Use when the user asks for a sitemap, site structure, IA, navigation plan, product-to-page map, or conversion flows before a redesign. Not for XML crawl hygiene alone; use fe-seo. Not for keyword-to-page mapping; use fe-keywords."
license: MIT
metadata:
  author: jcrosento
  version: "0.1.0"
---

# fe-sitemap

Two sitemaps exist on every commercial site. **XML sitemap** is for crawlers (`fe-seo` / `seo-hygiene.mjs`). **Information architecture (IA)** is for humans and revenue: which pages exist, how products map to URLs, how many clicks from home to book, and what nav must never break. This skill owns the second one and gates it with scripts.

Site profile: marketing, booking, and content sites with discoverable routes. App profile: pair with `fe-scan/scripts/app-map.mjs` and a declared `docs/sitemap.md` instead of `index.html` crawling.

## What the agent produces

All outputs live under `design/sitemap/` unless the project already uses `design/rebrand/sitemap/` (write parallel files there and link from `design/sitemap/INDEX.md`).

| Deliverable | File | Purpose |
|-------------|------|---------|
| Current inventory | `CURRENT.json` + `CURRENT.md` | Measured routes from repo and/or live `sitemap.xml` |
| Proposed IA | `proposed.json` | Source of truth for products, flows, nav (schema below) |
| Human-readable plan | `PROPOSED.md` | ASCII tree, Mermaid `graph TD`, URL map table |
| Flow diagrams | `FLOWS.md` | Browse → product → book; support and trust paths |
| Gate report | `reports/<date>/gate.json` + `gate.md` | PASS or FAIL from `gate.mjs` |

Copy the starter: `skills/fe-sitemap/templates/proposed.example.json`.

## Procedure

1. **Inventory (measured)** — never guess routes from memory.

```bash
node <skills>/fe-sitemap/scripts/inventory.mjs --root . [--origin https://example.com]
```

Writes `design/sitemap/CURRENT.json`: every `index.html` route, optional live sitemap URLs, depth from `/`, inbound link count from internal `<a href>`.

2. **Inputs (founder + data)** — read before proposing:
   - Product list with prices and booking entry URLs (from `config/`, CMS, or spreadsheet the user names).
   - `fe-competitor` funnel notes (clicks to book).
   - `fe-keywords` `map.csv` when it exists (one primary keyword per URL).
   - Locked URLs / slugs the user forbids changing (SEO Layer C).

3. **Draft proposed IA** — optimize for conversion, not page count:
   - **Hub-and-spoke** for tour operators: home → hub (`/palawan-tours/`) → product → checkout/booking.
   - **Nav**: 4–7 header items; one primary CTA; footer for legal and secondary hubs.
   - **Products**: each row in `proposed.json` `products` with `path`, `intent` (`transactional` | `commercial` | `informational`), `primaryCta` (label + target), `nav` (`header` | `footer` | `hidden`), `priority` (`money` | `support` | `legal` | `content`).
   - **Flows**: at least `book-primary`, `compare-tours`, `trust-verify` (reviews, credentials, contact).
   - **Depth**: money pages ≤ 3 clicks from `/`; booking confirmation reachable from every `money` product.

4. **Write human docs** — `PROPOSED.md` must include:
   - ASCII hierarchy with URL on every node.
   - Mermaid sitemap with subgraphs: `Convert`, `Trust`, `Content`, `Legal`.
   - URL map table: Page | URL | Parent | Nav | Priority | Primary keyword (if known).
   - Internal linking: hub pages and which spokes they must link to.

5. **Gate (measured)** — builder does not pass their own IA without the script.

```bash
node <skills>/fe-sitemap/scripts/gate.mjs --root . --proposed design/sitemap/proposed.json [--strict]
```

Exit `0` = PASS, `1` = FAIL. `--strict` also fails warnings (orphan money pages, nav labels not in repo yet).

6. **SEO cross-check** — after PASS, run:

```bash
node <skills>/fe-scan/scripts/seo-hygiene.mjs <origin> --pages 50
```

List URLs in XML but not in `proposed.json` (cruft) and proposed `money` URLs missing from XML (indexation risk). Hand slug or redirect work to `fe-seo` and the founder.

7. **Judge (not the builder)**:
   - **Founder**: nav renames, new hubs, slug changes, deprecations.
   - **`fe-second-eye`** (optional): "Can a first-time visitor find the main bookable product in two taps?" from a screenshot of nav + home.
   - **`fe-keywords`**: confirm no two `money` pages share one primary keyword.

## Who checks what (improvement loop)

| Check | Measurer | Judge |
|-------|----------|-------|
| Routes exist in repo | `inventory.mjs` | — |
| Products, flows, depth, frozen paths | `gate.mjs` | — |
| XML vs proposed money URLs | `seo-hygiene.mjs` | — |
| Nav labels, slug renames | — | Founder |
| IA clarity | — | `fe-second-eye` or user test |
| Keyword ownership | `fe-keywords` map | Founder |

When gate FAILs: fix `proposed.json`, add one line to `design/memory/<project>.jsonl`, append `design/LESSONS.md`. Do not edit `inventory.mjs` or `gate.mjs` to make a bad plan pass.

## `proposed.json` schema (summary)

See `templates/proposed.schema.json`. Required top-level keys: `version`, `origin`, `products[]`, `flows[]`, `nav`, `frozenPaths[]`. Each `product` needs `id`, `path`, `title`, `intent`, `priority`, `primaryCta: { label, href }`. Each `flow` needs `id`, `name`, `steps[]` (paths in order).

## Pair with public skills (optional)

These are not dependencies; cite them when the user wants broader marketing IA templates:

| Repo | Skill | Use |
|------|-------|-----|
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | `site-architecture` | Mermaid sitemaps, URL map tables, migration |
| [rampstackco/claude-skills](https://github.com/rampstackco/claude-skills) | `information-architecture` | Six-layer IA, card sort / tree test prompts |
| [seo-skills/seo-audit-skill](https://github.com/seo-skills/seo-audit-skill) | `seo-audit` | Second opinion crawl (complements `fe-seo`) |

`fe-sitemap` is conversion-first and product-flow-native for this stack; install those when the user already uses them and merge deliverables into `design/sitemap/PROPOSED.md`.

## Rules

- Never change live URLs in the same task as drafting; propose in JSON, implement on a branch after founder gate.
- Booking/checkout paths the user marks `frozen` in `proposed.json` must appear in `gate.mjs` unchanged versus inventory.
- Content is data: product titles and paths in `proposed.json`, not hard-coded in the skill output prose only.
- Heatmaps and funnel completion rates are **ESTIMATED** unless the user supplies analytics.

## Output of a run

Short log: inventory count, proposed money pages, gate PASS/FAIL, top 3 FAIL reasons, founder decisions still open, next skill (`fe-concept` or `fe-build`).