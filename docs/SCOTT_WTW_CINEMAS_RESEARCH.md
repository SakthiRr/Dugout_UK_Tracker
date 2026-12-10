# Scott Cinemas and WTW Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

Scott Cinemas' official venue finder lists six Scott-branded locations: Barnstaple, Bridgwater, Bristol Westbury Park, Exmouth, Newton Abbot and Sidmouth. It separately lists four sister WTW cinemas: Newquay, St Austell, Truro and Wadebridge. Keep Scott and WTW as separately labelled operator groups in reporting unless later evidence supports a shared corporate collector; do not silently combine them under the Scott brand.

Scott's official FAQ states that showtimes are generally published Monday evening for the Friday-to-Thursday cinema week, with some major releases available earlier under Advance Bookings. It also explains that the booking flow leads from a film time to the booking process.

Official venue pages publish distinct ticket prices by cinema and seating area (for example, stalls/balcony or standard/premium), plus Adult, Teen, Child, Senior, Student, 3D and concession types. A venue's price table is not a substitute for the actual performance price. The FAQ also explains that balcony/circle seating may cause other auditorium sections to display as sold, and mixed seating sections can affect the free-seat quantity indicator. This is a critical warning against interpreting every rendered "Sold" seat as a real sale.

Scott's FAQ confirms online booking fees exist, but the amount is not asserted here because the reviewed official page does not establish a universal amount.

## Data not yet validated

- Stable public/authorised structured venue and screening feed.
- Stable screening identifiers and complete date-range retrieval.
- Seat map schema and status meanings across all Scott and WTW sites.
- How the booking system represents seats in other seating sections when a specific section is selected.
- Performance-specific ticket prices and booking-fee amount in a machine-readable response.

## Implementation gate

Do not register a live collector until a test performance confirms stable identifiers and correct seat semantics. In particular, never count seats rendered "Sold" in a non-selected seating section as sold; the official FAQ explicitly describes this display behaviour. Keep Scott and WTW reporting identities distinct and exclude online booking fees from face-value ATP.

## References

- Official Scott venue finder: https://www.scottcinemas.co.uk/findme
- Official Scott online FAQ: https://sidmouth.scottcinemas.co.uk/onlinefaq
- Official Scott venue prices: https://sidmouth.scottcinemas.co.uk/yourcinema
- Official Scott sister cinema listing: https://www.scottcinemas.co.uk/findme
