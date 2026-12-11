# UK Cinema Seat-Level Source Options — Free-First Review

**Date:** 2026-12-11  
**Scope:** Publicly documented sources for seat-level advance-sales tracking across UK cinema chains.  
**Project constraint:** Free-first; no paid APIs, proxy services, access-control bypasses, or booking/hold side effects.

## Findings

### Documented seat-level integrations (not suitable for this project's free-only requirement)

| Chain | Documented seat data | Price data | Access / cost finding |
|---|---|---|---|
| ODEON | Individual seat IDs, row/number, seat type and statuses: available, sold, reserved, unavailable | Adult area price; tax included, booking fee excluded | String integration is billed per request. Do not use. |
| Vue | Individual seats, row/number, type and statuses: available, sold, reserved, unavailable | Area standard adult price | String integration is billed per request. Do not use. |
| Showcase | Individual seats, row/number, type and availability/taken state | Not returned by documented seat action | String integration is billed per request. Do not use. |
| Cineworld | Seat plan, live availability and price | Price is documented | String integration is billed per request. Existing direct Cineworld collector remains separate and must not be replaced. |
| Picturehouse | Seat map with live availability | Not established in the catalogue summary reviewed | String integration is billed per request. Do not use. |
| Everyman | Seat map with seat type and availability | Not established in the catalogue summary reviewed | String integration is billed per request. Do not use. |
| Curzon | Seat map with seat status | Adult price | String integration is billed per request. Do not use. |

Sources:
- String site catalogue: https://docs.usestring.ai/sites
- ODEON integration details: https://docs.usestring.ai/sites/odeon
- Vue integration details: https://docs.usestring.ai/sites/vue
- Showcase integration details: https://docs.usestring.ai/sites/showcase

These pages document capability, not free access. The project has a strict no-paid-API constraint, so none of these integrations is approved for production use.

## Free showtime sources are not seat-sales sources

Several services publish UK cinema and showtime data, but they do not document a free seat-level sales feed:

- GoFilm says it gathers public listings from cinema websites and booking systems and refreshes twice daily: https://gofilm.uk/help
- amodb's UK cinema API documents cinema and showtime endpoints, with plans starting at a monthly fee: https://amodb.dev/cinema-api/united-kingdom/
- Showtimes API advertises a free tier for daily showtimes and archive access, while ticket prices are in its paid Ultra plan: https://showtimes-api.com/
- API Cinéma documents UK showtimes from about 840 cinemas and says none of the cinemas offers an open showtime API: https://api-cinema.com/en/guides/cinema-showtimes-api-uk

These may be useful for a future showtime-discovery module only if the licence and free-tier terms fit the project. They must not be used to infer sold seats.

## Data interpretation rules

1. Count a seat as a confirmed sale only when the source explicitly returns a sold status.
2. Keep reserved/held, unavailable/out-of-use, house, blocked and unknown states separate.
3. A sold-out boolean or an unavailable/taken flag alone is not a confirmed sold-seat count.
4. Do not infer prices from seat availability. Record only source-provided ticket face prices and keep booking fees separate.
5. Never call checkout, order creation, seat-hold or reservation endpoints to inspect availability.
6. Never bypass Cloudflare, CAPTCHA, queue/waiting-room, bot controls or other access restrictions.

## Current project decision

- Cineworld: retain the existing direct collector; do not change it as part of this review.
- ODEON: remain **BLOCKED — no verified free, permitted access source**. The prior HTTP 403 occurs during account bootstrap before seat endpoints are reached.
- Vue: remain **BLOCKED — no verified free, permitted access source**. Existing public-page workflow encountered HTTP 403.
- Showcase, The Light, Arc and Omniplex: no verified free, permitted seat-level source found in this review.
- Keep the existing normalised seat-status and price schema so an authorised source can be integrated later without redesign.

## Conclusion

There is strong evidence that seat-level data exists in several UK chain booking systems and that commercial aggregators can read it. This does not establish a free, authorised route for this project. Do not add a paid service or an access-control workaround merely to make a chain appear operational. Continue searching for documented public feeds, open-source implementations that use permitted access, or an explicit free read-only provider interface.
