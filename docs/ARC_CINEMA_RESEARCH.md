# ARC Cinema UK source research

Date: 2026-12-11

## Official public information confirmed

ARC's official website has a cinema selector and cinema information/pricing pages. Its cinema information pages include venue address, public What's On link, seat categories and published ticket prices. The official pricing page shows that pricing is venue-specific and can vary by matinee/evening, seat type and premium format.

Examples on the official pages include Saver, Comfort, Prime, recliner, pod and premium HYPERSENSE categories. Special events, Kids Club, Silver Screen, student offers and format surcharges are separate price contexts; they must not be mixed into a standard adult ATP without a clear eligibility rule.

The official cinema information pages route customers to a separate onlinecinematickets.com booking platform for account registration/login. A cinema-specific What's On link is also exposed.

## UK versus Ireland boundary

ARC operates venues in both the UK and Ireland. This project is a UK tracker: the collector must include UK venues only and must not mix Irish EUR prices or venues into UK GBP reports. The current official site includes Irish venues in its selector and pricing pages, so geography and currency validation are mandatory.

## Data not yet validated

- Whether the separate booking platform exposes a stable public/authorised UK venue and performance feed without login.
- Stable source screening IDs and a complete date-range performance response.
- Seat-map status meanings and whether unavailable seats can be distinguished from sold, held, house or broken.
- Per-performance ticket categories and prices in a repeatable machine-readable form.

Published static price tables are useful reference data but are not a substitute for actual performance-level prices.

## Implementation gate

Do not register a live collector until the booking platform's public/authorised read-only interface is validated. Store GBP and UK venues only. Do not treat static pricing tables, unavailable-seat counts or sold-out labels as confirmed sales.

## References

- Official ARC cinema information: https://www.arccinema.co.uk/cinema-info
- Official ARC pricing: https://www.arccinema.co.uk/pricing
- Official ARC website: https://www.arccinema.co.uk/
