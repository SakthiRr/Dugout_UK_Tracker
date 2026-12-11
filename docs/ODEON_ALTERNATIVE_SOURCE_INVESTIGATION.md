# ODEON Alternative Source Investigation

**Date:** 2026-12-11  
**Status:** Research complete; no safe drop-in source found.

## New candidate reviewed: `andycroll/odeon_uk`

The Ruby gem `odeon_uk` and its parent project `andycroll/atthemovies` provide evidence that a third-party implementation has recently collected ODEON cinema and showtime listings from Vista OCAPI. Its project status report records 101 ODEON UK cinemas and advertised performances through April 2027 during a live check dated 31 October 2026.

However, this is **showtime discovery**, not proof of seat-level sales tracking. The documented gem API covers cinemas and performances; the reviewed project documentation does not establish a read-only seat-map/sold-seat/ticket-price collector.

### Access method concern

The gem's current documentation says it obtains a public guest token by running `curl-impersonate` with a Chrome TLS/HTTP profile against ODEON's account bootstrap page. It specifically describes this as skipping a Queue-it waiting room that other pages redirect to.

Although the project describes the token as a public visitor token, the waiting-room avoidance is not a route we should reproduce in this tracker. We must not use browser/TLS impersonation to evade a provider queue, bot challenge, or access restriction. We also must not import or reuse tokens obtained by another project.

## Decision

- Do **not** add `odeon_uk`, `cinebase`, or `curl-impersonate` as a workaround for the existing HTTP 403.
- Do **not** run any booking/order endpoints or seat-hold demonstrations.
- Do **not** treat the 101-cinema showtime result as seat-level validation.
- Keep ODEON seat-level collection marked **BLOCKED — no verified permitted access source**.
- Preserve the existing seat-status and price normalisation code for a future authorised source.

## What remains required to meet the tracker goal

A candidate source must demonstrably provide, without bypassing access controls:
1. Individual seat IDs and statuses for a selected screening.
2. Clear status semantics so only explicit sold statuses count as confirmed tickets sold.
3. Ticket-category prices and tax/fee treatment.
4. A free, repeatable, read-only collection method suitable for GitHub Actions.

Until such a source is found or ODEON/Vista provides authorised access, no honest implementation can claim confirmed ODEON seat-level sales.

## Sources reviewed

- `andycroll/atthemovies` README and `docs/rebuild-status.md`, including its 31 October 2026 provider check.
- RubyGems documentation for `odeon_uk` 5.2.0, including the guest-token section.
- `callamcallam/cinema-client` README and `src/cinema/odeon.py`, reviewed at commit `236189c05f63afa6a393fc4085367ba38c79a22a`.
- Existing Universal UK Tracker ODEON smoke test, which stopped at HTTP 403 before any OCAPI seat or price request.

