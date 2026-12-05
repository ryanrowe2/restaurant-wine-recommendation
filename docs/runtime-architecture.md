# Runtime architecture

![Request lifecycle](../diagrams/request-lifecycle.svg)

The browser demo runs the preference form, catalog selection, recommendation construction and email preview in one local WSGI application. The integrated path separates webhook admission from background processing.

| Component | Responsibility |
|---|---|
| Typeform-compatible endpoint | Authenticate the raw body and resolve the restaurant binding |
| SQLite event store | Persist requests, track claims and delivery attempts |
| Catalog adapter | Read only the chosen restaurant's wines |
| Ranking engine | Filter eligible inventory, broaden preferences and rank candidates |
| OpenAI adapter | Select ordered catalog IDs when configured |
| Email renderer and Postmark adapter | Build the HTML email and submit it to the provider |

The worker loads the queue independently of the HTTP connection. SQLite is the default catalog implementation; PostgreSQL is an optional catalog adapter with versioned migrations. The event store remains SQLite. See [delivery lifecycle](webhook-and-email-delivery.md), [catalog ingestion](catalog-ingestion.md) and [integration setup](../examples/README.md).

Hosted CI exercises the offline reference and simulated provider contracts. Live provider staging and production deployment are separate integration work, documented in [verification and tradeoffs](verification-and-tradeoffs.md).
