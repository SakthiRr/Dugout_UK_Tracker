# UK cinema operator coverage

## Product boundary

This project tracks advance ticket sales for movies explicitly selected by the user. It is not a general showtime discovery product and must not present estimated availability as confirmed ticket sales.

Each operator integration must be independently testable and feed the shared SQLite database and common reporting model. A collector is not marked live until its public/authorised data source has been verified and its seat/availability and pricing semantics have been tested.

## Current integration status

| Operator | Coverage class | Current status | Notes |
|---|---|---|---|
| Cineworld | National | Integrated reference collector | Existing seat-map and ticket-price collector. |
| ODEON | National | Implemented, live access unresolved | Outside-UK access / upstream permission issue; do not bypass access controls. |
| Vue | National | Not implemented | Research source and public booking journey before coding. |
| Showcase | National | Not implemented | Research source and public booking journey before coding. |
| The Light | National/regional | Not implemented | Research source and public booking journey before coding. |
| ARC Cinema | Regional | Not implemented | Research source and public booking journey before coding. |
| Omniplex | National/regional | Not implemented | Research source and public booking journey before coding. |
| Picturehouse | National / specialist | Not implemented | Related corporate group to Cineworld, but must be treated as its own booking/data integration. |
| Everyman | National / premium | Not implemented | Separate operator integration. |
| Curzon | National / specialist | Not implemented | Separate operator integration. |
| Reel Cinemas | Regional | Not implemented | Separate operator integration. |
| Merlin Cinemas | Regional | Not implemented | Multi-venue regional operator. |
| Scott Cinemas / WTW | Regional | Not implemented | Regional operator group. |
| Savoy Cinemas | Regional | Not implemented | Separate operator integration. |
| Parkway Cinemas | Regional | Not implemented | Separate operator integration. |
| Movie House Cinemas | Regional | Not implemented | Northern Ireland operator. |
| Picturedrome Cinemas | Regional | Not implemented | Separate operator integration. |
| West Coast Cinemas | Regional | Not implemented | Separate operator integration. |
| Hollywood Cinemas | Regional | Not implemented | Separate operator integration. |
| SSCV Cinemas | Regional | Not implemented | Separate operator integration. |
| Independent cinemas | Independent venues | Not implemented | Venue-by-venue coverage register; do not assume one common ticketing platform. |

This is a working coverage register, not a claim that the named list is every UK cinema operator. Add newly verified operators and independent venues as research identifies them.

## Rollout order

1. Vue
2. Showcase
3. The Light
4. ARC Cinema
5. Omniplex
6. Picturehouse, Everyman, Curzon and Reel Cinemas
7. Merlin, Scott/WTW, Savoy, Parkway, Movie House and other regional operators
8. Independent venues and additional ticketing platforms

The rollout order is a development priority, not a statement about market size.

## Acceptance criteria for every operator

- Venue discovery is sourced from the operator's own public website or an explicitly authorised feed.
- Movie matching uses the selected movie title and registered aliases; unrelated screenings are excluded.
- Screening IDs are stable enough to avoid duplicate records across repeated runs.
- Seat-level sales are counted only when the source explicitly identifies sold seats.
- If only available/unavailable counts are available, store them separately as an availability-derived estimate; never label unavailable seats as confirmed sales.
- Capture the operator's published ticket categories and prices where accessible. Preserve category metadata and exclude booking fees from face-value ATP.
- Estimated gross is labelled as an estimate and uses the project's documented ATP methodology; it is not represented as audited box-office revenue.
- Requests are paced, cached where appropriate, and fail with clear diagnostics. Do not bypass login, CAPTCHA, bot challenges, IP restrictions or other access controls.
- Unit tests use saved fixtures and do not require live cinema accounts or paid API credits.
- The collector is added to the registry and workflow only after its implementation and tests are ready.

## Research references

- UK Cinema Association executive board / operator representation: https://www.cinemauk.org.uk/about-us/ukca-executive-board/
- Cinema Exhibitors' Association participating chains: https://www.ceacard.co.uk/cinema-chains
- Digital Cinema Media cinema partner overview: https://www.dcm.co.uk/find-a-cinema
- Vue official website and booking journey: https://www.myvue.com/
- UK cinema chain directory and live chain coverage (third-party research reference only; not a runtime data dependency): https://amodb.dev/cinema-api/united-kingdom/

Third-party showtime aggregators and paid integration products may be used as research references only. They must not silently become a runtime dependency for this free-first tracker.
