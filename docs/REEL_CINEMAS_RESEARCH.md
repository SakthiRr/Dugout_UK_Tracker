# REEL Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

REEL's official cinema directory currently lists 16 venues: Bishop Auckland, Blackburn, Borehamwood, Bridgnorth, Burnley, Chippenham, Chorley, Fareham, Farnham, Hull, Morecambe, Port Talbot, Quinton, Rochdale, Wakefield and Widnes. The official site publishes venue descriptions and links to individual cinema information.

REEL's FAQ says the cinema week runs Friday to Thursday and listings are normally updated Monday evening (Tuesday on a Bank Holiday). It identifies Adult and Child as its two main ticket types, with Premier seating as a separate premium category. Prices are published under each cinema's Info tab, so prices must be venue-specific. Meerkat discounts, event cinema and premium seating must be kept separate from standard adult face value.

The official FAQ describes a booking restriction that prevents a customer from leaving a single seat between groups. This is a booking rule, not evidence that such seats are sold.

## Data not yet validated

- Stable public/authorised structured venue and screening feed.
- Stable screening IDs and date-range retrieval.
- Whether the booking journey exposes a read-only seat map before purchase.
- Exact seat status meanings distinguishing sold from unavailable due to single-seat rules, held, blocked, house or broken.
- Machine-readable performance-specific Adult/Child/Premier prices.
- Whether a booking fee applies to all channels or only particular flows; no universal amount is asserted in this research.

## Implementation gate

Do not register a live collector until official booking data is validated. In particular, the single-seat protection rule can make seats unavailable without being sold; such seats must never be added to confirmed sold totals. Capture each cinema's price list and actual performance ticket categories separately. Keep event, discount and premium categories distinct.

## References

- Official cinema directory: https://reelcinemas.co.uk/cinemas/
- Official FAQ: https://reelcinemas.co.uk/faq/
- Official terms: https://reelcinemas.co.uk/terms/
