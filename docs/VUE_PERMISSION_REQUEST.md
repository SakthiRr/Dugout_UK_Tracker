# Vue read-only data access permission request

Use Vue's official customer-service chat to route this request to its website, data, or partnerships team. Vue's FAQ directs customers to its chat support and lists customer-service availability as 9am-7pm daily.

## Message to Vue

Hello Vue team,

I am developing a free, non-commercial UK cinema advance-booking tracker for personal research. I would like to include Vue cinemas alongside other UK cinema operators.

The tracker would only monitor movie titles selected by the user and aggregate publicly available advance-booking information. I am not seeking access to customer accounts or personal data, and the tracker would never make bookings, reserve seats, add tickets to baskets, or process payments.

Could you please confirm whether Vue permits automated, read-only access for this purpose, and whether you can provide an approved public feed, documented API, or other authorised data source?

If access is permitted, I would be grateful for guidance on:

1. UK cinema identifiers and venue metadata.
2. Selected-film showtimes, screening dates and start times.
3. Seat-map status definitions, including which statuses (if any) represent confirmed sold tickets.
4. Ticket-category face prices, including whether prices include VAT and exclude booking fees.
5. Permitted request frequency, rate limits, caching requirements and attribution.
6. Any technical or contractual conditions for a free, non-commercial tracker.

I am happy to restrict collection to a conservative schedule and follow any conditions you specify. If automated access is not permitted, please confirm whether there is an approved alternative for accessing this information.

Thank you.

## Why we are asking

The public accessibility index and cinema pages are useful for venue discovery and venue metadata. The public page content inspected so far does not establish a reliable structured selected-movie showtime feed or seat-sales data source.

Third-party open-source projects describe Vue microservice endpoints, but those observations are not official permission or documentation. Dugout will not call undocumented booking/order endpoints or bypass access controls.

## Current project rule

Do not activate automated Vue showtime, seat-map, ticket-price or sales collection until Vue confirms an authorised source and the data semantics have been validated. The public venue directory parser and its offline SQLite tests may continue to be maintained independently.
