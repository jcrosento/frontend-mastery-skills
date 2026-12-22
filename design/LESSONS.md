# LESSONS.md — what the master agent learned

Format: date · context · what happened · root cause · fix · rule going forward. Business and analytics figures stay in private baseline folders, not here.

## 2026-12-23 · a missing link can still be a rendering bug

In a fictional ticket migration, both a bare label and the required span passed a check for the absence of the old link. The renderer and its own test shared the same mistake. The independent output example caught it. [Reuse a distinguishing assertion](../skills/fe-regress/references/behavior-trace.md) before writing another test.

## 2026-12-08 · where the free space goes

- **A paragraph inset from its heading is not justified text.** Root cause: on a phone with the grid overlay on, the hero title sat on the content edge and five thumbnails already shared one gap, but an open accordion set its body about 64px further in than the title while the letters stayed left-aligned. The closed rows were already 44px apart. The missing rule was distribution, not another column count. Fix: `fe-foundations` now separates justified text (still refused) from where free space goes. Peers share one gap token. A filling row is equal tracks, and the track count is the peer count. `space-between` is only a two-end row. A heading and its body share one inset. Rule: do not set `text-align: justify` to even out a block that has a second padding, and do not force five peers onto four page columns.

## 2026-12-07 · layout decisions before layout edits

- **A cheat sheet is not a column count.** Root cause: grid pins show 4, 8, and 12 columns with several margins, and a phone overlay makes 8 columns look plausible. On a 390px screen, 8 columns are about 30px wide, so type cannot sit on them. A second gold button (sheet plus sticky bar) and a centered eyebrow over a left heading were grouping problems, not column problems. Fix: `fe-foundations` writes a decision card first. Phone stays 4 columns. Flex aligns a row. Grid places a region that has both axes. Body text stays left. One primary action per screenful. Rule: do not edit spacing until the card exists, and do not invent a pixel the scale does not have.

## 2026-11-17 · the last call before a merge

- **A jury score is not a merge.** Root cause: fe-judge can say SHIP while animation, the reference, or the backend was never the last word, and the same miss comes back in the next chat because nothing was written on that project. Fix: fe-last-eye scores ten lines and allows a merge only when every line is 8 or higher. A miss is logged by fe-memory on that project and handed back to the builder as a reprompt. The same finding is not logged twice. The third distinct miss stops and asks. Rule: do not merge on a jury line. Do not start a second build on a finding the memory already has.

## 2026-11-17 · consistency across a company's products

- **One palette is the wrong fix for a family of brands.** Root cause: fe-consistency's multi-site mode told the agent to collapse every site onto one accent. That makes a booking site, a finance app and an ops tool look like copies, and it is a brand change. Fix: fe-family splits shared craft (spacing, controls, focus, type ratio, icons, motion, the six states, form grammar, signed-in frame) from per-product palette and voice. fe-drift fails if the numbers diverge or two brands share a brand color. Rule: same brand, several domains, stays in fe-consistency. Different brands share craft only.

## 2026-11-08 · first real run of the scan pipeline (vibe-coded travel site)

### Tooling
- **Monkey test crashed deep-scan** (`Execution context was destroyed`). Root cause: the click guard only blocked external/_blank links, so gremlins followed an internal link and the page navigated mid-horde. Fix: preventDefault on every anchor click, abort main-frame navigations at the network layer, wrap post-horde reads in `safe()`, write the report in `finally`. Rule: anything that injects random input must pin the page.
- **Folder dates were UTC** while the operator was on PHT. Fix: `run-all.mjs` computes a local-date stamp once and passes it via `FE_SCAN_STAMP`. Rule: one stamp per run, shared by all scripts.
- **Cookie banner invalidated hover probes** (several CTAs returned `err`). Fix: `elements.mjs` probes twice — as-is (records overlay interference as a UX defect via `coveredBy`/`BLOCKED`) and after dismissing the banner. Rule: overlays are findings, not noise; measure both states.
- **Plain fetches were challenged by Cloudflare** on robots.txt/sitemap.xml and on two other sites while Googlebot was fine. Fix: `crawlers.mjs` bot-access matrix with 9 user agents and challenge detection. Rule: always test crawler access; AI search engines are now traffic.
- **`require` inside an ES module** slipped into the first draft of `run-all.mjs`; caught by `node --check` before push. Rule: `npm run check` (syntax + selftests + dry-run) before every commit to scripts.
- **Markdown pasted into zsh** (`[https://…](https://…)`) and a **root-owned npm cache** cost time. Rule: README shows copyable plain commands; `npm run setup` first.
- **Hundreds of MB pushed** because every section screenshot was committed. Fix: `.gitignore` keeps only fold.png per device plus summaries. Rule: commit evidence, not bulk.

### Design / performance (proven findings, pattern level)
- Large CLS attributed to the main container: unsized hero/video poster. Rule: every hero reserves its height (`aspect-ratio`/`min-height`) before media loads; render one hero, not mobile+desktop twins.
- LCP element was a hero poster image that was not preloaded. Rule: preload the LCP image with `fetchpriority=high`; never lazy-load it.
- Double-digit font weight combos and 20+ font sizes, several radii and text colors; system font leaking into widgets. Rule: tokens first; lint for literal values.
- Header tap targets under 44 px on every page/device; dozens of tap pairs closer than 8 px. Rule: nav and close buttons are 44 px minimum with 8 px gaps.
- Sub-16 px text on most mobile sections from nested `em`. Rule: 16 px floor, rem-based fluid scale.
- Hero top padding several times the bottom padding, pushing the offer below the fold. Rule: top/bottom padding ratio <= 2:1.
- robots.txt disallowed a script needed to render booking; FAQPage schema on pages without visible FAQ; duplicate Organization schema. Rule: seo-hygiene before every release.

### SEO / conversion (pattern level)
- Traffic was overwhelmingly brand; the money keyword cluster sat on page 2 split across many competing URLs. Rule: one intent, one URL; consolidate before writing more pages.
- A destination page with high impressions and near-zero CTR served a product page to informational intent. Rule: match the page type to the query intent.
