# Founder ↔ agent contract (structure-first rebrand)

Use this when you want **no ping-pong**: structure, gates, and roles are fixed before HTML/CSS moves. Copy into a product repo as `design/FOUNDER-CONTRACT.md` and edit the checklist lines marked **FOUNDER**.

---

## 1. What “finalize structure” means

Structure is **done** when all of the following are true. Nothing below is optional for a sitewide or homepage rebuild.

| # | Artifact | Measurer (script) | Judge |
|---|-----------|-------------------|--------|
| 1 | `design/sitemap/CURRENT.json` | `fe-sitemap` `inventory.mjs` | — |
| 2 | `design/sitemap/proposed.json` | — | Agent drafts; **FOUNDER** approves nav/slugs |
| 3 | `design/sitemap/reports/*/gate.md` | `gate.mjs` **PASS** (`--strict` before nav PR) | — |
| 4 | `design/rebrand/wireframes/HOMEPAGE-WIREFRAME.md` | Matches `proposed.json` flows | **FOUNDER** signs section order |
| 5 | Brand track | — | **FOUNDER** writes “Approve Track A” or “Approve Track B” |
| 6 | `design/LESSONS.md` + `design/memory/*.jsonl` | Exists | — |
| 7 | Baseline | `project.mjs check` **READY**, `qa:ui` or `fe-ux-audit` on staging URL | — |

**Implementation rule:** No nav label changes, no new hubs, no token/CSS rebrand until rows 1–4 pass. Homepage **section reorder** may proceed in parallel only if wireframe is already signed.

---

## 2. Phase order (do not reorder)

```
CONTRACT (this doc) → SITEMAP (fe-sitemap) → WIREFRAME sign-off → BRAND sign-off
  → STRUCTURE (HTML sections) → VISUAL (tokens) → COPY+SCHEMA → GATE (responsive/perf/guard)
  → SECOND-EYE → LAST-EYE → staging QA → FOUNDER merge main
```

Booking, Apps Script, payment `functions/`, and `booking.js` are **out of scope** unless **FOUNDER** says otherwise in the same message.

---

## 3. Who decides which skill runs

You are not expected to memorize 40 skills. **Three layers** pick them:

| Layer | What it is | Your role |
|-------|------------|-----------|
| **Conductor** | `fe-master` triage + `project.mjs brief` | Say the **job** (“finalize sitemap”, “homepage only”, “inspiration board”). Brief prints the ordered steps. |
| **Always-on rule** | `.cursor/rules/frontend-mastery.mdc` (after `project.mjs setup`) | Binds three phrases: “Improve this project”, “Pinterest board”, “Inspiration”. |
| **Project law** | `AGENTS.md`, `DESIGN.md` | Stricter than generic skills. Agent must read them first. |

**Explicit overrides (you):**

- Name a skill: `/fe-sitemap`, “run gate.mjs strict”, “stop after concept”.
- Name a **stop**: “docs only”, “ASK before CSS”, “no merge”.
- Name a **track**: Track A / Track B.

**Agent must not:** skip `brief`, skip a gate because it is slow, or swap `fe-seo` for `fe-sitemap` (different jobs).

### Skill map (minimum for Seatours-style rebuild)

| When you care about… | Skill | Not this |
|----------------------|--------|----------|
| Pages, products, flows, nav | `fe-sitemap` | `fe-seo` (XML/crawl only) |
| Crawl, canonical, index | `fe-seo` | `fe-sitemap` |
| Keywords per page | `fe-keywords` | `fe-seo` |
| Look / five directions | `fe-concept` | Before sitemap signed for sitewide |
| Pinterest / Behance mood | `fe-inspire`, `fe-pinterest` | Track B only until you approve |
| Build HTML/CSS | `fe-build` | Before wireframe + sitemap gate |
| UI-only safety | `fe-guard` | Never disabled to “make it pass” |
| Phones / widths | `fe-responsive` | Self-opinion |
| Speed | `fe-perf` | Guessing Core Web Vitals |
| Taste / merge opinion | `fe-second-eye`, `fe-last-eye` | Same model that built the screen |

---

## 4. How Composer reads skills and prompts

Rough model (Cursor Agent):

