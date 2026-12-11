# ODEON Vista Connect V1/V2 alternative integration

## Why this adapter exists

The existing ODEON collector uses the ODEON website's `window.initialData`
bootstrap to obtain an OCAPI token. GitHub Actions received HTTP 403 from the
configured `/my-account/` page before any OCAPI endpoint was reached.

Vista documents a separate Connect API (V1/V2). Its reference-data workflow
includes cinema listings, scheduled films/sessions, session tickets and seat
plans. A seat plan can include the individual status of seats. This makes
Connect a relevant alternative to investigate for our advance-sales tracker.

## What the public Vista documentation confirms

The published Connect documentation hosted on a Vista customer instance
(Reading Cinemas) describes this read-only call flow:

1. `V1.OData.Cinemas` - list cinema sites.
2. `V1.OData.GetNowShowingScheduledFilms` - retrieve scheduled films and
   sessions for selected cinema sites.
3. `V1.Data.GetTicketsForSession` - retrieve ticket types/prices for a session.
4. `V1.Data.GetSessionSeatPlan` - retrieve a session seat plan and current
   seat statuses.

It documents the seat-plan GET route in this form:

`/restdata.svc/cinemas/{cinemaId}/sessions/{sessionId}/seat-plan`

The same documentation explicitly says this endpoint is unrelated to an order.
It returns a seat layout containing individual seat status (examples include
sold and reserved). It is cached for a short period in typical deployments and
should be treated as close-to-real-time, not guaranteed real-time.

The V2 batch method `V2.BatchData.GetBatchDataForCinema` can return
scheduled films, sessions and tickets for a cinema in one request. Seat plans
are deliberately excluded from batch data because they are considered
real-time data.

**Important:** these endpoint names and route shape are documented by Vista,
but the documentation is hosted on a Reading Cinemas deployment. They are
technical evidence of the Connect API design, not proof that ODEON UK exposes
the same host, version, route configuration or permissions. We must not send
requests to another operator's deployment or assume its configuration works
for ODEON.

Official technical references:
- https://developer.vista.co/digital-platform/getting-started
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/reference-data/overview
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/general/security
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/seating/seat-data
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/api-reference/v1
- https://vistastats.vista.readingcinemas.com/WSVistaWebClient/api-docs/api-reference/v2

## Access requirement

Connect is not an anonymous public API. Every normal endpoint requires a
`connectApiToken` created and managed by the administrator of that Connect
deployment. A `tenantId` header may also be required for a multi-tenant
environment. The administrator assigns endpoint permissions to the client.

Vista's security documentation distinguishes:
- HTTP 401: missing/invalid token, or missing HMAC parameters if HMAC is enabled.
- HTTP 403: valid token without the required permission, or a required CAPTCHA
  response is missing.

We will not work around authentication, permissions or CAPTCHA controls.
We do not have an ODEON-issued Connect base URL, token or tenant ID yet.

## Implemented adapter

- `collectors/odeon_connect.py`: separate, read-only Vista Connect client.
- `scripts/odeon_connect_smoke_test.py`: GET-only diagnostic.
- Only configured relative GET paths are called.
- No order, basket, seat-hold, reservation, booking or payment methods exist.
- No ODEON host or endpoint paths are hardcoded.

## Required GitHub Actions secrets / variables

Secrets:
- `ODEON_CONNECT_BASE_URL`: exact Connect API base URL supplied by ODEON/Vista.
- `ODEON_CONNECT_API_TOKEN`: token issued for this integration.
- `ODEON_CONNECT_TENANT_ID`: only if Vista says the deployment requires it.

Variables (exact relative paths to be confirmed for ODEON):
- `ODEON_CONNECT_CINEMAS_PATH`
- `ODEON_CONNECT_SESSIONS_PATH`
- `ODEON_CONNECT_SEATPLAN_PATH`
- `ODEON_CONNECT_TICKETS_PATH`

Do not copy endpoint paths from another Vista customer as if they were
confirmed for ODEON. Once ODEON confirms its deployment and permissions, the
documented Connect call flow gives us a clear implementation target.

Run locally or in a protected GitHub Actions workflow with:
`python -m scripts.odeon_connect_smoke_test`

## Status

Adapter implemented; live test pending. No ODEON Connect endpoint, token,
tenant ID or permission has been supplied. This is not a successful connection
and does not replace the existing OCAPI collector.

Next technical test, after authorised credentials and ODEON-specific paths are
provided: request cinema list, then sessions and ticket prices, then the
order-independent seat-plan GET for one selected session. Confirmed sold seats
must come only from explicit seat status; do not treat all unavailable seats
as sold. Preserve the source timestamp and note that seat-plan responses may
be briefly cached.
