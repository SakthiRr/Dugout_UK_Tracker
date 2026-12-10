# UK cinema operator coverage

## Active project scope

**Omniplex UK only.** All other operators are out of active rollout scope. See [PROJECT_SCOPE.md](PROJECT_SCOPE.md).

## Current integration status

| Operator | Scope status | Collector status |
|---|---|---|
| Omniplex UK | Active target | Not implemented yet; official-source research completed |
| All other operators | Out of scope | Existing code/research retained; no further rollout |

## Omniplex implementation acceptance criteria

- Include UK Omniplex venues only: England, Scotland and Northern Ireland. Exclude Republic of Ireland locations and EUR prices.
- Track only movies explicitly selected by the user.
- Use official public or authorised sources; do not bypass login, CAPTCHA, bot challenges, IP restrictions or other access controls.
- Validate stable venue and screening identifiers before persisting records.
- Map seat statuses only when their meanings are established. Count confirmed sold seats only when explicitly identified as sold.
- Keep unavailable, held, house, broken and blocked seats distinct. Never infer sold from unavailable.
- Capture performance-specific ticket categories and prices. Exclude any booking fee from face-value ATP.
- Use the approved equal-weight average of eligible standard ticket categories only when category eligibility and prices are consistently captured.
- Label gross as a modelled estimate, not audited revenue.
- Add the Omniplex collector to the registry and workflow only after source validation, implementation and automated tests pass.
- Keep requests paced and use saved fixtures for tests. No paid APIs, integrations, VPS or additional monthly subscriptions.

## Preserved work

Previous operator research documents, source code and historical database records are retained. They are not active rollout targets under the current scope.
