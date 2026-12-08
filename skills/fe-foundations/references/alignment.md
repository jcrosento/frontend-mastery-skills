# Alignment

Left is the default, because continuity wants one edge. Center and justify are exceptions with a written reason.

## Left

Reading text, lists, accordion rows, card titles, and the first item of a chip rail start on the content edge (or on the card edge, when they live in a card). Ragged on the right is correct on a screen. Line length still caps near 70 characters so a full-width block does not become a long line.

## Center, and when it is allowed

Center a block only when all of these are true:

- It is short: a display title, an eyebrow, a price, an empty state, or a dialog title.
- The eyebrow, the heading, and the lede of that group share the center. A centered eyebrow over a left heading is two groups pretending to be one.
- The next reading block returns to the left edge, unless that next block is itself under about 40 characters and is the lede.

A long paragraph set in the center is the defect, even when the heading above it is a display title. Pull the paragraph back to the left edge.

## Justify

`text-align: justify` is refused for body copy. On a narrow measure it opens rivers and makes the spacing look broken, which is the opposite of even gaps.

When someone asks "is it justified?", split the word. The letters are left or center, and the sentence on the card says why. Where the free space between items goes is distribution, and that decision is in `references/spacing.md`. A paragraph that sits further in than its heading is a second inset, not justified text.

## One group, one alignment

Eyebrow, heading, and lede are one group. They share one alignment and the heading sits closer to the lede than to whatever is above the eyebrow.

The list or the cards under that group are the next group. They may sit on the left edge even when the header group is centered, and the space between the header group and the list is larger than the space between rows.

## Evenness

Even gaps inside one group. Unequal gaps between groups. If every gap on the page is the same, proximity has nothing to say, and the screen feels both loose and crowded. Fix the gaps on the spacing scale before you reach for more columns.
