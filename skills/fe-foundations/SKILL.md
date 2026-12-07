---
name: fe-foundations
description: "Decides column count, margin, gutter, flex versus grid, alignment and grouping before any layout edit. Use when the user asks about grids, flex, spacing, justification, or UI foundations, or before changing a page layout. Not for colour palettes or motion."
license: MIT
metadata:
  author: jcrosento
  version: "0.2.0"
---

# fe-foundations

The foundation a layout edit stands on. Read it before you move a margin, pick a column count, center a heading, or choose flex or grid.

`fe-pinterest` and `fe-inspect` read references. `fe-system` turns tokens into code. `fe-responsive` checks devices after a change. `fe-ux-audit` reviews a finished screen against ten heuristics. This skill makes the layout decision those steps assume.

## When it runs

- Before the first layout or spacing edit on a page.
- When someone asks whether a region should be a grid, flex, 8 columns, centered, or justified.
- When a pin or a cheat sheet disagrees with the live page.

Skip it for a colour-only change, a copy change, or motion.

## Read, in this order

1. `references/laws.md` — which law decides when two pulls conflict.
2. `references/grid.md` — column count, margin, gutter, and why a phone is 4 columns.
3. `references/flex-or-grid.md` — which display model for the frame in front of you.
4. `references/alignment.md` — left, center, or justified text.
5. `references/spacing.md` — where free space goes: one gap for peers, one inset per region, equal tracks, space-between only for a two-end row.
6. `references/worked-example.md` — one booking page on a phone, grid overlay on, with the calls already made.

If the project has spacing tokens (`--s*`, gutter, container, or `design/tokens.json`), those numbers win over a pin. A pin teaches the structure. Say when you depart from it.

## The decision card

Write this in the chat before any layout edit. When the project has a `design/` folder, also write `design/reports/foundations/<page>.md`.

```text
Page:
Frame: page | region | component
Width:
Law that decides:
Columns: <n> because <one sentence>
Margin / gutter: <tokens or px> — source: MEASURED | tokens | pin
Display: grid | flex | block — because <1D or 2D>
Alignment: left | center — because <one sentence>
Justify text: no
Distribution: gap | equal tracks | space-between — because <one sentence>
Peers sharing one gap:
Two-end rows:
Inset shared by heading and body:
One left edge shared by:
Allowed to leave that edge:
Primary action on this screen:
Inside gap smaller than outside gap:
Edit now: yes | wait
```

A length you did not measure is tagged `tokens` or `pin`. Only a script's report is `MEASURED`.

`wait` is required when the edit would change the column count, switch a block from left to center, add a second primary action, or invent a spacing value outside the project's scale. Show the card and stop.

## Defaults you may apply

- Phone: 4 columns. Tablet: 8. Wide: 12. The reason is in `references/grid.md`.
- Body text is left-aligned. It is never `text-align: justify`.
- Eyebrow, heading, and lede of one section share one alignment and one inset.
- Peers share one gap from the scale. A row that fills the content box uses equal tracks. The track count is the number of peers, not 4, 8, or 12.
- `space-between` is only for a row with two ends. `space-evenly` and `space-around` are refused on a reading edge.
- A heading sits closer to the text it introduces than to the block above it.
- The gap inside a group is smaller than the gap around that group. Padding is the inset. Gap is the space between siblings.
- One primary action per screenful. A second gold control waits.
- The page is one content box. Flex aligns a row. Grid places a region that has rows and columns.
- Full-bleed photos, a sideways chip rail, a sticky bar, and a dialog may leave the content box. Name them on the card. The last group on the page keeps clear of the sticky bar.

## After an edit

Re-measure the edges named on the card. Taste goes to `fe-second-eye` or the person who asked. You do not grade your own screen.

## Output

The decision card, in chat and in `design/reports/foundations/<page>.md` when `design/` exists.
