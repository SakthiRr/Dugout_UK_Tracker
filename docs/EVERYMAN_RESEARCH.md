# Everyman UK source research

Date: 2026-12-11

## Official public information confirmed

Everyman's official venue directory lists cinemas across England, Wales and Scotland. The current directory includes venues in East/West England, South West, East/West Midlands, Wales, Greater London, South England, North England and Scotland. Its FAQ says it operates more than 45 cinemas in the UK and directs customers to each cinema's individual page for exact addresses and contact details.

The official FAQ confirms:
- Ticket prices vary by location, time, day and event type.
- 3D screenings carry an additional surcharge.
- Online/phone bookings have a £2.50 Remote Booking Fee per transaction; this is not part of the ticket face value and must be excluded from ATP.
- The film programme is generally confirmed weekly, with listings released on Tuesday mornings; some major films may go on sale earlier.
- Customers can book without membership, although membership discounts may apply.

The official terms say online tickets are sold at the prices displayed for the relevant performance. They also distinguish the £2.50 per-transaction Remote Booking Fee from ticket prices. Member pricing/fee exemptions mean the tracker must capture the actual eligible public ticket categories and avoid treating membership-only discounts as standard adult face value.

## Data not yet validated

- Stable public/authorised structured venue and showtime feed.
- Stable screening IDs and a repeatable date-range query.
- Read-only seat map access and explicit meanings for sold, available, house, broken, held and blocked.
- Performance-specific ticket category prices exposed consistently without entering a payment/booking commitment.
- Whether the booking journey supports unauthenticated seat availability for every venue and performance.

## Implementation gate

Do not register a live collector until the official booking journey is validated for stable venue/screening identifiers and explicit seat-state semantics. Never count all unavailable seats as sold. Exclude the £2.50 per-transaction booking fee from ticket face value. Keep member discounts, event pricing and 3D surcharges separate from standard adult ticket categories.

## References

- Official venue directory: https://www.everymancinema.com/venues-list/
- Official FAQs: https://www.everymancinema.com/general-faqs/
- Official terms and conditions: https://www.everymancinema.com/terms-and-conditions/
