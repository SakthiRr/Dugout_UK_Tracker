# UK cinema operator coverage

## Active project scope

The six active operators are **Cineworld, ODEON, Vue, Showcase, The Light and Omniplex**. See [PROJECT_SCOPE.md](PROJECT_SCOPE.md).

## Current integration status

| Operator | Scope status | Collector status |
|---|---|---|
| Cineworld | Active | Existing reference collector |
| ODEON | Active | Free showtime discovery verified; seat and price access unresolved |
| Vue | Active | Research completed; collector not implemented |
| Showcase | Active | Research completed; collector not implemented |
| The Light | Active | Research completed; collector not implemented |
| Omniplex | Active | Research completed; collector not implemented |

All other operators are out of active rollout scope. Their existing research and code are retained.

## Acceptance criteria for each active operator

- Include UK venues only. For Omniplex, exclude Republic of Ireland locations and EUR prices.
- Track only movies explicitly selected by the user.
- Use official public or authorised sources; do not bypass login, CAPTCHA, bot challenges, IP restrictions or other access controls.
- Validate stable venue and screening identifiers before persisting records.
- Count confirmed sold seats only when explicitly identified as sold by the source.
- Keep unavailable, held, house, broken and blocked seats distinct. Never infer sold from unavailable.
- Capture performance-specific ticket categories and prices; exclude booking fees from face-value ATP.
- Use the approved equal-weight average of eligible standard ticket categories only when category eligibility and prices are consistently captured.
- Label gross as a modelled estimate, not audited revenue.
- Add each collector to the registry and workflow only after source validation, implementation and automated tests pass.
- Keep requests paced and use saved fixtures for tests.
- No paid APIs, integrations, VPS or additional monthly subscriptions.

## Preserved work

Previous operator research documents, source code and historical database records are retained. They are not active rollout targets under the current scope.
