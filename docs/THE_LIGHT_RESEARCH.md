# The Light UK source research

Date: 2026-12-11

## Official public information confirmed

The official homepage currently lists 14 locations:
Addlestone, Banbury, Bolton, Bradford, Cambridge, Huddersfield, New Brighton, Redhill, Sheffield, Sittingbourne, Stockport, Thetford, Walsall and Wisbech.

The official site links visitors to local cinema pages and a What's On section. This is a useful venue seed list and establishes that the chain publishes its programme on its own website.

The Light's published terms state that ticket prices vary by screen position, performance time, title, sales channel and ticket type. The Banbury terms state that online/sales-channel ticket prices include a £1.40 per-ticket booking fee. That fee must be removed from face-value ATP if the displayed price is inclusive.

## Data not yet validated

- Stable public cinema identifiers and a complete structured venue directory with postcodes.
- A stable public performance feed with source screening IDs and start times.
- A read-only seat map with explicit sold/available/house/broken/held meanings.
- Performance-specific ticket categories and face values in machine-readable form.

Third-party listings and aggregators may help cross-check the chain's programme, but are not runtime dependencies and do not establish seat-level sales.

## Implementation gate

Do not register a live collector until official or authorised data exposes stable venue and screening IDs, verified seat-status semantics and ticket category prices. Unknown/unavailable seats must not be counted as sold. Any inclusive booking fee must be excluded from face-value ATP.

## References

- Official chain homepage and venue list: https://thelight.co.uk/
- Official Banbury terms: https://banbury.thelight.co.uk/terms
- Official Bradford terms: https://bradford.thelight.co.uk/terms
