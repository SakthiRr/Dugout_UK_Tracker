# Vue and Cinema Tracker Project History Review

Research date: 2026-12-11

## Executive finding

Several public projects have independently investigated Vue's UK cinema website and its data. The strongest references are not identical to Dugout: they are API clients, showtime scrapers, and multi-circuit cinema watchers. In this review, no project was verified as a complete UK advance-sales tracker that persistently measures confirmed sold tickets and calculates historical gross across Vue venues.

The repositories below are technical references only. Their existence and successful past requests do not grant Dugout permission to automate undocumented Vue endpoints. Keep the current permission gate.

## 1. callamcallam/cinema-client — Python API client

Repository: https://github.com/callamcallam/cinema-client

Observed commit history:
- 2026-09-08 — Initial release.
- 2026-09-08 — Added high-level cinema API.
- 2026-09-08 — Fixed ODEON high-level parsing.
- 2026-09-08 — Added provider examples and clarified educational use.

What it contributes:
- Python client design for Vue and ODEON.
- High-level cinema → film → showing → seats/tickets object model.
- Raw provider payload access and typed client methods.

Limitations:
- Small four-commit history at the time of review.
- README expressly calls it unofficial educational software and says provider APIs are undocumented and may change.
- It exposes temporary-order/order-cancellation functionality. Dugout must not call order or booking methods.
- It is not a persistent historical advance-sales tracker.

Useful links:
- README: https://github.com/callamcallam/cinema-client
- Initial release: https://github.com/callamcallam/cinema-client/commit/be5d23050bb3557093db6ef628b0a5db61a0df9b
- API abstraction: https://github.com/callamcallam/cinema-client/commit/9efd46ded9518483db2212548b47bc252e10eec6
- Educational-use clarification: https://github.com/callamcallam/cinema-client/commit/236189c05f63afa6a393fc4085367ba38c79a22a

## 2. andycroll/vue_uk — Ruby Vue cinema/performance client

Repository: https://github.com/andycroll/vue_uk

Observed commit history:
- 2026-10-22 — Initial implementation to pull Vue cinemas and performances from myvue.com.
- 2026-10-30 — Added cinema coordinates and hourly cinema-list refresh.
- 2026-10-31 — Prepared 1.1.0 release and merged coordinate work.
- 2026-11-03 — Updated title handling and tests for cinebase 5.9.2.

What it contributes:
- UK-only cinema filtering based on GBP venues.
- Venue metadata lookup from public cinema pages.
- Film performance/showtime parsing and London-date handling.
- Fixture-based tests and a separate live-test task.

Limitations:
- Ruby, not Python.
- Performance/showtime client, not historical sold-ticket tracking.
- README describes guest-session API usage; this is not official API documentation or permission.
- License arrangement requires separate review before copying code. Dugout should use independently implemented logic and avoid copying until licensing is clear.

Useful links:
- README: https://github.com/andycroll/vue_uk
- Initial implementation: https://github.com/andycroll/vue_uk/commit/b6232b9f3793556d081239c8a84915429bbff81f
- Hourly cinema-list refresh: https://github.com/andycroll/vue_uk/commit/73bc54439e75cf859ea8c4f9c802667d58a9cf89
- 1.1.0 release preparation: https://github.com/andycroll/vue_uk/commit/c60aa64563a37844a3475beb72e7cd39f3c8b4df

## 3. AlexGordon0/showtime — multi-chain scraper and ingestion project

Repository: https://github.com/AlexGordon0/showtime

Observed commit history:
- 2026-11-20 — Added Vue API documentation and microservice-token notes.
- 2026-11-22 — Added Vue scraper base, sample JSON fixtures and cinema parsing tests.
- 2026-11-25 — Added showtime parsing and improved scraper error handling.
- 2026-11-27 — Added transaction-safe database ingestion and 401 retry handling.
- 2026-11-30 — Added dependency-injected Vue client tests and CLI-controlled scraping tests.

What it contributes:
- Most useful project-history example for testable scraper architecture.
- Separates scraper/client from database ingestion.
- Uses dependency injection and fixture tests.
- Documents cinema, film, showtime and seat-map response shapes.

