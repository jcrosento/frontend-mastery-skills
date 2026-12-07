# Spacing and distribution

"Justify the content" means where the free space goes. It does not mean `text-align: justify`. Body text stays left. That refusal is in `references/alignment.md`.

Pixels come from the project's spacing scale. A law does not invent a new step. If a measured gap is not on the scale, the edit moves the whole group onto the nearest token and uses that one token for every gap in the group.

## The four placements

| The job | Make it with | Free space goes |
|---|---|---|
| Peers that start on an edge (a stack of sections, a chip rail, a list) | `display: flex; justify-content: flex-start; gap: var(--s*)` | After the last item |
| Peers that fill the content box (thumbnails, equal cards) | `display: grid; grid-template-columns: repeat(n, minmax(0, 1fr)); gap: var(--s*)` | Inside the tracks, equally. `n` is the number of peers, not the page's 4, 8, or 12 |
| A row with two ends (title and chevron, price and button, label and value) | `display: flex; align-items: center; justify-content: space-between; gap: var(--s*)` | Between the two ends. The `gap` is only the minimum, so a long title cannot touch the chevron |
| A paragraph | `text-align: left` | The ragged right. Never both edges |

`justify-content: space-evenly` and `space-around` put space outside the first and last item. That moves the content edge. Refuse them on a reading column and on any row that should start on an edge.

`space-between` on a stack of sections does the same thing vertically: the first and last section drift apart. A stack uses `gap`.

## One gap for peers

Items of the same kind share one gap. Accordion rows, thumbnails, chips, and cards are peers. Measure every gap in the group. They match within 1px, or they are not equal.

Equal tracks, not "one item per column", when the count disagrees with the page grid. Five thumbnails on a 4-column phone are five tracks across the content box. Forcing them onto four columns wraps one and breaks the row. The page columns still govern regions that actually split into 4, 8, or 12. A row of peers is its own region.

The first and last of a filling row sit on the content edges, within 1px. A `gap` row that does not fill the box keeps its first item on the edge and leaves the leftover at the end.

## One inset per region

Padding is the inset. Gap is the space between siblings. Do not add a margin and a padding that sum to a step the scale does not have.

A heading and the text it introduces share the region's `padding-inline`. The body does not get a second padding, a `max-width` with `margin-inline: auto`, or a centered measure inside the same card. That second inset is what makes a paragraph look as if it were justified: the title stays on the edge and the paragraph floats inward on both sides, while the letters stay left-aligned.

The card's edge and the page's edge may differ. That is common region, and it is correct. What fails is two insets inside one card.

Vertically, the gap from a heading to its own text is the next smaller step than the gap between that group and the next peer. On a scale of 4, 8, 12, 16, 24, a heading-to-body gap of 12 sits under a row gap of 24. If every vertical gap is the same, proximity has nothing to say.

## How to make it

One region, header and body on the same inset, chevron at the far inset:

```css
.region { padding-inline: var(--s4); }
.region-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s3);
}
.region-body {
  margin-top: var(--s3);
  padding-inline: 0;
  max-width: none;
  text-align: left;
}
```

Peers that fill the content box. Change the `5` to the peer count. Change `--s3` only to another token on the scale, and use it for every gap:

```css
.peers {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: var(--s3);
}
```

A stack of peer rows. The open panel is inside a row, so it does not add a gap of its own on the sides:

```css
.stack {
  display: flex;
  flex-direction: column;
  gap: var(--s6);
}
```

## Check

After the edit, measure:

- Content-left of the heading and of its body. Same within 1px.
- Each gap between peers. Equal within 1px, and equal to a token.
- A filling row: first edge and last edge on the content edges, within 1px.
- A two-end row: the start item on the start inset, the end item on the end inset, and at least the minimum gap between them.

The last row still clears a sticky bar. Equal gaps do not excuse a heading hidden under the bar.
