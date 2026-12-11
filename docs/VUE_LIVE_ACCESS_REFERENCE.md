# Vue live-access reference findings

Checked: 11 December 2026

## Executive finding

The strongest implementation reference found is [RoshBeed/showtimes](https://github.com/RoshBeed/showtimes), specifically:

- `ingest/src/showtimes_ingest/chains/vue/__init__.py`
- `ingest/src/showtimes_ingest/browser.py`
- `docs/cinema-sources.md`
- `README.md`

Its README lists Vue alongside Cineworld, ODEON, Showcase and other operators. Its source contains a dedicated Vue adapter and a real-browser transport. The project documentation reports weekly refreshes and describes the Vue collection as approximately one request per cinema for its showings, plus occasional cinema-page reads for address metadata.

This is materially stronger evidence than an endpoint list or an offline parser: there is a maintained project with a dedicated Vue collector and a public deployed listings site. It is still third-party implementation evidence, not Vue permission or a guarantee that the same calls will work from GitHub Actions.

## How the reference works

### 1. Normal website session

The reference opens the ordinary Vue website in Playwright WebKit. It waits for the page to initialise and uses same-origin browser requests with credentials included. It checks for HTTP 401, 403 and 429 and visible human-verification / access-denied challenge text. If challenged, it stops.

Relevant source: `ingest/src/showtimes_ingest/browser.py`.

### 2. Showtimes collection

The Vue adapter reads the cinema directory, then retrieves each cinema's film/showing data. It maps film/session IDs, date, start/end time, screen, typed session attributes and sold-out boolean.

Relevant source: `ingest/src/showtimes_ingest/chains/vue/__init__.py`.

### 3. Data limitations

The reference's Vue adapter does **not** collect individual seat maps or ticket-category prices. Its screening record stores a sold-out flag, not a sold-seat count. Therefore it solves the showtime-discovery gap but does not solve Dugout's advance-sales metrics.

The separate [PilaScat/cinema-watch](https://github.com/PilaScat/cinema-watch) research document reports read-only Vue tests involving guest sessions, seat-map responses and ticket categories. This is useful research evidence, but the project explicitly put foreign-circuit work on hold; it is not proof of a production-grade, continuously operating Vue sales collector.

The [callamcallam/cinema-client](https://github.com/callamcallam/cinema-client) Python package is another code reference for Vue cinema, film, showtime, seat and ticket models. It is unofficial and includes booking-related methods; Dugout must not copy or invoke any booking/order operations.

## What this means for Dugout

| Requirement | Evidence | Dugout status |
|---|---|---|
| UK Vue cinema directory | Dedicated Vue adapter and public cinema list | Existing public directory parser; live sync not yet verified |
| Selected-film showtimes | Dedicated Vue collector in Showtimes | Offline parsers and ingestion ready; no live connector |
| Screening IDs, dates, times and screens | Mapped by Showtimes Vue adapter | Existing mapping needs field reconciliation |
| Sold-out flag | Mapped by Showtimes | Can be recorded separately; not a sold count |
| Individual seat statuses | Reported by Cinema Watch research | Parser exists; live source and status semantics unverified |
| Ticket-category prices | Reported by Cinema Watch / Cinema Client | Parser exists; live source and price semantics unverified |
| Confirmed tickets sold | No adequate proof from these references | Not solved |

## Recommended technical direction

1. Keep the existing `collectors/vue_payloads.py` parsers and `collectors/vue_ingestion.py` common ingestion layer.
2. Use the Showtimes browser design as the reference for a possible Vue read-only transport, rather than building another guessed HTTP client.
3. Keep the live adapter disabled until Vue confirms that the intended automated read-only access and polling frequency are permitted.
4. If permission is obtained, first validate one cinema and one selected movie; record the raw response shape, HTTP status, timestamp and source URL without storing credentials or personal data.
5. Only after showtimes validate, test seat-map and ticket-price responses separately. Do not assume a non-available seat is sold. Do not infer ticket sales from a sold-out boolean.
6. Keep all booking/order routes, seat selection, basket creation, reservation and payment operations out of the implementation.
7. Stop on 401, 403, 429, CAPTCHA, human-verification or access-denied responses. No proxy rotation, challenge solving, account/session impersonation or access-control workarounds.

## Deployment implications

The Showtimes project uses a browser-capable ingest container. Its browser transport depends on Playwright/WebKit, so it is not a drop-in addition to Dugout's current lightweight GitHub Actions Python workflow. Browser binaries increase workflow setup and runtime requirements. The reference's weekly showtime refresh is also not equivalent to Dugout's desired frequent advance-sales snapshots.

Before choosing a deployment path, compare GitHub Actions free-minute/storage limits and browser setup overhead. Do not add paid proxy infrastructure or paid APIs; those are outside Dugout's free-only requirement.

## Decision

The major gap is now narrowed:

- **Showtime source:** a credible, working third-party implementation exists.
- **Seat and price source:** independent read-only research exists, but sustained production operation is not established.
- **Permission:** still not confirmed.
- **Dugout live connection:** not implemented or activated.

The next implementation milestone, after permission is confirmed, is a one-cinema read-only showtime proof of concept using the existing common collector interface. Until then, continue offline integration and public venue metadata work only.
