# ODEON Seat-Level Source Review

**Review date:** 2026-12-11  
**Project:** Universal UK Cinema Tracker  
**Decision:** Do not adopt `callamcallam/cinema-client` as an ODEON connectivity workaround.

## Summary

The public GitHub project `callamcallam/cinema-client` (MIT-licensed Python package, alpha-stage) documents ODEON cinema, film, showtime, seat, and ticket-price methods. Static review of its ODEON implementation shows that it uses the same basic access path already implemented in this tracker:

1. Request the public ODEON homepage (`https://www.odeon.co.uk/`).
2. Parse `window.initialData` from the returned HTML.
3. Extract the API URL, bearer token, and region code.
4. Call the Vista OCAPI endpoints for sites, films, showtimes, seat layouts, seat availability, and ticket prices.

This does **not** solve the current blocker. Our GitHub Actions smoke test was denied with HTTP 403 at ODEON's website bootstrap step, before it could obtain the API token. The third-party library depends on the same homepage bootstrap and therefore cannot be treated as an alternative route around that denial.

## What the library demonstrates

Its ODEON client contains read methods for:

- Cinema/site listings and films
- Film screening dates and showtimes
- Seat layout (`seat-layouts/{layout_id}`)
- Seat availability (`showtimes/{showtime_id}/seat-availability`)
- Ticket prices (`showtimes/{showtime_id}/ticket-prices`)

The implementation maps the exact status `Available` to an available seat. It does not, by itself, establish that every other status means a confirmed sale. Our tracker must continue to count only explicit provider statuses that mean sold, and preserve reserved, held, house, blocked, unavailable, and unknown states separately.

## Safety and adoption decision

The repository also contains order-creation, seat-selection, and order-cancellation methods, plus a booking demo that can place real temporary seat holds. Those features are unnecessary and must not be used by our tracker.

- Do not run the booking demo.
- Do not call order creation, order update, or cancellation endpoints as a data-collection technique.
- Do not add this package as a dependency merely to repeat the same bootstrap request.
- Do not use proxies, token reuse, browser challenge workarounds, or other methods to evade HTTP 403.
- The package's MIT software licence does not grant permission to access ODEON systems or override ODEON's terms.

## Next technical direction

Keep the existing ODEON collector's seat and price parsers, but mark live collection as **blocked at authorised access/bootstrap** until a permitted data source is established. Continue investigating only sources that provide a legitimate, documented or otherwise permitted read-only route. Any candidate must be checked for:
1. How it obtains access (must not bypass a provider challenge or reuse another service's credentials).
2. Whether seat-level statuses and ticket prices are actually returned.
3. Whether access is free and usable from GitHub Actions.
4. Whether it has any booking/order side effects (our collection must remain read-only).

## Evidence reviewed

- `callamcallam/cinema-client`, README and `src/cinema/odeon.py`, reviewed at commit `236189c05f63afa6a393fc4085367ba38c79a22a`.
- Existing tracker smoke test: `scripts/odeon_smoke_test.py`; last observed live result was HTTP 403 at the ODEON bootstrap request. No seat or price request was reached.
