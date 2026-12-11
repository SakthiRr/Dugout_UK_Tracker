# Vue Public-Page Fallback

## Purpose

Build a free, read-only Vue data source for the Universal UK Cinema Tracker when Vue does not grant a private feed or permission for additional endpoints.

This fallback is limited to public pages that Vue makes available for ordinary browsing. It must not be treated as a ticket-sales source.

## Current robots.txt review

Checked 11 December 2026:

- Sitemap declared: https://www.myvue.com/sitemap.xml
- Disallowed: /book-tickets/
- Disallowed: /showing/
- Disallowed: /order/
- Disallowed: /screening/
- Disallowed: /my-account and account/login paths
- Other disallowed paths include /tag/, /components/, /cdn-cgi/ and /404.

Dugout must not crawl or automate paths disallowed by Vue's robots.txt. Do not attempt to evade robots rules, access controls, authentication, CAPTCHA, rate limits, or geographic restrictions.

## Public-page scope

Allowed candidate sources, subject to ordinary public access and current site rules:

1. Vue's public /legal/accessibility page, which currently exposes a list of venue-specific links.
2. Public cinema information pages, for venue names, addresses, and public venue metadata.
3. Public /whats-on pages, where showtime information is actually rendered when available.

The public /whats-on page currently returned no usable movie/session listing in the page content inspected on 11 December 2026. Its visible page text says Vue updates the screening schedule on Tuesdays for the following Friday-to-Thursday week.

## What this fallback may report

- Publicly listed Vue UK cinemas.
- Public venue page URLs and public venue metadata.
- A movie/session only when its title, date, time, venue and public booking link are explicitly present on a permitted public page.
- Source URL and collection timestamp for every record.

## What it must not report

- Ticket sales or sold-seat counts from public venue pages alone.
- Unavailable seats as confirmed sold seats.
- Sold-out status as a ticket count.
- Gross or occupancy without defensible source data.
- Information inferred from blocked, disallowed, private, or booking-only pages.

## Implementation rules

- Use an identifiable public page URL as the source for every parsed record.
- Respect robots.txt and Vue's published terms at every run; re-check before automated collection.
- Use conservative request pacing and conditional requests where supported.
- Stop on 403, 401, CAPTCHA, bot challenge, rate-limit response, or other access restriction. Do not retry around the restriction.
- No account login, order creation, seat holds, payment, booking flow, or personal data.
- Keep parser logic offline and fixture-tested.
- Do not register this fallback in the live operator registry until its permitted URL scope and real page structure have been validated.

## Current status

- Public-page fallback design: documented.
- Earlier research observed a venue-specific link list on /legal/accessibility, including Republic of Ireland venues (Dublin and Limerick); the UK parser excludes those two slugs.
- Latest GitHub Actions smoke test received HTTP 403 from /legal/accessibility. The runner cannot currently retrieve the directory, so no live venue sync is verified. Treat the earlier page observation as research, not current runner access.
- Homepage venue selector: search-indexed content lists venues, but rendered homepage extraction does not expose the selector consistently.
- Public sitemap: declared in robots.txt, but not yet parsed or validated.
- Public cinema page extraction: parser exists but raw live HTML structure still needs validation.
- Public selected-movie showtime extraction: not yet validated.
- Sales data: unavailable from this fallback unless Vue publishes explicit, reliable sales fields.


## Permission request

The prepared message for Vue customer-service chat is maintained in [VUE_PERMISSION_REQUEST.md](VUE_PERMISSION_REQUEST.md). Do not activate automated showtime or sales collection until an authorised source and its data semantics are confirmed. See [VUE_INTEGRATION_STATUS.md](VUE_INTEGRATION_STATUS.md) for the current 403 result and next steps.
