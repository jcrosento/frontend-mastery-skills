---
title: One inset per region
category: layout
stack: [css]
source: fe-foundations; phone screenshot of an open accordion, body inset about 64px past its heading
source_type: inspection
learned: 2026-12-08
proven: false
uses: 0
---
## Symptom
The heading of a card or accordion sits on the region's edge, and the paragraph inside it starts further in on both sides. The letters are still left-aligned, so it looks like a justification problem. It is a second padding.
## Recipe
Padding is the inset. Gap is the space between siblings. The heading and its body share one `padding-inline`. The body does not get a second padding, a max-width, or auto margins. `text-align: justify` stays off. A card may sit inside the page edge; that is a different edge, on purpose.
