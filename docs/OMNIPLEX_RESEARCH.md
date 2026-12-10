# Omniplex UK source research

Date: 2026-12-11

## Official public information confirmed

The official UK website currently lists 22 UK locations across England, Scotland and Northern Ireland:
- England: Birmingham - Great Park, High Wycombe, Ipswich, Sunderland, Sutton Surrey, Wigan.
- Scotland: Clydebank, Glasgow - Renfrew Street.
- Northern Ireland: Antrim, Banbridge, Bangor, Belfast - Dundonald, Belfast - Kennedy Centre, Carrickfergus, Craigavon, Derry, Downpatrick, Dungannon, Larne, Lisburn, Newry, Omagh.

The site also lists Republic of Ireland locations separately. Those must be excluded from UK reporting.

The official website exposes a public booking journey with screening-specific seat selection and ticket-tier prices. Publicly indexed UK booking pages show seat categories such as Standard, Standard Saver, Standard Super Saver, Recliner, Arm Chair and Sofa, with GBP prices. The page also states that a £1 booking fee per admission may apply. The fee must be excluded from face-value ATP.

Official terms say schedules are set week to week and published on the website. They also state that seats are allocated in screenings unless stated otherwise. Ticket prices vary by day, time and seat tier; the FAQ directs customers to choose a film and performance to see the applicable tiered prices.

## Data not yet validated

- Whether the public site exposes a stable, documented, read-only performance feed suitable for automated collection.
- Whether each booking seat state can be unambiguously mapped to confirmed sold, available, house, broken, held or blocked.
- Whether seat-map states are available consistently for all UK locations and future performances.
- Stable venue and performance identifiers and their retention/uniqueness rules.
- Whether the public tier prices can be captured reliably for every performance without entering a purchase flow.

Search-indexed booking pages are evidence that seat layouts and ticket tiers are publicly rendered, but are not proof of a stable automated data interface. A seat being unavailable must not automatically be counted as sold.

## Implementation gate

Do not register a live collector yet. First validate the official public booking flow manually for one UK venue and a future performance, then establish whether read-only collection is permitted and stable. Keep UK venues only, GBP only, and remove any applicable £1 booking fee from face-value ATP. Keep ticket-tier prices separate; use the approved equal-weight eligible-category ATP model only when the eligible categories are consistently captured. Do not claim actual revenue.

## References

- Official UK homepage and location directory: https://www.omniplexcinemas.co.uk/
- Official terms: https://www.omniplexcinemas.co.uk/company/terms
- Official ticket changes page: https://www.omniplexcinemas.co.uk/ticketchanges/home
- Publicly indexed UK booking examples: https://www.omniplexcinemas.co.uk/booking/seats/lisburn/160140 and https://www.omniplexcinemas.co.uk/booking/seats/sutton/48955
