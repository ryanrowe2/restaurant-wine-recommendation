# Restaurant Wine Recommendation

A full-stack Python application that generates personalized wine recommendations from restaurant-specific catalogs using preference-based ranking, structured AI selection, catalog validation and reliable automated email delivery.

An independent synthetic reference inspired by professional recommendation system development.

![Interactive wine recommendation application showing personalized results](docs/screenshots/recommendation-demo.png)

## Product Demonstration

### Interactive browser demo

Run the credential-free, local web application from the repository root:

```bash
python examples/demo.py
```

Open `http://127.0.0.1:8000` in your browser. Choose a fictional restaurant, wine preferences, serving format and meal pairing to generate actual catalog-validated recommendations. Inspect the ranking trace and preview the same HTML email template used by the delivery adapter. The demo uses the deterministic recommendation engine without live model calls, accounts, email sending or external assets.


### Recommendation email

The same catalog-validated recommendations are rendered into a responsive HTML email using the shared delivery template.

![Rendered wine recommendation email](docs/screenshots/recommendation-email.png)

<details>
<summary>Example JSON output</summary>

The offline demonstration generates three recommendations from a synthetic restaurant catalog for a customer requesting dry red wine with bold and spice characteristics, served by the glass and paired with red meat.

**Example recommendation output** (the `recommendations` array):

```json
[
  {
    "wine_id": "a01",
    "wine_name": "Juniper Ridge",
    "pronunciation": "JOON-ih-per rij",
    "origin": "Imaginary Valley",
    "type": "red blend",
    "description": "Your red meat pairing matches this wine. It matches your bold, spice preference."
  },
  {
    "wine_id": "a02",
    "wine_name": "Slate Orchard",
    "pronunciation": "slayt OR-cherd",
    "origin": "Imaginary Coast",
    "type": "red blend",
    "description": "Your red meat pairing matches this wine. It matches your bold preference."
  },
  {
    "wine_id": "a03",
    "wine_name": "Poppy Lantern",
    "pronunciation": "POP-ee LAN-tern",
    "origin": "Imaginary Foothills",
    "type": "rosé",
    "description": "This wine is available in the selected serving format. Catalog sweetness: semi-dry."
  }
]
```

</details>

## Core Functionality

- **Interactive frontend:** Responsive preference forms, ranked results, ranking trace and rendered email preview.

- **Webhook ingestion:** Authenticated form submissions, input validation and trusted restaurant identification.
- **Catalog management:** Restaurant-specific inventory, transactional updates and serving-format filtering.
- **Recommendation engine:** Preference-based ranking, meal pairing and progressive fallback.
- **AI integration:** Structured wine selection, catalog validation and deterministic fallback.
- **Automated email delivery:** HTML rendering, persistent delivery queues, controlled retries and reconciliation.
- **Operational reliability:** Duplicate-request protection, concurrent worker safeguards, health monitoring and data retention controls.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | Responsive HTML, CSS, server-rendered forms |
| Backend | Python, WSGI, Waitress |
| Database | SQLite, PostgreSQL, Psycopg2, SQL |
| AI integration | OpenAI API, structured outputs, JSON Schema |
| Webhook ingestion | Typeform, HMAC authentication |
| Email delivery | Postmark API, HTML |
| Testing and CI | unittest, GitHub Actions |
| Data formats | JSON, CSV |

PostgreSQL and Waitress are optional integrations.

## System Architecture

The application separates authenticated HTTP ingestion from asynchronous recommendation processing and email delivery through a persistent outbox.

### Request Lifecycle

![Request lifecycle](diagrams/request-lifecycle.svg)

Accepted requests are persisted before acknowledgment. Independent workers retrieve eligible inventory, generate validated recommendations and manage delivery state.

### Data Model

![Data model](diagrams/data-model.svg)

Composite catalog identities preserve restaurant-level inventory isolation, while transactional persistence maintains catalog integrity and delivery history.

### Recommendation Pipeline

![Recommendation fallback](diagrams/recommendation-fallback.svg)

