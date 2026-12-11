# Vue Read-Only Adapter Plan

Status: offline parser tests pass; live collection remains disabled pending confirmation of permitted access.

## Scope

Vue is the only operator being actively developed in this phase. The adapter is intended for user-selected movie advance-sales tracking, not general showtime discovery.

The implementation must be read-only. It must never create, update, retrieve, or cancel a booking/order, select seats, hold seats, or submit payment/customer details.

## Public response mapping

The endpoint and field names below are documented by independent open-source projects. They are not an official Vue developer contract and may change.

| Data | Documented request | Dugout mapping |
|---|---|---|
| Guest session | `POST /api/microservice/auth/token` | Session bootstrap only, if Vue confirms this access is permitted |
| Cinema list | `GET /api/microservice/showings/cinemas` | `parse_uk_cinemas`; retain GBP venues only |
| Films by cinema | `GET /api/microservice/showings/films?cinemaId={id}` | `parse_vue_films`; match selected title and aliases |
| Advertised dates | `GET /api/microservice/showings/showingDates?cinemaId={id}&filmId={id}&minEmbargoLevel=1&forNextWeek=true` | `parse_vue_dates` |
| Session groups | `GET /api/microservice/showings/cinemas/{cinemaId}/films/{filmId}/showingGroups?showingDate={date}` | `parse_vue_showing_groups` |
| Seat map | `GET /api/microservice/booking/Session/{cinemaId}/{sessionId}/seats` | `parse_vue_seat_map`; retain raw seat status only |
| Ticket categories | `GET /api/microservice/booking/Session/{cinemaId}/{sessionId}/tickets` | `parse_vue_ticket_prices`; retain raw category restrictions |

## Sales classification rules

- A seat status of numeric zero is treated as available, consistent with the inspected third-party Python client.
- Other values remain `UNKNOWN_NOT_CONFIRMED_SOLD` until Vue documents their meanings or the meanings are independently validated with permission.
- Do not calculate sold seats by subtracting available seats from total seats.
- A session-level `isSoldOut` boolean may be stored as a sold-out indicator only; it is not a ticket count.
- Preserve ticket category, face price in pence, membership restriction, and raw metadata separately.
- Do not assume a displayed `formattedPrice` is the average ticket price or the actual transaction mix.
- Any gross figure must remain an explicitly labelled estimate using Dugout's approved ATP method, and only after a defensible sold-seat count is available.

## Adapter architecture

1. Keep parsing pure and offline in `collectors/vue_payloads.py`.
2. Add a Vue transport/client only after permitted read-only access is confirmed.
3. Inject the transport into tests; do not make live network calls from unit tests.
4. Make all endpoint calls GET-only except the documented guest-session bootstrap, if approved.
5. Do not implement any booking/order methods, even if third-party libraries expose them.
6. Keep Vue unregistered in `create_default_registry()` until the source and sales semantics are approved and validated.
7. Only then add `VueCollector(CinemaCollector)`, with conservative pacing, caching, retries, and explicit failure reporting.

## Permission and validation gate

Before enabling live collection, obtain confirmation from Vue that automated read-only access is allowed for the intended frequency and data fields. Ask Vue to confirm:

- Whether the guest-session and documented read-only endpoints may be accessed by an independent non-commercial tracker.
- Whether scheduled polling is allowed, and any rate limits or caching requirements.
- The complete meaning of each `seatStatus` value, including held, blocked, unavailable, and sold.
- Whether ticket category prices include tax and whether booking fees are separate.
- Whether a documented read-only feed or partner interface is available.

Do not bypass login, CAPTCHA, bot controls, geo restrictions, or other access controls. Do not use paid API services.

## Current validation

GitHub Actions unit-test workflow completed successfully for the Vue parser commits on 11 December 2026. This validates the local parsing tests only; it does not validate live Vue access, current production payloads, permission, or sold-seat semantics.


## New reference evidence (11 December 2026)

A dedicated Vue collector has now been inspected in [RoshBeed/showtimes](https://github.com/RoshBeed/showtimes), including its Playwright WebKit browser transport. It demonstrates a live showtime collection design that opens the ordinary Vue website, uses same-origin requests from the page, checks for HTTP 401/403/429 and visible human-verification challenges, and stops when challenged. Its Vue adapter reads cinema/film/showing data and records session metadata plus a sold-out boolean. It does not collect individual seat maps or ticket-category prices, and a sold-out boolean is not a sold-seat count.

This reference narrows the showtime-source gap but does not establish Vue permission or solve Dugout's seat-sales requirements. See [VUE_LIVE_ACCESS_REFERENCE.md](VUE_LIVE_ACCESS_REFERENCE.md) for the comparison and next-step gates. Keep the live adapter disabled until permitted access is confirmed; do not bypass challenges or access controls.
