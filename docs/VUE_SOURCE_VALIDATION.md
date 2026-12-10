# Vue source validation update

Date: 2026-12-11

## Confirmed official public information

- Official website: https://www.myvue.com/
- Public What's On page: https://www.myvue.com/whats-on
- Official cinema pages use routes such as /cinema/finchley-road/whats-on.
- The public What's On page exposes a venue selector and lists UK and Ireland venues. The tracker must filter to UK venues only.
- The official FAQ says customers can browse current and upcoming listings at a selected venue and book in advance online.
- Vue says film schedules are normally released weekly for Friday-to-Thursday performances.
- Official FAQ confirms customers can select seats during the booking journey and describes Lux and Ultra Lux premium seating.

## What this does and does not establish

The public venue selector and What's On pages are useful for manual discovery and source validation. They do not, by themselves, establish a stable structured feed suitable for automated collection.

No official public developer API or documented, authorised JSON endpoint for cinema discovery, showtimes, seat maps, confirmed seat sales or ticket prices has been verified in this investigation.

A public sold-out indicator is not a seat-level sales count. An unavailable seat must not be treated as sold unless Vue explicitly documents that meaning. Keep house, broken, held, blocked, unavailable and unknown states distinct.

Third-party services advertise Vue showtime and seat-map extraction, but these are not acceptable runtime dependencies because the project is free-only. Do not use paid integrations or undocumented third-party feeds.

## Implementation decision

**Do not register or schedule an automated Vue collector yet.**

Before automated collection, obtain one of:
1. Written permission and a read-only data feed or documented integration from Vue; or
2. Official public documentation that expressly permits the required automated access and defines the relevant data fields and seat-status meanings.

Do not bypass login, CAPTCHA, bot challenges, IP restrictions or other access controls. Do not reverse-engineer protected booking endpoints as a workaround.

## Free-first next steps

1. Keep the official public venue directory as a manual reference for UK Vue venue names.
2. Ask Vue for permission to access a read-only partner/data feed for UK cinema IDs, selected-movie showtimes, seat statuses and ticket-category prices. No booking or payment capability is needed.
3. Once authorised source details are available, implement a Vue adapter against the existing common collector interface.
4. Add fixture-driven tests for venue parsing, UK-only filtering, title matching, UK local dates/times, seat-state mapping and ticket-price parsing.
5. Register Vue and add it to the workflow only after the source, identifiers, sales semantics and price data have been validated.

## References

- Vue official website: https://www.myvue.com/
- Vue official What's On page: https://www.myvue.com/whats-on
- Example official cinema page: https://www.myvue.com/cinema/finchley-road/whats-on
- Vue official FAQ: https://www.myvue.com/get-in-touch/faq/vue-customers-questions
- Vue legal terms page: https://www.myvue.com/legal/terms-and-conditions
