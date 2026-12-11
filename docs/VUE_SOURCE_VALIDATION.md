# Vue source validation update

Date: 2026-12-11

## Confirmed official public information

- Official website: https://www.myvue.com/
- Official accessibility index: https://www.myvue.com/legal/accessibility
- The accessibility index contains venue-specific links for Vue cinemas. Its visible link list includes UK and Ireland venues; the tracker must filter to UK venues only.
- A sample official venue link resolves to a canonical public cinema page such as https://www.myvue.com/cinema/accrington/whats-on.
- The official venue page exposes venue name, address and selected venue metadata such as screen count and seating information.
- The official venue page inspected on 2026-12-11 displayed no current showings and stated that screening schedules are updated every Tuesday for the following Friday-to-Thursday week. This is a live page observation, not proof that all venue pages are empty or that no listings exist elsewhere.
- Vue's accessibility index describes accessible screenings and venue-specific accessibility details.
- Vue's robots.txt declares a sitemap and disallows /book-tickets/, /showing/, /order/, /screening/, account and other paths. Do not crawl or automate disallowed paths.

## Showtimes and sales validation

The public cinema page inspected did not expose a structured movie/session list in the rendered page content available for this review. The public page is therefore not yet a validated automated source for selected-movie showtimes.

No official public developer API or documented, authorised JSON endpoint for cinema discovery, showtimes, seat maps, confirmed seat sales or ticket prices has been verified in this investigation.

A public sold-out indicator is not a seat-level sales count. An unavailable seat must not be treated as sold unless Vue explicitly documents that meaning. Keep house, broken, held, blocked, unavailable and unknown states distinct.

Third-party open-source projects document Vue microservice endpoints and seat-map responses. They are useful for understanding prior technical research, but they are not official documentation or permission to automate those endpoints. Do not call booking/order endpoints or perform any booking, seat hold, payment or account action. Do not use paid third-party integrations.

## Implementation decision

**Do not register or schedule an automated Vue showtime/sales collector yet.**

The public accessibility index may be used as a candidate public venue directory, subject to current terms and robots rules. Venue parser fixtures and SQLite sync tests pass, but the live source has not yet been parsed by the repository's own runtime code.

Before automated showtime/sales collection, obtain one of:
1. Written permission and a read-only data feed or documented integration from Vue; or
2. Official public documentation that expressly permits the required automated access and defines the relevant data fields and seat-status meanings.

Do not bypass login, CAPTCHA, bot challenges, IP restrictions or other access controls.

## Free-first next steps

1. Keep the public accessibility index as the candidate venue directory and filter the Irish venues out of the UK tracker.
2. Ask Vue for permission to access a read-only feed for UK cinema IDs, selected-movie showtimes, seat statuses and ticket-category prices. No booking or payment capability is needed.
3. Once authorised source details are available, implement a Vue adapter against the existing common collector interface.
4. Add fixture-driven tests for venue parsing, UK-only filtering, title matching, UK local dates/times, seat-state mapping and ticket-price parsing.
5. Register Vue and add it to the workflow only after the source, identifiers, sales semantics and price data have been validated.

## References

- Vue official accessibility index: https://www.myvue.com/legal/accessibility
- Vue robots.txt: https://www.myvue.com/robots.txt
- Example official cinema page: https://www.myvue.com/cinema/accrington/whats-on
- Vue official What's On page: https://www.myvue.com/whats-on
- Vue official FAQ: https://www.myvue.com/get-in-touch/faq/vue-customers-questions
- Vue legal terms page: https://www.myvue.com/legal/terms-and-conditions
