---
title: One content edge per page
category: layout
stack: [css]
source: fe-foundations; a booking page measured at 1440px had a 1240px hero beside 1200px sections
source_type: inspection
learned: 2026-12-07
proven: false
uses: 0
---
## Symptom
Two left edges on one page. A hero container and the sections under it cap at different max-widths, so text steps sideways as you scroll. An overlay shows the step; a full-bleed section box is not the same bug.
## Recipe
One content box per page: the project's container token, the same inline padding at every width. Full-bleed media, a dialog, a sticky bar, and a sideways rail may leave that box, and the decision card names them. Score containers, not section backgrounds.
