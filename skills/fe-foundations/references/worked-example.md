# Worked example: a booking page on a phone

Source: the founder’s phone, grid overlay on, preview host, December 2026. The page was a return-trip booking screen. Observations below are what was visible. Lengths marked MEASURED come from a Playwright grid check at 390, 768, and 1440. Lengths that were only seen on the phone are OBSERVED, not measured.

The overlay drew 4 columns. That count stays.

## Frame by frame

**Details and an accordion.** A sentence sat on the page edge. Below it, a centered eyebrow ("Important details") sat over a left-aligned heading ("Plan the return"). Those two did not share an alignment, so they failed as one header group. The accordion card then inset its own title and body, which is correct for a common region. The card does not need to hit the page edge. The sticky bar covered the last row: the bar may leave the grid, and the page still reserves space so the last group stays clear of it.

**A meal card, then a route.** Inside the card, the photo was full-bleed and the title was left. That is flex-or-grid nesting working: media can bleed inside the card, text uses the card edge. Under the card, the route eyebrow, the route heading, and the route paragraph were all centered, including a paragraph long enough to wrap several lines. The heading may center. The long paragraph returns to the left edge.

**A list of rows, then a camp intro.** Three rows shared one left edge, with the chevron at the end of each row. That is flex, not a new grid. The camp block below centered its eyebrow, heading, and a wrapping paragraph. Same call as the route: short title may center, the paragraph goes left.

**A promo sheet over the page.** The sheet was centered and padded inside itself. It should not be stretched onto the 4 page columns (Jakob: a sheet is a sheet). Two gold actions were on screen at once: the sheet's date button and the bar's Book. Hick and focus: while the sheet is open it owns the single primary action, and the bar recedes.

## The card for this page

```text
Page: return-trip booking
Frame: page
Width: phone, about 390px
Law that decides: continuity for edges, Hick for the two gold actions
Columns: 4 because a phone column near 75px can hold a split and an 8-column phone cannot
Margin / gutter: 20px / 16px — source: tokens (issue grid). Overlay matched. Body containers were not re-measured on the phone photos.
Display: page is one content box; accordion row is flex; meal and route are stacked blocks; promo is a dialog
Alignment: left for reading text. Center only for a short section title whose lede is also short.
Justify text: no
One left edge shared by: page sentences, accordion rows, card titles inside their cards
Allowed to leave that edge: photos, chip rail after the first chip, sticky bar, promo sheet
Primary action on this screen: one. The sheet's button while the sheet is open; the bar's button otherwise.
Inside gap smaller than outside gap: header clusters and rows already group; the centered eyebrow over a left heading does not
Edit now: wait
```

## What the measurements added (not from the photos)

At 1440px the hero's inner box ran 100–1340px and the sections below ran 160–1280px. Two caps, 1240 and 1200. One page, one cap.

At 768px the overlay's margin was about 31px and the section containers sat near 23px. One margin formula for the overlay and the containers.

Text blocks wider than 80 characters: none, at all three widths.

## What this example refuses

- Switching the phone to 8 columns to "use the grid more".
- Justifying the paragraphs so both edges look even.
- Padding every full-bleed section because the overlay flagged the section box.
- Aligning the promo sheet to the page columns.
- Editing before the person has said go. The card is the decision. The edit is the next step.
