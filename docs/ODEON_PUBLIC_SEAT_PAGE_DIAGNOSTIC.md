# ODEON public seat-page diagnostic

## Purpose
Inspect one publicly accessible ODEON seat-picker HTML page to learn whether the page itself exposes useful static structure for a future, permitted seat-availability integration.

Default test URL:
`https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=955-200539`

## Run
GitHub Actions → **ODEON public seat-page diagnostic** → Run workflow. Keep the supplied ODEON seat-picker URL and run the workflow.

## Safety and limits
- One ordinary unauthenticated HTTPS GET to `www.odeon.co.uk`.
- No browser impersonation, cookies, credentials, proxy, challenge solving, JavaScript execution, or retries.
- Does not call discovered API endpoints or submit forms.
- Does not create orders, bookings, reservations, or seat holds.
- Stops and reports access denied on HTTP 401/403/429.
- Static HTML inspection cannot establish live seat availability. A seat map may be loaded by JavaScript or require an authorised API credential.

## Current integration status
Showtime discovery is verified through Showtimes API v5. Seat-level sold/available status and ticket prices remain unverified. This diagnostic is exploratory only and does not change the production collector.
