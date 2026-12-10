# Curzon UK source research

Date: 2026-12-11

## Official public information confirmed

Curzon's official venue directory publishes cinema names, addresses and postcodes. The directory includes London venues plus regional locations including Canterbury, Colchester, Knutsford and Oxford. Venue pages and the Films pages are the official routes to current listings and booking.

Curzon's FAQ confirms customers select a venue or film, choose a performance, then continue to the booking page. Allocated seating is available for most performances, while some performances are unreserved. This means seat-map capture cannot be assumed for every show.

The official FAQ and online purchase terms state a £2 online booking fee per transaction, with exemptions for certain members. This is a transaction fee, not a ticket face-value component, and must be excluded from ATP. Ticket categories include Adult, Child, Senior and Under-25 concessions; member discounts and event/format prices must be handled separately.

## Data not yet validated

- Stable public/authorised structured venue and performance feed.
- Stable screening identifiers and date-range query semantics.
- Read-only seat-map data with explicit sold, available, house, broken, held and blocked meanings.
- Whether unreserved performances expose any seat-level sales data.
- Performance-specific ticket category face values in a repeatable machine-readable response.

## Implementation gate

Do not register a live collector until official booking data is validated for stable IDs and seat-status semantics. Keep allocated and unreserved performances distinct. Do not count unavailable seats as confirmed sold. Exclude the £2 online booking fee from ticket face value and avoid treating member-only discounts as standard public ticket prices.

## References

- Official venue directory: https://www.curzon.com/venues/
- Official FAQ: https://www.curzon.com/faq/
- Official online purchase terms: https://www.curzon.com/terms-and-conditions/visiting-website-and-online-purchase-terms/
