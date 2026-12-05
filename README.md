# Restaurant Wine Recommendation

A restaurant guest answers a short questionnaire about their wine preferences, meal and preferred serving format. The application finds three wines from that restaurant's own wine list and prepares a personalized recommendation email.

Built with Python, SQL, Typeform-compatible webhooks, OpenAI structured outputs and Postmark. This public reference implementation is based on my professional work developing restaurant wine recommendation systems.

## Product demonstration

![Interactive wine recommendation application showing personalized results](docs/screenshots/recommendation-demo.png)

Run `python examples/demo.py` from the repository root and open http://127.0.0.1:8000. Choose a restaurant and preferences, explore the recommendations, expand the selection explanation and preview the email. The browser demo uses the local ranking engine and a sample catalog.

### Recommendation email

![Rendered wine recommendation email](docs/screenshots/recommendation-email.png)

The email preview uses the same HTML renderer as the Postmark adapter.

[Expanded selection explanation](docs/screenshots/selection-explanation.png) · [Mobile view](docs/screenshots/recommendation-mobile.png) · [Availability email](docs/screenshots/availability-email.png)

## How recommendations work

The application first selects wines available at the guest's restaurant in the requested serving format. It searches for the closest taste matches, broadens preferences only when needed, and stops when it finds enough candidates.

### Example: dinner at Valley Table

The guest selects red, dry, bold and spicy wines by the glass to accompany red meat. The sample catalog contains 11 wines across three restaurants. Valley Table has six wines, four available by the glass. Copper Summit matches the taste and meal preferences but is available only by the bottle, so it is excluded.

| Search step | Category | Sweetness | Taste characteristics | Newly selected wine |
|---|---|---|---|---|
| 1 | Red | Dry | All | Juniper Ridge |
| 2 | Red | Dry | At least one | Slate Orchard |
| 3 | Red | Dry | Unrestricted | — |
| 4 | Red | Semi-dry | All | — |
| 5 | Red | Semi-dry | At least one | — |
| 6 | Red | Semi-dry | Unrestricted | Poppy Lantern |

Juniper Ridge matches both taste characteristics and the meal. Slate Orchard matches bold and the meal. Poppy Lantern is a semi-dry alternative available by the glass. The catalog currently classifies Poppy Lantern as red while displaying its type as rosé; the example follows the existing catalog classification. See [catalog notes](docs/catalog-ingestion.md).

The engine ranks wines first by the earliest selection stage, then by meal compatibility, number of shared taste characteristics and wine ID. If fewer than three eligible wines exist, the configured worker prepares an availability notice.

![Recommendation search and fallback](diagrams/recommendation-fallback.svg)

[Detailed ranking rules](docs/candidate-retrieval-and-ranking.md) · [Sample catalog](examples/synthetic_wines.csv) · [Ranking implementation](examples/pipeline.py)

## AI-assisted selection

The background worker can supply up to 12 eligible candidates to OpenAI. Python constructs a JSON Schema whose allowed wine IDs come from that candidate list. The model chooses and orders three IDs; the application checks their membership, uniqueness and selection priority.

For example, the model could return:

```json
{"recommendations":[{"wine_id":"a01"},{"wine_id":"a02"},{"wine_id":"a03"}]}
```

Python retrieves the corresponding wine names, origins, pronunciations and types and constructs the descriptions from catalog attributes. When model selection fails, the local ranking supplies the recommendations. The browser demo uses that local path.

<details>
<summary>Example recommendation JSON</summary>

The same Valley Table example produces the following recommendation array:

```json
[
  {
    "wine_id": "a01",
    "wine_name": "Juniper Ridge",
    "pronunciation": "JOON-ih-per rij",
    "origin": "Imaginary Valley",
    "type": "red blend",
    "description": "Pairs well with red meat and matches your preference for bold, spicy wines."
  },
  {
    "wine_id": "a02",
    "wine_name": "Slate Orchard",
    "pronunciation": "slayt OR-cherd",
    "origin": "Imaginary Coast",
    "type": "red blend",
    "description": "A bold wine that pairs well with red meat."
  },
  {
    "wine_id": "a03",
    "wine_name": "Poppy Lantern",
    "pronunciation": "POP-ee LAN-tern",
    "origin": "Imaginary Foothills",
    "type": "rosé",
    "description": "A semi-dry rosé available by the glass."
  }
]
```

</details>

## System architecture

![Request lifecycle](diagrams/request-lifecycle.svg)

The Typeform-compatible webhook authenticates a completed questionnaire, resolves the restaurant from its configured form binding, saves the request and acknowledges it. An independent worker loads the restaurant catalog, generates recommendations and submits the rendered email. The local browser demo runs the ranking and email preview directly without provider credentials.

[Runtime architecture](docs/runtime-architecture.md) · [Product contract](docs/product-contract.md)

## Catalog and database engineering

![Data model](diagrams/data-model.svg)

