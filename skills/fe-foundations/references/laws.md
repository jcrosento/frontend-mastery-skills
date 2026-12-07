# The laws that decide a layout

Use one law as the decider when two good ideas conflict. Name the law you followed and the one you set aside. Pixels still come from the project's spacing scale or from a measurement. A law never invents a new pixel value.

These are the laws the layout pins keep pointing at. Nielsen's ten heuristics stay in `fe-ux-audit/references/heuristics.md`. They review a finished task. These decide structure before the edit.

## Proximity

Related items sit closer to each other than to the next group. The gap inside a card, a row, or a header cluster is smaller than the gap around it.

If two blocks are one idea, pull them together. If they are two ideas, the space between them must be visibly larger than the space inside either one. Even spacing everywhere means nothing is a group. Peers still share one gap with each other. The way to build that gap is in `references/spacing.md`.

## Common region

A card, a sheet, or a bar is a boundary. Things inside it belong together even when the gap is ordinary. The boundary is the group, so the text inside does not have to share the page's left edge. It shares the card's left edge. The heading and the body share that one inset. A second padding on the body is not a boundary. It is the body leaving its own group.

A section heading that sits outside the card stays on the page edge. The card's own title stays on the card edge. Those are two edges on purpose. What fails is a heading and a card title that say the same thing.

## Continuity

The eye follows one vertical edge down the page. Body, lists, and cards that are part of the reading column start on that edge. A new alignment is a new group, and it needs a reason.

## Similarity

Items that look the same are read as the same kind of thing. One gold button means the primary action. A second gold button on the same screen is a second primary, and the first law below then decides.

## Hick's law

More simultaneous choices make the decision slower. One primary action per screenful. Other actions are text links or quiet controls. Filters, chips, and accordion rows are choices too: a short row of chips is fine; a wall of equal buttons is the failure mode.

## Focus

The primary action, and the one fact that explains it, get the contrast. Everything else recedes. A sticky bar and an open sheet cannot both shout. While the sheet is open, the sheet owns the action and the bar recedes.

## Simplicity

Remove the second title, the second container width, and the second alignment in a group before you add a column. Whitespace is the tool. A cleaner screen is the result of fewer competing groups, not of tighter type.

## Jakob's law

People bring habits from other products. A dialog is centered. A sticky booking bar sits on the bottom edge. A back control is where the platform puts it. Do not force a dialog onto the page columns to satisfy the overlay. Do not invent a new place for a control people already know.

## Fitts's law

The primary control is large enough to hit and sits where the thumb already is. Size follows the project's control-height token, and `fe-responsive` still requires at least 44px. A chip rail may stay shorter when it is a scroller of links, and the card says so. A primary button does not.

## What these laws do not decide

- The exact margin. Tokens do, then a measurement checks them.
- Whether the page is 8 columns on a phone. `references/grid.md` does.
- Colour. That is `fe-pinterest` and `fe-system`.
- Whether the screen is done. That is `fe-second-eye` or the person.
