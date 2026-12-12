# ODEON integration status

**Updated:** 2026-12-12

## Working route

The separate Showtimes API v5 adapter is the currently verified ODEON discovery route. It can:

- Search for a film and disambiguate by release year.
- Retrieve ODEON UK showtimes for a requested date range.
- Discover ODEON cinema records.
- Paginate results and report whether the returned dataset is complete.
- Respect the documented free-plan request pacing.

The user's successful validation returned 297 showtimes across all UK chains, including 76 ODEON showtimes, for *King* on 24 December 2026. This is a historical test result, not a live count for today.

## Not yet working

- The existing ODEON Vista OCAPI collector is blocked at its public website bootstrap by HTTP 403 in GitHub Actions.
- The public seat-picker diagnostic also encountered HTTP 403 / Cloudflare challenge.
- The existing ODEON seat-map and ticket-price parser has not been validated against a successful authorised ODEON response.
- The Showtimes API Free plan does not provide seat-level status or ticket prices.

Do not convert showtime counts, unavailable seats, or booking links into sold tickets, occupancy, or gross.

## Next implementation stages

1. Keep the Showtimes API discovery route isolated from the Cineworld collector and workflow.
2. Add a dedicated ODEON ingestion adapter that maps verified ODEON cinema and showtime fields into the shared SQLite schema. Preserve source IDs, source URLs, timestamps and raw source fields.
3. Add fixture-based unit tests for mapping, pagination, duplicate prevention and date handling before connecting live collection.
4. Run the dedicated ODEON workflow manually first, then consider an automated schedule only after the database artifact lifecycle and API request budget are confirmed.
5. Keep seat and price capture disabled until ODEON/Vista provides authorised read-only access or another permitted source is verified.

## Access and cost rules

- Free services only. Do not introduce a paid API or subscription.
- Do not bypass Cloudflare, CAPTCHA, login, IP restrictions or other access controls.
- Do not call order, basket, reservation, seat-hold or payment endpoints.
- The ODEON support request for authorised Vista Connect / OCAPI access remains pending. If credentials are supplied, store them as GitHub Actions secrets; never commit them.

## Separation guarantee

Do not modify `.github/workflows/manual-tracking.yml` or `collectors/cineworld.py` for ODEON work. ODEON changes must use their own files and workflow.
