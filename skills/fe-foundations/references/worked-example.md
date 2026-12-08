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

## After the content edge was one box

Source: the same page, founder’s phone, grid overlay on, 8 December 2026. The screenshot is 1290×2796 device pixels. Dividing by 3 gives CSS pixels on a 430px-wide phone. Overlay edges sat at device x 61 and x 1228, which is a 20px margin. These are screenshot pixels, not a computed-style pass.

The hero title’s two lines both started 3.7px inside the overlay edge. The lede under it was left-aligned on that same edge. The content edge from the earlier edit is holding on this phone.

Five thumbnails filled that edge. At the vertical middle of the row their widths were 69, 69, 69, 69, and 67px, and the gaps were 10, 10, 10, and 12px. The outer edges sat 1.7px inside the overlay on both sides. Five peers, not four columns. The right tool is five equal tracks plus one gap token. The page stays 4 columns. The 10px gap is not on an 8/12 scale, so an edit moves the whole row to the nearest token and uses it for every gap.

The accordion title "Travel light" started about 22px inside the overlay edge, in line with "Meet and return", "Who is aboard", and "Yohak's rules". The chevron sat at the far inset. That row is space-between. The open paragraph started about 86px inside the same overlay edge, and its right edge was about as far in. The letters were still ragged on the right. The paragraph is not justified text. It has a second inset. The heading and the body should share the card’s one `padding-inline`.

The two gaps between those closed rows were both 44px. The peers are already evenly stacked. Equal row gaps do not fix the inset.

```text
Page: return-trip booking, exclusions accordion and hero thumbs
Frame: component
Width: phone screenshot, 430 CSS px
Law that decides: common region for the accordion inset, proximity for the row gap
Columns: 4 on the page. The thumbnail row is 5 equal tracks because there are 5 peers
Margin / gutter: overlay margin 20px — source: MEASURED by a pixel scan of the screenshot (device px ÷ 3), not computed style
Display: accordion head is flex space-between; body is block; thumbs are grid equal tracks
Alignment: left
Justify text: no
Distribution: equal tracks for the thumbs; space-between for title and chevron; gap for the closed rows
Peers sharing one gap: the five thumbs; the accordion rows
Two-end rows: each accordion head
Inset shared by heading and body: the accordion card. The body currently does not share it (about 64px further in)
One left edge shared by: accordion titles with each other; the body with those titles, once the second inset is removed
Allowed to leave that edge: the chevron, which sits on the end inset on purpose
Primary action on this screen: unchanged, the sticky bar
Inside gap smaller than outside gap: heading-to-body smaller than row-to-row. The row gap is already even
Edit now: wait
```

## What this example refuses

- Switching the phone to 8 columns to "use the grid more".
- Justifying the paragraphs so both edges look even. A paragraph that sits in from its heading needs the heading’s inset, not `text-align: justify`.
- Putting the five thumbnails onto the four page columns.
- `space-evenly` on the thumbnail row or the accordion, which would move the edge the overlay just settled.
- Padding every full-bleed section because the overlay flagged the section box.
- Aligning the promo sheet to the page columns.
- Editing before the person has said go. The card is the decision. The edit is the next step.
