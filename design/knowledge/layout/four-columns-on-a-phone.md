---
title: Four columns on a phone
category: layout
stack: [css]
source: fe-foundations grid arithmetic; Figma grid cheat sheets use 4 / 8 / 12
source_type: inspection
learned: 2026-12-07
proven: false
uses: 0
---
## Symptom
An 8-column or 12-column overlay on a phone, with columns near 30px, and text that cannot sit on them. The page looks "off the grid" because the grid is finer than the content.
## Recipe
4 columns under 768px, 8 from 768px, 12 from 1024px. Prose aligns to the content box. Column lines are for regions that actually split. Eight columns on a 390px screen are a measuring error, not a target.
