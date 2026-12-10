# Merlin Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

Merlin's official website lists a multi-region portfolio of cinema and theatre venues, including locations in Cornwall, Devon, Gloucestershire, Norfolk, North Yorkshire, Somerset, Scotland and Wales. Examples include Capitol (Bodmin), Flora (Helston), Phoenix (Falmouth), Regal (Redruth), Royal (St Ives), Savoy (Penzance), Embassy (Ilfracombe), Kings (Kingsbridge), Studio (Coleford), Regal Movieplex (Cromer), Regent (Redcar), Plaza (Weston-super-Mare), Astoria (Ayr), Merlin (Thurso), Pavilion (Galashiels), Scala (Prestatyn) and Strand (Rhyl). Theatre-only venues should be excluded from cinema film tracking unless they host qualifying film screenings.

Official venue pages publish individual addresses and prices. Examples show Standard Adult/Child/Senior, Movie Magic member prices, selected-screening Mini Movie/Super Saver deals, Event Cinema prices, and Premier seat uplifts. These are venue-specific and must not be merged as one chain-wide tariff.

The official terms state that online/telephone bookings incur £1 per ticket, up to a £5 ceiling. The booking fee is not part of ticket face value and must be excluded from ATP. The FAQ explains that a customer selects a venue, views the listings, and clicks a showtime to enter the booking engine.

## Data not yet validated

- A stable public/authorised structured venue and showtime feed across the separate venue subdomains.
- Stable screening IDs and repeatable date-range retrieval.
- Whether allocated seat maps are exposed for every venue/performance, and explicit sold/available/house/broken/held/blocked semantics.
- Performance-specific ticket category prices in a machine-readable response.
- Whether all venues use the same booking engine and data schema.

## Implementation gate

Do not register a live collector until at least one venue's official booking flow validates stable IDs, performance data and seat-state meanings, followed by a schema check across other venues. Exclude theatre-only listings, member-only prices, bundled Mini Movie deals and promotional discounts from standard adult face-value ATP. Exclude the £1 per-ticket online/telephone booking fee (capped at £5 per booking).

## References

- Official Merlin homepage and venue directory: https://www.merlincinemas.co.uk/
- Official FAQ example: https://ritz.merlincinemas.co.uk/faq
- Official terms: https://thurso.merlincinemas.co.uk/ticket-terms
- Official venue pricing examples: https://wsm.merlincinemas.co.uk/cinema-information and https://ayr.merlincinemas.co.uk/cinema-information