1. **Every turn** loads the **one-line `description`** from each installed skill (short; ~60 words). That is how the agent *notices* a skill might apply.
2. **Full `SKILL.md`** is read when the task matches the description, you type `/skill-name`, or the always-on rule / `brief` names it. **If the agent names a skill but did not read `SKILL.md`, that is a leak.**
3. **`AGENTS.md` + `DESIGN.md` + always-on rule** apply on every turn in that project.
4. **Your latest message wins** on scope (“structure only”, “approve Track A”, “stop”).

**Your relationship with the agent:**

| You say | Agent must |
|---------|------------|
| **Approve** (track, wireframe, sitemap, mood board) | Implement only what was approved |
| **ASK** / script prints STUCK | Stop; plain language; no more commits |
| **Proceed** (without approve on gates) | May only do **measured** work (inventory, baseline, drafts)—not nav/tokens |
| **Improve this project** | Three fixes, one PR, stop with next three |
| Silence on a gate | Treat as **not approved** |

You are the **judge of record** for slugs, nav, brand track, and merge to `main`. Scripts are the **judge of record** for numbers (gate, guard, lighthouse, axe).

---

## 5. Known leaks (where back-and-forth comes from)

| Leak | Symptom | Fix |
|------|---------|-----|
| **No machine sitemap** | Markdown IA only; nav drifts | `proposed.json` + `gate.mjs --strict` |
| **Self-graded UI** | “Looks great” with no second model | `fe-second-eye` before merge; say “self-graded” if skipped |
| **Builder merged own score** | `fe-last-eye` with same model family | `fe-last-eye` refuses; use other-family judge |
| **Skill sprawl** | Random skills, wrong order | `project.mjs brief` only; you name exceptions |
| **Parallel PRs** | #264 structure + nav rename conflict | Merge order: foundation → sitemap gate → structure → visual |
| **“Proceed” = approve** | Tokens change without Track sign-off | Require literal “Approve Track A/B” |
| **SEO Layer C** | H1/title/slug changed casually | `frozenPaths` in `proposed.json`; founder for any exception |
| **Staging vs feature branch** | Cloudflare `staging` vs `cursor/*` | Pick one promotion path in `STAGING_WORKFLOW.md` |
| **Local vs preview** | `/api` 404 on static serve | QA booking on `*.pages.dev` |
| **Skill body not read** | Script run wrong | You: “read fe-sitemap SKILL.md and paste the procedure” |
| **Too many fixes per run** | Huge PR, no review | Rule: **three commits per “Improve”** |

---

## 6. How output stays solid

| Layer | Mechanism |
|-------|-----------|
| **Measured** | Scripts exit 0/1: `gate.mjs`, `guard.mjs`, `seo-hygiene.mjs`, `fe-ux-audit`, `fe-perf`, `qa:ui:*` |
| **Scoped** | `guard_scope.py` / `fe-guard` file list |
| **Remembered** | `design/LESSONS.md`, `design/memory/<project>.jsonl` read before build |
| **Opinion** | `fe-second-eye` (blind, other model family, both orders) |
| **Merge** | `fe-last-eye` → only **`VERDICT MERGE`** |
| **Human** | Founder merge `main`; ops tab / sheet rows per `AGENTS.md` |

**Solid** means: gate PASS, guard PASS, baseline remeasured after each commit, second-eye on homepage before staging→main, you signed structure and brand.

---

## 7. FOUNDER sign-off block (copy, fill, paste in chat)

```text
Structure gate:
- [ ] I approve design/sitemap/proposed.json (or attached summary)
- [ ] I approve homepage wireframe section order
- [ ] Brand: Approve Track A | Approve Track B (inspiration source: ___)

Agent may implement: structure / visual / copy / merge (circle one phase only)

Out of scope for this phase: booking logic, payments, new URLs (yes/no)
```

Until this block is filled for **structure**, agents should only run inventory, gate drafts, baselines, and docs.

---

## 8. Install reference

```bash
npx skills add jcrosento/frontend-mastery-skills -a cursor -y
node .agents/skills/fe-master/scripts/project.mjs setup
node .agents/skills/fe-master/scripts/project.mjs check   # READY
```

`fe-sitemap` ships with the skills pack after PR merge; until then use paths under `skills/fe-sitemap/` in the skills clone.