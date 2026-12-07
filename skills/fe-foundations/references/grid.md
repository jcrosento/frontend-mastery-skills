# The grid

The overlay is a measuring grid. It is not a rule that every line of text sits on a column. Prose and a single card share the content box. Columns matter when a region splits into side-by-side pieces.

## Stretch, which is the default

A stretch grid keeps the margins and lets the columns grow and shrink between them. A fluid booking page or marketing page uses stretch.

| Width | Columns | Side margin | Gutter |
|-------|---------|-------------|--------|
| under 768px | 4 | the project's mobile gutter, else 20px | 16px |
| 768px to 1023px | 8 | fluid, from the mobile gutter up to the desktop gutter | 24px |
| 1024px and up | 12 | the same fluid margin, capped | 24px |

Content stops at the project's container (1200px when the project has not set one). The margin stays fluid between breakpoints. Do not lock a new fixed margin per breakpoint because a pin showed one.

A pin that shows 100px desktop margins, or 88px fixed columns, is a fixed artboard. Copy its column counts. Keep the project's own margin tokens.

## Why a phone is not 8 columns

Eight columns start when a column is wide enough to place something in it.

On a 390px phone with a 20px margin and a 16px gutter, four columns leave about 75px each. That can hold a half-and-half split. Eight columns on the same phone leave about 30px each. Nothing in a reading layout snaps to 30px, and the overlay becomes noise.

So: 4 on a phone, 8 from 768px, 12 from 1024px. If a live page argues for a different count, write the arithmetic on the decision card and wait.

## What aligns to the grid

| Aligns to the content box | Aligns to column lines | Leaves the grid |
|---------------------------|------------------------|-----------------|
| Section headings in the reading column | A row of cards | Full-bleed photos |
| Body, lists, accordions | A hero split (copy beside media) | A dialog or sheet |
| The first chip in a rail | A photo grid with a known count | A sticky bar |
| Card stacks on a phone (one column of cards) | | A sideways rail past the first chip |

Two containers on one page with two different max widths make two left edges. One page gets one cap. A measured case: a hero capped at 1240px beside sections capped at 1200px disagreed by 40px at 1440px wide. That is a foundations failure, fixed by one cap, scoped to the page.

## Section shells

A `<section>` may paint edge to edge. The overlay will call that "off the grid". Score the content box inside it. Do not add page padding to every section to silence the overlay.

## Spacing scale

Gaps come from the project's scale (4, 8, 12, 16, 24, 32, 48, 64 when those tokens exist). Inside a group: the smaller steps. Between peers: the gutter. Between sections: the section padding. No new raw pixel value. If a gap you need is not on the scale, say so and wait.
