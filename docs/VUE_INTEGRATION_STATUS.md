# Vue Integration Status

Last updated: 11 December 2026

## Current result

The manual GitHub Actions workflow `.github/workflows/vue-public-page-smoke.yml` attempted to read:

`https://www.myvue.com/legal/accessibility`

The GitHub-hosted runner received HTTP 403. The browser reader correctly stopped and raised `VuePublicAccessError`. This is an access restriction from the runner's perspective; it is not a parser failure and it is not evidence that the page is unavailable to ordinary visitors.

Do not retry repeatedly, rotate IP addresses, use proxies, extract session tokens, defeat bot checks, or switch to restricted booking/API routes to work around this response.

## What remains valid

- Offline Vue payload parsers and fixture tests.
- Offline conversion of supplied/approved Vue payloads into the shared `CollectionResult` format.
- SQLite ingestion tests using fixture data.
- Documentation and the prepared permission request in [VUE_PERMISSION_REQUEST.md](VUE_PERMISSION_REQUEST.md).

These tests validate our own parsing and persistence logic only. They do not validate live Vue connectivity or sales data.

## What is blocked

- Live public venue discovery from the GitHub Actions runner using the accessibility page.
- Live selected-film showtime collection.
- Live seat-map status and ticket-price collection.
- Confirmed sold-ticket counts, occupancy and gross.

Vue has not yet confirmed an authorised automated data source. The project must not register a live Vue collector or present Vue sales figures until permission/source approval and data semantics are validated.

## Next steps

1. Send the request in [VUE_PERMISSION_REQUEST.md](VUE_PERMISSION_REQUEST.md) through Vue's official customer-service channel and ask for the website/data team.
2. Ask Vue for an approved read-only feed or documented access method, plus permitted request frequency and field definitions.
3. If Vue approves a source, implement only that approved source and validate a small sample before scheduling collection.
4. Until then, keep Vue marked as **research / offline integration only**, not live tracking.

## Reporting rule

A GitHub Actions HTTP 403 must be reported as **access blocked**. It must never be converted into a successful empty venue list, zero screenings, zero tickets sold, or a successful live-sync status.
