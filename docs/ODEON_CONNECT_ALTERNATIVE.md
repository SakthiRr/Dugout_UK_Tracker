# ODEON Vista Connect V1/V2 alternative integration

## Why this adapter exists

The existing ODEON collector uses the ODEON website's `window.initialData`
bootstrap to obtain an OCAPI token. GitHub Actions received HTTP 403 from the
configured `/my-account/` page before any OCAPI endpoint was reached.

Vista documents a separate legacy Connect API (V1/V2). Its reference-data
workflow includes cinema listings, scheduled films/sessions, session tickets
and seat plans. A seat plan can include sold/unsold seat status. This makes
Connect a relevant alternative to investigate for our advance-sales tracker.

Official references:
- https://developer.vista.co/digital-platform/getting-started
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/reference-data/overview
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/general/security
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/api-reference/v1
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/api-reference/v2

## Access requirement

Connect is not an anonymous public API. The Connect deployment administrator
creates a `connectApiToken` and configures the client permissions. A tenant
header may also be required. Vista directs integrators to the local Vista
representative. We do not have an ODEON-issued Connect base URL or token yet.

HTTP 401 indicates an invalid/missing token. HTTP 403 can indicate that the
client is not authorised for that endpoint or that a CAPTCHA policy applies.
We will not work around those controls.

## Implemented adapter

- `collectors/odeon_connect.py`: separate, read-only Vista Connect client.
- `scripts/odeon_connect_smoke_test.py`: GET-only diagnostic.
- Only configured relative GET paths are called.
- No order, basket, seat-hold, reservation, booking or payment methods exist.
- No guessed ODEON host or endpoint paths are hardcoded.

## Required GitHub Actions secrets / variables

Secrets:
- `ODEON_CONNECT_BASE_URL`: exact Connect API base URL supplied by ODEON/Vista.
- `ODEON_CONNECT_API_TOKEN`: token issued for this integration.
- `ODEON_CONNECT_TENANT_ID`: only if Vista says the deployment requires it.

Variables (exact relative paths supplied by ODEON/Vista):
- `ODEON_CONNECT_CINEMAS_PATH`
- `ODEON_CONNECT_SESSIONS_PATH`
- `ODEON_CONNECT_SEATPLAN_PATH`
- `ODEON_CONNECT_TICKETS_PATH`

The paths must be confirmed against the ODEON deployment's own API documentation.
Do not copy endpoint paths from another Vista customer: deployments and versions
can differ.

Run locally or in a protected GitHub Actions workflow with:
`python -m scripts.odeon_connect_smoke_test`

## Status

Adapter implemented; live test pending. No ODEON Connect endpoint, token,
tenant ID or permission has been supplied. This is not a successful connection
and does not replace the existing OCAPI collector. Once authorised credentials
and exact paths are available, test cinemas first, then sessions, seat plans and
ticket prices. Confirmed sold seats must come only from explicit seat status;
do not treat all unavailable seats as sold.
