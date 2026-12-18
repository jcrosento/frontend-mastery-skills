# Conversion flows — `<project>`

Copy this file to `design/sitemap/FLOWS.md` and fill from `proposed.json`.

## Primary: book flagship product

| Step | URL | User sees | Success signal |
|------|-----|-----------|----------------|
| 1 | `/` | One primary CTA | Click book CTA |
| 2 | `/product/` | Dates, price, trust | Scroll to `#book` |
| 3 | `/product/#book` | Calendar / reserve | Booking started |

**Max clicks from home:** 3 (enforced by `gate.mjs`).

## Compare tours

| Step | URL | Notes |
|------|-----|-------|
| 1 | `/` | Pricing section or hub link |
| 2 | `/tours/` | All products comparable |
| 3 | Product URL | Choose one |

## Trust verify

| Step | URL | Notes |
|------|-----|-------|
| 1 | `/` | Reviews strip or DOT badges |
| 2 | `/reviews/` or external Google | Social proof |
| 3 | `/about/` or credentials | Accreditations |

## Support

| Step | URL | Notes |
|------|-----|-------|
| 1 | Any | WhatsApp / Kael launcher |
| 2 | — | Human or AI answers pre-book question |