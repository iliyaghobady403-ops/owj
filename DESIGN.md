# Owj UI design plan

## Brief
- What: Owj (اوج = peak) — cross-platform trend discovery for content creators.
- Who: Persian and global creators who need YouTube / TikTok / Instagram trends + concrete ideas.
- Main action: set niche + region, scan ranked trends, grab a content idea.
- Facts: (1) YouTube is live via Data API; TikTok/IG are labelled public/sample. (2) Score blends velocity, engagement, recency. (3) Creator credit @qyyur everywhere.

## References (domain)
- Exolyt / vidIQ / Social Blade dashboards: dense ranked tables, honest metrics, filter bars — not marketing landing pages.
- Linear.app: quiet chrome, left-aligned, one accent.
- Are.na: editorial restraint, serif for titles.

## Tokens
- Color (warm charcoal + saffron — "peak at dusk", not purple, not neon):
  - ink: #141210
  - surface: #1c1916
  - raised: #24201c
  - line: #342e28
  - text: #f2ebe3
  - muted: #a89f94
  - accent: #e8a54b   (saffron)
  - ember: #d4654a    (rising)
  - ok: #6f9e7a
  - warn: #c9a227
- Type:
  - Display: "Fraunces" (soft serif, optical size) for the wordmark and section titles
  - UI: "IBM Plex Sans" for controls, table, body
  - Scale: 12 / 14 / 16 / 20 / 28 / 40
- Spacing: 4 8 12 16 24 32 48 64
- Radius: 4 (controls) / 8 (panels) — tool-sharp, not rounded-2xl
- Shadow: none on rows; one soft elevation on the filter bar only

## Layout
Left-aligned tool chrome. No centered hero. No 3 feature cards.
```
┌──────────────────────────────────────────────────────────┐
│ wordmark · filters (query/region/platforms) · Scan       │
├───────────────────────────────┬──────────────────────────┤
│ ranked trend rows             │ provider status          │
│ (score bar · title · metrics) │ content ideas panel      │
│                               │                          │
└───────────────────────────────┴──────────────────────────┘
│ footer: @qyyur · MIT · honesty about data sources        │
└──────────────────────────────────────────────────────────┘
```

## Memorable element
A thin vertical saffron "peak" bar whose height tracks the trend score, left of each row — the اوج mark.

## What changed vs a generic plan
Rejected purple/indigo SaaS kit, glass cards, ALL-CAPS eyebrows, Inter-everything, centered hero + 3 cards. Chose warm charcoal + saffron (Persian peak/dusk), Fraunces + IBM Plex, ranked-table-first tool layout.