A wine is identified by the combination of restaurant ID and wine ID. That keeps inventory scoped to the correct restaurant, even when two restaurants use the same wine ID.

| Restaurant ID | Wine ID | Wine |
|---|---|---|
| venue_a | a01 | Juniper Ridge |
| venue_a | a02 | Slate Orchard |
| venue_b | b01 | Tideglass |

SQLite stores the catalog and request state in separate configured database files. Catalog replacement is transactional, so readers see a complete inventory. The optional PostgreSQL catalog adapter includes nine versioned migrations and a workflow for preserving reviewed wine attributes and pairing information across imports.

[Catalog ingestion and migrations](docs/catalog-ingestion.md)

## Automated email delivery

Saving the request before acknowledging the webhook allows the worker to process it independently. Repeated delivery of the same form token is recognized rather than creating another request. Workers claim pending work for a limited period; an attempt identifier prevents an expired worker from changing a newer attempt's state.

| Provider outcome | Next action |
|---|---|
| Confirmed acceptance | Save the provider message reference |
| Confirmed rate limit | Schedule a bounded retry |
| Permanent rejection | Record the failure |
| Timeout or uncertain acceptance | Hold for reconciliation and check the provider receipt |

A network timeout may occur after a provider has accepted the message. Holding uncertain submissions avoids automatically sending a second email. Provider acceptance records the handoff to Postmark; mailbox delivery is a later event.

[Webhook and delivery lifecycle](docs/webhook-and-email-delivery.md)

## Quick start

Requires Git and Python 3.10 or newer.

```bash
git clone https://github.com/ryanrowe2/restaurant-wine-recommendation-reference.git
cd restaurant-wine-recommendation-reference
python examples/demo.py
```

Open http://127.0.0.1:8000. To see the same recommendation example as JSON, run `python examples/pipeline.py`.

### Webhook integration example

A signed Typeform submission is translated to internal preferences such as:

```json
{"category":"red","sweetness":"dry","characteristics":["bold","spice"],"serving_format":"glass","pairing":"red_meat"}
```

The actual HTTP endpoint is `POST /webhook/<form-alias>`. The configured binding determines the restaurant. A newly queued request returns HTTP 202 with `{"status":"queued"}`; the worker processes it asynchronously.

Run `python examples/offline_workflow.py` to follow the signed submission, queued worker, simulated model response and rendered email locally.

[Signed request and response walkthrough](docs/product-contract.md) · [Integration setup](examples/README.md)

## Technology stack

| Component | Technologies |
|---|---|
| Frontend | HTML, CSS, server-rendered forms |
| Backend | Python, WSGI, optional Waitress |
| Catalog | SQLite, optional PostgreSQL and Psycopg2 |
| AI | OpenAI API, JSON Schema |
| Webhooks | Typeform, HMAC |
| Email | Postmark API, HTML |
| Testing and CI | unittest, Coverage.py, GitHub Actions |

## Testing and engineering quality

```bash
python -B -W error::ResourceWarning -m unittest discover -s examples/tests -q
```

The published December 4 baseline executed 367 tests with one optional skip in Python 3.12. All three Python CI jobs passed. The automated release gate checks the tracked archive, regression evidence, security and branch coverage. Provider adapters are exercised through simulated HTTP responses.

[December 4 baseline CI](https://github.com/ryanrowe2/restaurant-wine-recommendation-reference/actions/runs/47454996276) · [Latest CI](https://github.com/ryanrowe2/restaurant-wine-recommendation-reference/actions) · [Release acceptance](docs/release-acceptance.md)

## Project background and documentation

This independent reference uses fictional restaurant inventory. See [LICENSE](LICENSE) and [ATTRIBUTION](ATTRIBUTION.md) for the publication and usage terms.

- [Product contract](docs/product-contract.md)
- [Runtime architecture](docs/runtime-architecture.md)
- [Catalog ingestion](docs/catalog-ingestion.md)
- [Candidate retrieval and ranking](docs/candidate-retrieval-and-ranking.md)
- [Webhook and email delivery](docs/webhook-and-email-delivery.md)
- [Engineering evidence](docs/evidence-map.md)
- [Verification and design tradeoffs](docs/verification-and-tradeoffs.md)
- [Release acceptance](docs/release-acceptance.md)
- [Integration guide](examples/README.md)

<details>
<summary>Historical engineering records</summary>

- [Historical v7 release controls](docs/v7-security-remediation.md)
- [historical v11 remediation](docs/v11-six-finding-remediation.md)
- [historical v13 remediation](docs/v13-five-finding-remediation.md)
- [historical v14 remediation](docs/v14-four-finding-remediation.md)
- [historical v15 remediation](docs/v15-five-finding-remediation.md)
- [Historical v16 remediation](docs/v16-eight-finding-remediation.md)
- [v17 consolidated remediation record](docs/v17-consolidated-remediation.md)

</details>
