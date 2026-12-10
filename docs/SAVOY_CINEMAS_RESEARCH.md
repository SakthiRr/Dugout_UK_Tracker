# Savoy Cinemas UK source research

Date: 2026-12-11

## Official public information confirmed

Savoy's official website publishes venue names, telephone numbers and postal addresses. The public directory includes venues such as Nottingham, Worksop, Boston, Corby, Grantham, Doncaster, Catterick Garrison and Gainsborough. The directory is a useful starting seed but should be rechecked for completeness before creating a national venue file.

Savoy's official terms describe ticket concession categories including Adult (15+), Child (12 months to 14), Student and Senior. The terms also state tickets are generally non-transferable and non-refundable, with performance changes handled by transfer or refund.

## Data not yet validated

- Complete current UK venue list and stable venue identifiers.
- Public structured showtime feed and stable screening IDs.
- Whether all venues support allocated seating and whether seat maps are available without beginning a booking.
- Explicit seat-state meanings distinguishing sold from held, house, broken or blocked.
- Performance-specific ticket category prices and any booking-fee treatment.

## Implementation gate

Do not register a live collector until a representative official booking flow is tested and stable identifiers and seat-state semantics are confirmed. Do not infer sold counts from unavailable seats or from a sold-out label. Keep concessions, premium formats and event pricing separate from standard adult ticket categories.

## References

- Official Savoy website and cinema directory: https://www.savoycinemas.co.uk/
- Official Savoy terms PDF: https://savoycinemas.co.uk/Terms%26Conditions.pdf
