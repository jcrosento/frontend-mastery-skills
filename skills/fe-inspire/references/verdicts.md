# Verdicts: what is checked, and what is not

Every `collect` and `judge` ends with two lines:

```
VERDICT READY  The references agree, the evidence is broad enough and every text colour reads.
NEXT Show the user style-guide.md and wait for "approve". Apply nothing before that.
```

The verdict is the worst result of the checks below. The same files give the same verdict every time, on any machine, whichever model is driving. That is the point: a small, fast model can run the whole flow by doing what `NEXT` says.

| Verdict | Exit | When |
|---------|------|------|
| READY | 0 | Every check passed |
| THIN | 1 | A breadth check failed and nothing worse did |
| MIXED | 1 | The references are more than one look |
| OFF | 1 | A contrast, backing or code check failed. Wins over MIXED and THIN |
| TOO FEW | 2 | Fewer than 6 references had colour. Nothing was written |
| COULD NOT RUN | 2 | A file is missing or is not what it should be |

## The checks

Each prints as `CHECK pass` or `CHECK fail`, with the number it measured.

| Check | Fails when | Verdict |
|-------|-----------|---------|
| the references agree on one look | Under 60% of the set's colour is shared by half the references or more; or light and dark references are mixed; or the strongest colour is in under half of them, or cannot be made to read on the canvas | MIXED |
| the look comes from more than one designer | Behance projects are over half the references and they come from fewer than 3 designers | THIN |
| colour was measured from the pictures | Over half the references gave one listed colour each, because Pillow is missing or the pictures were not saved | THIN |
| text reads on canvas | Contrast under 7:1 | OFF |
| text-muted reads on canvas | Under 4.5:1 | OFF |
| accent reads on canvas | Under 4.5:1 | OFF |
| on-accent reads on accent | Under 4.5:1 | OFF |
| accent (and support) is a colour the references show | Its hue is more than 30 degrees from every strong colour seen in the set | OFF |
| style files were found to check (`--css`) | No style, markup or script file under the folders given | OFF |
| colour could be read from the code (`--css`) | Files were found and not one colour could be read from them. A check that read nothing is not a pass | OFF |
| the code uses only the guide's colours (`--css`) | A colour in the code is further than 0.02 in OKLab from every colour in the guide. Run only when colour was read | OFF |

`NOTE` lines do not change the verdict: fewer than 12 references, a role changed by hand, or a guide with no `inspiration.json` (one written by `fe-pinterest`, which this judge also accepts).

`OFF PALETTE` lines name each colour in the code the guide lacks, its number of uses, and the file and line of the first. Colours under 50% opacity are let through: they are overlays and shadows, not the palette.

## What `--css` reads, and what it says it did not

`--css .` reads the whole project; name folders to narrow it. `plan` reads the same way.

- Read: hex, `rgb()`, `hsl()`, `oklch()`, `oklab()`; bare triplets in custom properties (`--primary: 222 47% 11%`, the shadcn form); the 18 basic colour names, in style files; Tailwind palette classes (`bg-blue-600`), with the default palette of the Tailwind version the nearest `package.json` names.
- Files: style files (`.css`, `.scss`, `.sass`, `.less`, `.pcss`, `.styl`), markup (`.html`, `.astro`, `.vue`, `.svelte`, `.jsx`, `.tsx`, `.mdx` and server templates) and scripts (`.ts`, `.js`), where theme objects live.
- Skipped: dependencies and build output, tests and stories, minified files, and folders that are not screens (`functions`, `api`, `server`, `backend`, `apps-script`, `scripts`, `docs`, `design`, `backups`). A skipped folder named outright with `--css` is read.

Each of these prints a `NOTE` and is left for the eye, because a script that guessed would be wrong quietly:

| NOTE | Why it is not judged |
|------|----------------------|
| Tailwind palette classes were read with the default palette | A project that redefines `blue` or `slate` is not read right |
| colours inside dark-theme blocks or `dark:` classes were not judged | The guide describes one theme |
| Not read: `color-mix()`, relative colours, `lab()`, `lch()`, `hwb()`, `color()` | The browser mixes or converts them; each is counted |
| This project uses a component library | Its default theme is not in these files |
| lines longer than 4000 characters were skipped | Minified or generated code |
| The guide names colours beyond the seven roles | Added by hand; they count as on the palette |

An `OFF PALETTE` colour is replaced by a guide colour, or, when the product needs it (an error red, a success green, a hover step), added by name to `tokens.proposed.json` with what it is for in `$description`, on the user's word.

`plan` in its default mode prints `PLAN could not tell` and exits 2 when code is there and no colour could be read. It does not call a working product a new site.

## How colour is measured

- One work, one vote. A pin is one work. A Behance project is one work, however many pictures it has: its pictures are folded into one set of swatches first.
- Each picture is shrunk to 48 pixels on its long side and its pixels are grouped in OKLab, a colour space where equal distances look equally different.
- With Pillow missing, a pin gives the one dominant colour Pinterest reports and a Behance project gives the colours its page lists. That is enough to try the flow and not enough to trust, which is what THIN says.
- The roles are derived, not picked: canvas is a tint of the most common light or dark colour, text is the far end of the same tint, the accent is the strongest colour shared by most references with its lightness moved until it reads. The contrast shown is computed from the final values.
- The engine is a line-for-line port of `fe-pinterest`'s. A test runs both on the same boards and fails if a single value differs, so a guide made here and a guide made there mean the same thing.

## What READY does not mean

READY says the guide is internally sound and backed by the references. It does not say the result is good design.

Not checked by any script here: whether the look suits the product and its audience, type choice and pairing, spacing and rhythm, layout, imagery, motion, copy, and whether the built screen looks like the references. Those are opinion. Opinion comes from `fe-second-eye`, run by a model from a different company than the one that built the screen, or from the user. A model's score of its own screen is labelled self-graded and does not count.

Accessibility beyond colour contrast is `fe-audit` and `fe-ux-audit`. Performance is `fe-perf`.

## Do not game it

- Do not edit `palette.json` or `inspiration.json`. They are the record of what was measured.
- Do not delete references to raise agreement without the user choosing which look stays.
- Do not add a stray colour to `tokens.proposed.json` to silence an `OFF PALETTE` line. Either the colour has a named purpose the user approved, or it goes.
- Do not lower a threshold. If a threshold is wrong for a project, say so to the user and record it in the guide under "Changed by hand".
