# Showcase Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

- Official cinema directory lists 16 Showcase locations: Bluewater, Cardiff Nantgarw, Derby, Glasgow Coatbridge, Leeds, Liverpool, Peterborough, Southampton, Bristol Avonmeads, Coventry, Dudley, Glasgow Paisley, Leicester, Nottingham, Reading and Teesside.
- Official ticketing FAQ confirms advance ticket booking through the website, mobile app or cinema box office.
- Ticket prices vary by cinema, film, format, seating type, time and day. The website/app displays prices during the booking flow.
- Online booking fee is £2.50 per transaction. This fee must not be included in ticket face-value ATP.
- The FAQ distinguishes general admission, child, senior and student tickets and describes XLR and Gallery seating.

## Data gaps

- The public cinema directory is usable as a venue seed list, but the research view does not establish stable venue IDs or full address/postcode records.
- Publicly rendered pages list films and future releases, but this investigation has not verified a complete, structured showtime feed suitable for automated collection.
- No verified public seat-status endpoint or seat-level sales semantics have been established.
- Prices shown during booking may vary by format, seating type, date and time; do not treat one displayed price as a universal adult ticket price.

## Implementation gate

Do not register Showcase as a live collector until a public or authorised read-only source has been validated for:
1. Stable cinema IDs and venue metadata.
2. Matching film and performance IDs with start times.
3. Seat status semantics, including sold versus unavailable/held/house/broken.
4. Ticket face-value categories and price details.
5. Repeatable fixture captures and tests without a paid service or booking/payment action.

The booking fee must be excluded from the project's face-value ATP model.

## References

- Official cinema directory: https://www.showcasecinemas.co.uk/cinemas/
- Official ticketing FAQ: https://www.showcasecinemas.co.uk/faqs-ticketing-info/
- Official Showcase home/listings: https://www.showcasecinemas.co.uk/