Deterministic candidate selection constrains AI selections to eligible catalog records.

## Quick Start

**Requirements:** Git and Python 3.10 or newer. No external dependencies or API credentials are required for the offline demonstration.

### Clone and run

```bash
git clone https://github.com/ryanrowe2/restaurant-wine-recommendation-reference.git
cd restaurant-wine-recommendation-reference
python examples/demo.py
```

Open `http://127.0.0.1:8000` to use the application. For JSON-only output, run `python examples/pipeline.py`.

### Run the automated tests

```bash
python -B -W error::ResourceWarning -m unittest discover -s examples/tests -q
```

### Optional integration dependencies

```bash
python -m pip install -r requirements-integration.txt
```

See the [integration guide](examples/README.md) for database configuration, provider credentials, WSGI server setup and worker execution.

## Recommendation Algorithm and Catalog Engineering

### Candidate Selection and Ranking

- Enforces restaurant and serving-format eligibility throughout candidate selection.
- Progressively relaxes characteristic, sweetness and category preferences until sufficient eligible inventory is found.
- Ranks candidates by fallback priority, meal compatibility, characteristic overlap and deterministic identifier ordering.
- Selects three distinct recommendations from up to 12 candidates when inventory permits; otherwise the configured worker sends an availability notice.

### Database Engineering

- Validates catalog schemas, composite identities, normalized attributes and bounded input.
- Performs atomic inventory replacement with transactional readback verification.
- Enforces data integrity through database constraints, indexes and validation triggers.
- Implements an optional PostgreSQL adapter with nine version-tracked migrations, concurrency controls, stable identity mapping and preservation of reviewed catalog attributes.

## AI Integration and Email Delivery

### AI Integration

- Constrains OpenAI structured outputs to eligible catalog wine identifiers using dynamically generated JSON Schema.
- Validates response structure, identifier uniqueness, catalog membership and fallback priority.
- Constructs factual descriptions locally and provides deterministic recommendations when model selection fails.

### Email Delivery

- Generates escaped HTML emails with recipient validation and event correlation.
- Uses a durable outbox with duplicate-request protection, worker leases and attempt fencing.
- Implements bounded retries with exponential backoff and provider-aware retry scheduling.
- Holds uncertain submissions for reconciliation rather than risking duplicate delivery, with authenticated provider receipt verification.

## Testing and Engineering Quality

The published pre-frontend baseline verified 325 test cases (324 passed, one skipped) and 85–86% branch-enabled coverage across Python 3.10, 3.12 and 3.14. The frontend adds offline WSGI and email-rendering regression tests; see the linked CI results for the latest verification.

**Test coverage includes:**

- Recommendation correctness and restaurant-level isolation.
- Catalog integrity and transactional persistence.
- Webhook authentication and input security.
- Provider contracts, concurrent processing and delivery recovery.

Continuous integration verifies the exact tracked release artifact through automated tests, security scanning, documentation validation, regression evidence and minimum coverage requirements. External provider interactions are tested using simulated HTTP responses.

[View CI results](https://github.com/ryanrowe2/restaurant-wine-recommendation-reference/actions)

## Project Background

This independently authored reference uses fictional data and excludes confidential commercial materials. It is not the original employer application or a production deployment. Commercial confidentiality and third-party intellectual property rights remain protected. See [LICENSE](LICENSE) and [ATTRIBUTION.md](ATTRIBUTION.md) for copyright, usage terms and attribution.

## Documentation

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
<summary>Historical Engineering Records</summary>

- [Historical v7 release controls](docs/v7-security-remediation.md)
- [historical v11 remediation](docs/v11-six-finding-remediation.md)
- [historical v13 remediation](docs/v13-five-finding-remediation.md)
- [historical v14 remediation](docs/v14-four-finding-remediation.md)
- [historical v15 remediation](docs/v15-five-finding-remediation.md)
- [Historical v16 remediation](docs/v16-eight-finding-remediation.md)
- [v17 consolidated remediation record](docs/v17-consolidated-remediation.md)

</details>
