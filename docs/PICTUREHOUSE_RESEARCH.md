# Picturehouse UK source research

Date: 2026-12-11

## Official public information confirmed

Picturehouse publishes a public cinema directory and a public online booking journey. Its official terms list London and regional cinemas, with venue names and many full postal addresses/postcodes. The directory includes venues such as Picturehouse Central, Ritzy, The Gate, West Norwood, Arts Picturehouse Cambridge, The Cameo Edinburgh, Cinema City Norwich, City Screen York, Chester, Duke of York's and Duke's at Komedia Brighton, Epsom, Exeter, Harbour Lights Southampton, Little Theatre Bath, Picturehouse at FACT Liverpool, Phoenix Oxford and Regal Henley-on-Thames.

The official website links users from film/showtime listings into the booking journey. The terms confirm tickets are sold at prices displayed for the relevant performance. The terms also state booking fees are non-refundable, but the public terms page reviewed does not establish a universal per-ticket or per-transaction fee amount for all bookings.

Picturehouse is part of the Cineworld group, but it must remain a distinct operator collector if its booking journey, venue identifiers or ticketing source differ from Cineworld's.

## Data not yet validated

- A stable public/authorised structured feed for all Picturehouse venues and date-range showtimes.
- Stable venue IDs and screening IDs exposed consistently in the public booking journey.
- Read-only seat-map status definitions distinguishing confirmed sold from house, broken, held, blocked and other unavailable states.
- Machine-readable performance-specific ticket category prices and applicable booking-fee treatment.
- Whether the Picturehouse booking system is technically shared with Cineworld and whether any existing Cineworld collector can be safely reused. Corporate ownership alone is not evidence of a shared interface.

## Implementation gate

Do not register a live collector until the official booking journey is validated for stable IDs, performance data, seat-state semantics and ticket categories. Do not infer sold seats from unavailable seats. Keep Picturehouse separate in the operator registry even if shared components are later proven reusable. Exclude booking fees from face-value ATP.

## References

- Official Picturehouse homepage and cinema directory: https://www.picturehouses.com/home
- Official Picturehouse terms and venue list: https://www.picturehouses.com/terms%26conditions
- Official terms of admission: https://picturehouses.com/termsofadmission
