# Project scope: Omniplex only

Updated: 2026-12-11

## Active tracking scope

The active operator scope for Dugout UK Tracker is now **Omniplex UK only**.

- Track user-selected movies only.
- Include Omniplex venues in England, Scotland and Northern Ireland.
- Exclude Republic of Ireland venues and EUR prices.
- Keep all reporting in GBP.
- Capture advance bookings/sales only; this is not a general showtime discovery product.
- Preserve the existing shared SQLite history and common reporting model.

## Existing work

The Omniplex official-source research is recorded in [OMNIPLEX_RESEARCH.md](OMNIPLEX_RESEARCH.md). It identifies 22 UK locations and describes the official booking journey and ticket categories.

The current repository registry has Cineworld and ODEON collectors, but **does not yet contain an Omniplex collector**. Therefore Omniplex is the sole target for the next implementation work, not yet a live/working collector. Do not claim Omniplex tracking is operational until the collector, tests and a real source validation are complete.

## Data integrity rules

- Count a seat as confirmed sold only when the official source explicitly identifies it as sold.
- Keep unavailable, held, house, broken and blocked seats separate.
- Do not convert unavailable-seat totals into confirmed sales.
- Capture performance-specific ticket categories and prices; exclude any booking fee from face-value ATP.
- Estimated gross remains a modelled estimate, not audited revenue.

## Out of scope

All other cinema operators (including Cineworld, ODEON, Vue, Showcase, The Light, ARC, Picturehouse, Everyman, Curzon, REEL, Merlin, Scott/WTW, Savoy, Parkway and other independents) are out of active rollout scope unless the user changes the scope later. Existing research documents and source code are retained; no historical data or files are deleted.

## Cost constraint

Keep the implementation free-only: no paid API, paid integration, VPS or additional monthly subscription.
