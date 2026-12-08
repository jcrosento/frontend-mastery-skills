# Flex or grid

Name the frame first: page, region, or component. The frame picks the tool. A page can use both, nested.

## The rule

| The frame | Tool | Why |
|-----------|------|-----|
| The page width | One content box: `max-width`, auto margins, padding from the gutter tokens | Continuity. One edge. |
| A region with rows and columns (cards, a photo set, copy beside media) | CSS grid, with the column count from `references/grid.md` | Both axes are designed. |
| A row of unknown length (chips, tags, wrapping cards) | Grid with `repeat(auto-fit, minmax(min(100%, <card min>), 1fr))` | The count is not part of the contract. |
| A single row with two ends (title and chevron, price and button) | Flex, `align-items: center`, `justify-content: space-between`, a minimum gap from the scale | One axis. The two ends sit on the region's two insets. |
| Peers that fill the content box | Grid, `repeat(n, minmax(0, 1fr))`, one gap. `n` is the peer count | Equal tracks. Not one item per page column when the counts disagree. |
| A stack of blocks | Flex column or block flow, one gap from the spacing scale | One column. `space-between` on a stack drifts the first and last apart. |
| A dialog or sticky bar | The pattern people already know (Jakob). Flex inside it. | It is not a page column. |

## How they nest

The page box holds regions. A region that is a grid holds cards. A card's header is flex. A button row inside the card is flex. You do not give the card its own 4-column or 8-column grid unless the card itself splits into columns.

## What to refuse

- Flex-wrap as a stand-in for the page grid. Wrap cannot keep a shared left edge across rows once items differ in width.
- A 12-column grid on a component that has two children. Use two tracks, or flex.
- Absolute positioning to fake alignment. Absolute is for the overlay, the sticky bar, and a badge on a photo.
- A new display model to fix spacing. If the only problem is a gap, change the gap on the scale. Keep the display model.

## Order of work

1. One content box for the page.
2. Regions that are two-dimensional become grid.
3. Rows inside them become flex.
4. Then gaps, from `references/spacing.md`: one gap for peers, one inset per region, inside smaller than outside.

That order is the whole "flexy grid". Grid for the skeleton, flex for the line, both on the same spacing scale.
