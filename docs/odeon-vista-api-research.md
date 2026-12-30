# ODEON Vista API research

## Known integration facts

- The current tracker collector expects a temporary guest JWT in ODEON page bootstrap data and uses the Vista OCAPI host `vwc.odeon.co.uk/WSVistaWebClient/ocapi/v1/`.
- The public website-page diagnostic returned HTTP 403 for the tested pages from GitHub Actions. That does not establish whether the API host itself is reachable.
- This research workflow makes one unauthenticated GET request to `/sites`. It does not extract tokens, log in, replay browser sessions, bypass queue or anti-bot controls, retry, or access customer/account data.
- An HTTP 401/403 from the API would mean the host responded but authorization/access is required; it would not prove that the endpoint is unusable with an authorized token.

## Vista OCAPI routes to investigate if authorized

- `GET /sites` — cinema/site discovery
- `GET /showtimes/by-business-date/{date}` — showtimes
- `GET /seat-layouts/{seatLayoutId}` — seat geometry/layout
- `GET /showtimes/{showtimeId}/seat-availability` — seat statuses
- `GET /showtimes/{showtimeId}/ticket-prices` — ticket prices

Seat availability and ticket-price access are licence/configuration dependent. Do not assume an endpoint is usable merely because it is documented.

## Public research reference

The independent `andycroll/odeon_uk` project documents ODEON cinema and performance retrieval through Vista OCAPI, and describes the public guest-token mechanism. This tracker will not adopt any queue-waiting-room or anti-bot circumvention technique. Use only normal public access or credentials issued for an authorized integration.

- https://github.com/andycroll/odeon_uk
- https://developer.vista.co/digital-platform/getting-started
