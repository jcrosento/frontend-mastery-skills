---
name: fe-inspire
description: "Reads the user's Pinterest boards through the official API v5 and Behance pages they saved, and measures palette, tags and tools into a style guide with a scripted READY, THIN, MIXED or OFF verdict, for a new site or a redesign. Use when the user says inspiration, Behance or Pinterest API. Not for saved pin images only; use fe-pinterest."
license: MIT
metadata:
  author: jcrosento
  version: "0.2.0"
---

# fe-inspire

Inspiration is evidence. This skill gathers it from two places a designer already uses, measures what can be measured, and ends every command with two lines an agent can follow without judgement: `VERDICT` and `NEXT`.

One Python script, no packages required. Python 3.9 or newer. Pillow is optional and worth having: with it, colour is measured from the pictures.

```bash
python3 skills/fe-inspire/scripts/inspire.py doctor
```

## Rules

- Pinterest is read through its official API only, with the user's own token, and only boards that account owns or has joined. Never open pinterest.com with a script or a browser tool.
- Behance is read from pages the user saved in their own browser. Never fetch behance.net with a script or a browser tool: Adobe's terms forbid automated data gathering, and its API takes no new apps. Why, and how to save a page: `references/behance.md`.
- Nothing from Pinterest is kept except the colours measured across the whole set. No pin id, title, link, picture address or picture is written; pin titles appear in the terminal only. Pinterest's developer guidelines forbid storing API data: `references/pinterest-api.md`.
- References are inspiration, not assets. Never ship or copy a pin's or a project's picture, logo, words or font files. Behance projects are credited by title, designer and link.
- One work, one vote. A pin counts once. A Behance project counts once, however many pictures it has.
- A look taken from fewer than three designers is THIN: that is following one person's work, not a style.
- The guide proposes; it does not apply. Nothing edits `design/tokens.json`, a stylesheet or a component before the user says "approve".
- The token is a secret. It lives in the environment or in a file only the user can read. Never paste it into a prompt, a file in the repo or a commit, and never print it.
- You do not grade your own work. The script judges what can be measured. Whether the result looks right is `fe-second-eye`, run by a model from another company or by the user.

## Procedure

1. `inspire.py doctor`. It says whether Pillow is installed and whether Pinterest answers. No token is fine when the user gives saved Behance pages or a folder of images. To get a token: `references/pinterest-api.md`.
2. Ask what the guide is for (which product, which audience) and whether this is a new site or a redesign. Ask for 12 to 30 references of one look. Fewer than 6 with colour is refused.
3. Collect. Give any mix of sources:

```bash
python3 skills/fe-inspire/scripts/inspire.py boards
python3 skills/fe-inspire/scripts/inspire.py collect --name <guide> --board "<board name>" --behance design/saved/*.html
```

   `--section <name>` reads one section of a board. `--folder <dir>` adds saved images, one vote each. `--max 60` caps the pins read. `--dry-run` prints the palette and writes nothing. To see what one saved page gives before collecting: `inspire.py behance <file>`.
4. Read the last two lines and do what `NEXT` says. Do not argue with the verdict and do not edit the files to change it.

| Verdict | Exit | Meaning | What you do |
|---------|------|---------|-------------|
| READY | 0 | The references agree, the evidence is broad enough, every text colour reads | Go on to step 5 |
| THIN | 1 | Too few designers, or colour came from one listed colour per reference | Ask the user for the references named; collect again |
| MIXED | 1 | More than one look: light and dark together, or no shared colours | Show the problems; ask the user to split or prune; never average two looks |
| OFF | 1 | A colour was changed so it no longer reads or is not in the references, or the code uses colours the guide lacks | Fix the lines marked `fail` |
| TOO FEW, COULD NOT RUN | 2 | Under 6 references with colour, or files missing | Do what `NEXT` says |

   Every check and its threshold: `references/verdicts.md`.
