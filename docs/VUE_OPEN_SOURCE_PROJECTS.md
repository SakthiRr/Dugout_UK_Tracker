# Vue UK open-source project research

Date: 2026-12-11

## Best matches found

### 1. callamcallam/cinema-client

Repository: https://github.com/callamcallam/cinema-client

- Python package; README describes unofficial clients for public web APIs used by ODEON UK and Vue UK.
- MIT licensed (pyproject.toml).
- Vue adapter: `src/cinema/vue.py`.
- Implements anonymous session connection, cinema list, film list, date list, showtime groups, individual showings, ticket types and seat-map retrieval.
- Includes typed cinema, film, showtime, seat and ticket models.
- README explicitly says educational use only, unofficial, APIs undocumented and may change; use only where permission exists and under provider terms.
- Its booking methods can create temporary real seat holds. Our tracker must not call order creation, update, cancellation or booking methods. Read-only functions only, and only after confirming permission/terms.
- The client currently maps a seat to a boolean `available`; this is insufficient for our tracker because unavailable does not prove sold. We must inspect raw `seatStatus` values and validate meanings before counting sales.
- Package is Alpha; no evidence in this research of a validated production sales-tracking deployment.

Assessment: **Best Python reference for the existing Dugout codebase**, but not a drop-in collector and not proof that automated use is authorised.

### 2. andycroll/vue_uk

Repository: https://github.com/andycroll/vue_uk

- Ruby gem specifically described as pulling cinemas and performances from the API behind myvue.com.
- README documents UK-only cinema filtering, cinema IDs, film IDs, showing dates, session IDs, local start times, booking URLs and formatted performance details.
- README says a guest session is created through the microservice token endpoint and cookies are retained.
- Includes fixture-based tests and a live test task.
- Repository has an AGPL-3.0 LICENSE and a separate COMM-LICENSE file containing MIT terms. Confirm the applicable file and obtain legal clarity before copying or adapting code. Prefer independent implementation from verified behaviour.
- Does not establish seat-level sales semantics or ticket-category price detail.

Assessment: **Strong reference for cinema and showtime discovery**, but Ruby, licence needs review, and it does not solve sales capture alone.

### 3. AlexGordon0/showtime

Repository: https://github.com/AlexGordon0/showtime

- Python project with dedicated Vue chain documentation at `docs/chains/vue.md`.
- Documents the Vue microservice token, cinema, film, showtime-group and seat-map request/response shapes.
- Provides example screening fields including session ID, start time, booking URL, formatted price, sold-out flag, booking availability and session attributes.
- It is an undocumented provider interface documented by a third party; repository licence was not verified in this review.
- The documented `isSoldOut` flag is only a sold-out boolean, not a seat count.

Assessment: **Useful technical documentation and response-shape reference**, not proof of authorisation and not a complete sales tracker.

### 4. PilaScat/cinema-watch

Repository: https://github.com/PilaScat/cinema-watch

- TypeScript/Node project primarily for Italian cinema ticket alerts.
- Its foreign-circuit research dated 2026-11-16 reports that myvue.com returned a cinema list, film programme and seat-map data in limited read-only tests.
- It reports 91 cinemas across UK and Ireland, and describes the same microservice platform being used by Vue group brands.
- The project explicitly distinguishes the Vue UK guest session from blocked circuits. It is not a UK sales tracker and does not provide validated sold-seat counts in the reviewed report.
- MIT licensed.

Assessment: **Useful independent corroboration of the API surface and seat-map response**, but its Italian tracker architecture should not be imported wholesale.

### 5. alltheplaces/alltheplaces

Repository: https://github.com/alltheplaces/alltheplaces

- Python/Scrapy venue-location extraction project.
- Contains a Vue spider at `locations/spiders/vue_cinemas.py` using the official sitemap and public `/whats-on` pages.
- Useful for venue names and public page URLs, not showtimes or seat sales.

Assessment: **Venue-directory reference only.**

## Overall conclusion

There are multiple independent open-source references for Vue's website-backed microservice, including a Python implementation. This materially improves technical feasibility: the project does not need to invent the Vue cinema/showtime parsing layer from nothing.

However, these are unofficial projects using undocumented website interfaces. Their existence does not grant permission to automate requests. Before production use, check Vue's terms and seek permission or a read-only authorised feed. Do not bypass access controls or use booking/order endpoints.

## Recommended approach for Dugout

1. Use `cinema-client` as the primary Python code-reading reference, not as an unreviewed dependency.
2. Use `vue_uk` and `showtime` to cross-check cinema IDs, film IDs, dates, session IDs and payload shapes.
3. Use AllThePlaces only as a venue-list cross-check.
4. Build a separate `collectors/vue.py` adapter against Dugout's existing `CinemaCollector` interface only after access is authorised.
5. Initially validate UK cinema discovery and selected-film showtimes with saved fixtures. Exclude Irish venues using the source currency/country metadata and keep GBP only.
6. Treat `isSoldOut` as a show-level sold-out flag, never a sold-ticket count.
7. Inspect raw seat states and confirm their documented meanings. Unknown/unavailable must not be counted as sold.
8. Capture ticket categories and face values separately; do not assume the session's formatted starting price is the average ticket price.
9. Never call booking/order creation, update, cancellation or payment functions from the tracker.

## Current status

Research discovery: **completed for this pass**.
Vue collector: **not implemented or registered**.
Live collection: **not tested by Dugout**.
Authorisation: **not established**.
