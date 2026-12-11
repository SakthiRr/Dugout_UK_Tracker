# ODEON Showtimes API test

## Purpose
A separate, read-only ODEON discovery route using Showtimes API v5. It does not replace the existing Vista OCAPI collector and does not bypass the ODEON homepage HTTP 403.

## What it tests
1. ODEON UK cinema discovery using chain ID `odeon_gb`.
2. Film title search, with optional release-year disambiguation.
3. ODEON showtimes for the selected film and requested date range.

The adapter uses documented v5 GET endpoints only. It does not call seat, order, basket, reservation, hold, or payment endpoints.

## Free-plan limits
The documented Free plan is for non-commercial use, allows 200 requests in a rolling 7-day window and 1 request per second, with up to 50 results per page. Free data includes cinema/showtime/film discovery and booking links, but excludes seat-level sales, ticket prices, format/accessibility attributes, and the showtime changes feed. The smoke test uses a small number of requests and spaces them by at least 1.05 seconds.

Do not use these results as confirmed ticket sales, seat occupancy, or gross. A booking link is only a link supplied by the source.

## Setup
1. Create a free account at https://showtimes-api.com/uk.
2. Create/copy the API token from its API tokens page.
3. In the GitHub repository, open Settings → Secrets and variables → Actions → New repository secret.
4. Set the secret name to `SHOWTIMES_API_TOKEN` and paste the token as its value. Never commit or paste the token into source code.
5. Open Actions → **ODEON Showtimes API Read-Only Test** → Run workflow.

## Result interpretation
- `ODEON_CINEMAS_RETURNED`: cinema rows returned by the chain endpoint; pagination metadata indicates whether the full list was retrieved.
- `FILM_CANDIDATE`: matching film records. If more than one title/year candidate exists, rerun with the correct release year.
- `ODEON_SHOWTIMES_RETURNED`: matching ODEON showtimes returned for the date range.
- `API_REQUESTS_USED`: number of requests consumed by this run.

## Current status
Code is committed separately from the Vista OCAPI collector. It is not live-tested until the user adds their own free API token and runs the workflow. This source is discovery-only and does not solve seat-level sales or price capture.