Limitations:
- Its docs describe undocumented microservice endpoints and token acquisition; they are not official permission.
- Its recent 401-handling history is a warning that authentication/session behaviour can change or expire.
- A seat map or sold-out flag does not establish confirmed ticket sales or historical gross.
- The repository is a scraper/ingestion project, not proven as a persistent advance-sales gross tracker.

Useful links:
- Vue documentation: https://github.com/AlexGordon0/showtime/blob/main/docs/chains/vue.md
- Vue scraper added: https://github.com/AlexGordon0/showtime/commit/64ae85cf94e630ab79e5e50774d32db82c453f3d
- Showtime parsing and error handling: https://github.com/AlexGordon0/showtime/commit/43bc775ea76096906dbe85e1b16b57562b741e09
- 401 handling: https://github.com/AlexGordon0/showtime/commit/ccf2165b48a3eeccf02204fcddfae7fa95dbb18b
- Ingestion transactions: https://github.com/AlexGordon0/showtime/commit/bfb473d4cea498a9edbeaf8ea553d99df70a364d
- Client injection tests: https://github.com/AlexGordon0/showtime/commit/6880f5d4dc1f3c7c3f046c33ee24ae25b847bdd7

## 4. PilaScat/cinema-watch — multi-circuit cinema watcher

Repository: https://github.com/PilaScat/cinema-watch

Observed project research:
- 2026-11-16 — Published a survey of foreign cinema circuits, including Vue UK, with a limited read-only request sample.
- 2026-11-16 onward — Documented circuit-specific architecture requirements and why UK time zones/currencies must be modelled per venue.
- 2026-12-09 — Repository continued receiving dependency and security maintenance commits.

What it contributes:
- A written survey reporting Vue UK cinema list, programme, seat map and price data were readable in that project's limited tests.
- It reports 91 UK/Ireland cinemas at the time of its survey.
- It documents that UK and Ireland share the myvue.com host but use different currencies; currency and timezone therefore belong to the venue record.
- It warns that a Rome-based timezone assumption would be wrong for London.
- It has a broader multi-circuit registry design and seat-map watcher architecture.

Limitations:
- Its report is the author's observation, not Vue documentation, permission or a guarantee of current availability.
- It says its survey was limited (at most 10 requests per site) and was not a complete long-running sales audit.
- It is not a UK-only historical sales/gross tracker.
- Do not copy its endpoint calls into Dugout without resolving permission and terms.

Useful links:
- Foreign-circuit survey: https://github.com/PilaScat/cinema-watch/blob/main/docs/foreign-circuits.md
- 2026-11-16 circuit/timezone design notes are in that same document.

## Comparison for Dugout

| Project | Language | Strongest contribution | Historical confirmed sales/gross |
|---|---|---|---|
| cinema-client | Python | Client and object model | Not verified |
| vue_uk | Ruby | UK venue and performance model | Not verified |
| showtime | Python | Scraper/client separation, fixtures, DB ingestion | Not verified |
| cinema-watch | TypeScript | Multi-circuit watcher and research survey | Not verified |

## What Dugout should reuse as design lessons

1. Keep venue discovery, movie/showtime parsing, persistence and reporting separate.
2. Use fixture-driven tests and injected transports; never make live requests in unit tests.
3. Store each venue's country, currency and timezone rather than assuming all myvue.com venues are UK.
4. Keep UK-only venue selection explicit and test it.
5. Preserve raw seat status values. Do not turn every non-available seat into a confirmed sale.
6. Treat a sold-out boolean as a sold-out signal, not a ticket count.
7. Keep immutable timestamped snapshots if a permitted source eventually provides defensible sales data.
8. Do not call booking, order, hold, basket or payment endpoints.
9. Do not activate a live Vue collector until access is authorised and the source's status and price semantics are validated.

## Current Dugout status

- Public venue directory parser and SQLite sync: implemented and covered by offline tests.
- UK-only venue filtering: implemented and covered by tests.
- Official live public-page structure: partially validated for venue links; not a validated showtime feed.
- Automated Vue showtime/sales collector: not registered or scheduled.
- Permission request: prepared in [VUE_PERMISSION_REQUEST.md](VUE_PERMISSION_REQUEST.md).

Research conclusion: use cinema-client as the primary Python code-reading reference, showtime for testable scraper/ingestion architecture, vue_uk for UK-specific venue/performance concepts, and cinema-watch for multi-circuit/timezone design. None proves authorised access or audited advance-sales totals.
