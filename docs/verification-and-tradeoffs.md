# Verification and design tradeoffs

## Engineering decisions

- **Preference relaxation:** A limited restaurant wine list may not contain three exact matches. The ordered search broadens taste, sweetness and category while retaining restaurant and serving format.
- **Structured AI selection:** The model chooses IDs from the eligible list; Python supplies factual descriptions. The same local ranking works when the model is unavailable.
- **Separate webhook and worker:** The HTTP connection does not need to remain open while recommendations and email are prepared.
- **SQLite and PostgreSQL:** SQLite supports the local catalog and queue without a separate server. The optional PostgreSQL adapter provides versioned catalog migration and review workflows.
- **Delivery recovery:** A timeout may occur after a provider accepted a message. Confirmed rejection can be handled without guessing; ambiguous acceptance is held for review to avoid duplicate sends.

## Published verification

The December 4 baseline [hosted CI run](https://github.com/ryanrowe2/restaurant-wine-recommendation-reference/actions/runs/47454996276) passed Python 3.10, 3.12 and 3.14; Python 3.12 recorded 367 tests executed, one optional skip. Earlier engineering certification is recorded in [release acceptance](release-acceptance.md), including the 325-test baseline at commit `dc328b3f2d14acb1f8a0b59472c69d096f1832e1`. The frozen v18 internal archive recorded 323 passing tests and 32 acceptance checks with 86% branch coverage.

## Live integration work

- X01: PostgreSQL migration, rollback, concurrency and restoration on an authorized server.
- X02: Authenticated Typeform, OpenAI and Postmark staging.
- X05: Production security, fault recovery and load checks.

The offline suite exercises provider contracts with simulated HTTP responses. Provider acceptance is not a mailbox delivery measurement. See [attribution](../ATTRIBUTION.md) for publication scope and [release acceptance](release-acceptance.md) for the gate policy. Historical remediation records remain in this directory.

### Historical v9 release hardening

The current release acceptance policy is documented in [release acceptance](release-acceptance.md). The [historical v11 remediation record](v11-six-finding-remediation.md) remains available as a redacted navigation record.
