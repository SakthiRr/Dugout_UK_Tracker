# Project scope: six UK cinema operators

Updated: 2026-12-11

## Active tracking scope

The active operator scope for Dugout UK Tracker is these six UK cinema operators:

1. Cineworld
2. ODEON
3. Vue
4. Showcase
5. The Light
6. Omniplex

Track user-selected movies only. This is an advance-booking and ticket-sales tracker, not a general showtime discovery product.

## Geographic and currency scope

- UK venues only.
- For Omniplex, include England, Scotland and Northern Ireland; exclude Republic of Ireland venues.
- Report prices and gross in GBP.
- Do not mix Republic of Ireland venues or EUR amounts into UK reports.

## Collector architecture

Each of the six operators has an independent collector, using the common data model and feeding the shared SQLite database and unified reports. Do not combine operators merely because they share a corporate group or ticketing supplier unless a shared interface is proven.

The registry and workflow should expose the six active operators as they become implemented. An operator must not be labelled live until its source, identifiers, seat-state meanings and ticket-price capture have been validated.

## Sales and gross integrity

- Count a seat as confirmed sold only when the official source explicitly identifies it as sold.
- Keep available, unavailable, held, house, broken and blocked states distinct.
- Never convert unavailable-seat totals into confirmed sales.
- Capture performance-specific ticket categories and prices; exclude booking fees from face-value ATP.
- Use the approved equal-weight average of eligible standard ticket categories only when eligibility and prices are consistently captured.
- Estimated gross is a modelled estimate, not audited revenue.

## Out of scope

ARC Cinema, Picturehouse, Everyman, Curzon, REEL, Merlin, Scott/WTW, Savoy, Parkway, Movie House, Picturedrome, West Coast, Hollywood, SSCV and other independent operators are outside the active rollout scope unless the user changes it. Their existing research/code is retained; no historical data or files are deleted.

## Cost constraint

Keep implementation free-only: no paid API, paid integration, VPS or additional monthly subscription.
