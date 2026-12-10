# Vue operator research

## Decision

Vue is the first new operator in the rollout. Do not register a live collector until the official booking journey has been mapped to a stable, public or explicitly authorised data source and the seat-status and ticket-price meanings have been verified.

## Verified official-site observations

- Official website: https://www.myvue.com/
- Official cinema listing pages use the route pattern `/cinema/{slug}/whats-on`.
- A public cinema page identifies the venue and provides its street address and coordinates.
- The official FAQ says customers can book in advance online and select seats; it also describes refunds and booking management.
- Vue's published FAQ says screening schedules are updated on Tuesdays for the following week (this is useful operational context, not a guarantee that every venue publishes at the same time).

## What is not yet verified

- No official, public developer API or stable JSON endpoint for cinema discovery, showtimes, seat maps or ticket prices has been identified.
- The existence of booking URLs or a public seat-selection page does not establish that its underlying network interface is stable or authorised for automated collection.
- A third-party integration documents Vue cinema, showtime and seat-map extraction, but that service is paid. It is not an acceptable runtime dependency for this free-only project.
- Do not infer sold seats from unavailable seats unless Vue explicitly documents that unavailable means sold. House, broken, held, blocked and unavailable states must remain distinct if exposed.

## Collector design once the source is verified

1. Discover UK Vue venues from the official venue directory or an authorised feed.
2. For each selected movie and configured advance-sales date, retrieve only matching performances.
3. Preserve Vue's native cinema and performance IDs and the official booking URL.
4. Capture a seat map only through a public/authorised read-only route.
5. Map explicit seat statuses into the common sales model; unknown statuses remain unknown.
6. Capture ticket categories and face-value prices separately from fees.
7. Add fixture-driven tests for venue parsing, title matching, time zones, seat status mapping and price parsing.
8. Register Vue and add it to the manual and scheduled workflows only after the above tests pass.

## Current status

**Research in progress - no Vue collector has been added.** The shared collector interface and SQLite/reporting pipeline are ready to accept a Vue adapter, but source validation is the remaining prerequisite.

## References

- Vue official website: https://www.myvue.com/
- Example official cinema page: https://www.myvue.com/cinema/finchley-road/whats-on
- Vue customer FAQ: https://www.myvue.com/get-in-touch/faq/vue-customers-questions
- Third-party Vue integration documentation (research reference only; paid runtime dependency prohibited): https://docs.usestring.ai/sites/vue
