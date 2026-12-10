# Vue source validation update

Date: 2026-12-11

## Confirmed from Vue's official public pages

The official Vue cinema page for Finchley Road exposes:
- Venue name and locality
- Street address
- Latitude and longitude
- Number of screens and venue seating description
- Public "What's On" route
- Weekly schedule publication guidance

The page states that screening schedules are updated every Tuesday for the following week, covering Friday through Thursday.

Vue's official customer FAQ confirms that customers can browse upcoming listings at a selected venue and book in advance online.

## Important limitation

The publicly rendered page content available during this investigation did not expose a complete structured performance feed or individual seat statuses. It is not enough to build an accurate advance-sales collector.

The page's public description of venue seating is not a live seat inventory. A sold-out flag is not a per-seat sales count. Do not convert unavailable seats into confirmed sold seats.

## Free-first next steps

1. Continue checking official public Vue pages for venue-directory and performance data that can be collected without login, payment or access-control circumvention.
2. If no suitable read-only feed is exposed, request an authorised data feed from Vue rather than reverse-engineering protected booking calls.
3. Do not add a Vue collector to the live registry until screening identity, seat-status semantics and price data are verified.
4. Continue the operator rollout research in parallel; Vue's source limitation must not block Showcase, The Light, ARC, Omniplex and other operators.

## References

- Vue official Finchley Road cinema page: https://www.myvue.com/cinema/finchley-road/whats-on
- Vue official FAQ: https://www.myvue.com/get-in-touch/faq/vue-customers-questions
