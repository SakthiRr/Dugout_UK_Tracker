# Parkway Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

Parkway's official website publishes film listings and ticket sales. Its official ticketing/privacy information states that most shows are unallocated seating; customers choose seats on arrival. Some shows use allocated seating, with seats assigned automatically and changeable on a seating plan where available.

This means a seat-map-based advance-sales tracker cannot assume every Parkway screening has a seat map. Unallocated performances may only support ticket/availability summary data if the official source exposes a reliable count.

The official site also supports online ticket purchases and QR-code collection. The reviewed public source does not establish a complete current venue directory, stable public screening IDs, a structured read-only showtime endpoint, or a universal booking fee/price schema.

## Data not yet validated

- Complete current UK venue list and stable venue identifiers.
- Stable structured showtime feed and screening IDs.
- For allocated performances, explicit seat-state semantics (sold, available, house, broken, held, blocked).
- For unallocated performances, a reliable sold/remaining count and its semantics.
- Performance-specific ticket categories and face values, plus booking-fee treatment.

## Implementation gate

Do not register a live collector until both allocated and unallocated performance cases have been validated. Keep unallocated shows as a separate capture mode; never fabricate seat-level sales for them. Do not infer sold from generic unavailable counts.

## References

- Official Parkway website: https://www.parkwaycinemas.co.uk/
- Official ticketing/privacy information (Barnsley venue subdomain): https://www.barnsley.parkwaycinemas.co.uk/privacy
