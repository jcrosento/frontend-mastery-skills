---
title: Equal gap for peers
category: layout
stack: [css]
source: fe-foundations; five thumbnails on a 4-column phone, gaps 10px, off the spacing scale
source_type: inspection
learned: 2026-12-08
proven: false
uses: 0
---
## Symptom
A row of the same kind of item with uneven gaps, or gaps that are even but not on the spacing scale. Or five items forced onto four page columns so one wraps.
## Recipe
Peers share one gap token. A row that fills the content box is `repeat(n, minmax(0, 1fr))` where `n` is the peer count, plus that one gap. The page's 4, 8, or 12 columns are for regions that split that way. `space-between` is for a two-end row (title and chevron). `space-evenly` moves the content edge. An off-scale gap moves the whole group onto the nearest token.