5. Look at the references yourself and fill the parts of `style-guide.md` below the measured block: three mood words and three it is not, type (name two free families, never the font in a reference), corner shape, density, imagery. Count for each: "9 of 14 references". Use the Behance evidence in the measured block as a lead, not a ruling. Do not write inside the measured block; it is replaced on every run and everything below it is kept.
6. You may change one proposed colour by hand in `tokens.proposed.json` (usually the accent, which photos average duller than the references feel). Say why under "Changed by hand", then run `inspire.py judge design/style-guide/<guide>`. OFF means the change does not read or left the references' hues.
7. Show the user the guide in plain words: the colours and what each is for, the contrast results, two fonts, corner shape, three mood words, and whose work it drew on. Stop here and wait for "approve". Then write the name and date on the "Approved by" line.
8. Plan the work. It reads the project's own style files, edits nothing, and writes `plan.md` beside the guide:

```bash
python3 skills/fe-inspire/scripts/inspire.py plan design/style-guide/<guide>
```

   - New site (no colours in the project yet): ordered steps through `fe-concept`, `fe-system` and `fe-build`.
   - Redesign: one `ROLE` line per colour saying keep, move or replace, with the file and line of what is there today; `LEFT OVER` lines for colours with no role; the fonts in use. Colour, type and corner shape change. Layout and behaviour do not, and `fe-guard` runs before any edit on a working app.
   - `--mode new` or `--mode redesign` overrides the guess. The whole project is read; `--css <dir>` narrows it to the folders that hold the screens.
   - `PLAN could not tell` (exit 2) means code is there and no colour could be read from it. Ask the user; do not pick a mode for them.
9. Do the plan's steps in order on a branch named `look/<guide>`, one commit per role.
10. Judge the build, and repeat until it prints `VERDICT READY`:

```bash
python3 skills/fe-inspire/scripts/inspire.py judge design/style-guide/<guide> --css .
```

    Each `OFF PALETTE` line is a colour in the code that the guide lacks, with its first file and line. Map it to a role or remove it. A colour the product needs (an error red, a success green) is added by name to `tokens.proposed.json` only on the user's word. `NOTE` lines say what was not judged: a dark theme, a component library's own colours, colour mixed in the browser. Check those by eye and say so.
11. Hand before and after screenshots to `fe-second-eye`. A READY from this script is measured lines only; it is not a design review.

## Hand-offs

| Next | Skill |
|------|-------|
| Make the approved colours real tokens | `fe-system`, from `tokens.proposed.json`; on an existing project `fe-extract` first |
| A layers spec exists (`design/layers/<name>/spec.json`) | `fe-layers`: `layers.mjs colour <spec> design/style-guide/<guide>/tokens.proposed.json`, then its colour gate |
| The user has pins as image files and no token | `fe-pinterest`, or `collect --folder` here |
| One reference screen to match closely | `fe-inspect` and `fe-reference` |
| Pictures in the guide's style | `fe-imagery` |
| Does it look right | `fe-second-eye`, then `fe-last-eye` |

## What you write

`collect` writes to `design/style-guide/<guide>/`: `palette.json` and `tokens.proposed.json` (the same shapes `fe-pinterest` writes, so `fe-layers` and `fe-system` read them unchanged), `inspiration.json` (the evidence: counts, Behance tags, tools, make-up, credits) and `style-guide.md`. `plan` writes `plan.md` there. You fill the by-eye half of `style-guide.md`. Saved Behance pages go in `design/saved/`, which stays out of git. Nothing else changes.

## Low-usage habits

- Run the script and read its last two lines before reading any file. The verdict costs no model usage.
- Do not paste a saved Behance page or `palette.json` into the chat. `inspire.py behance <file>` prints the twelve lines that matter.
- One collect per set of references. Change the references, not the thresholds.
- Ask a second model only at step 11, with two screenshots and the guide, not the whole repo.

## Limits

The Pinterest client follows Pinterest's published API description and was tested against a stand-in, not a live account, when this was written: run `doctor` first and report what it prints. The Behance reader follows the page structure three public parsers rely on and was tested on made-up pages; a real page may differ, which is why every fact prints where it came from and `tools`, `stats` and listed colours are marked unverified. The code reader takes hex, `rgb()`, `hsl()`, `oklch()`, `oklab()`, triplets in custom properties and Tailwind's default palette classes; it does not resolve `color-mix()`, a redefined Tailwind palette, a second theme or a component library's defaults, and says so in a `NOTE`. Layout is counted (blocks and picture shapes), not understood. Fonts are found only where a designer set them in a text block; fonts inside pictures are yours to name by eye. The verdict thresholds are reasons to look, not rulings.
