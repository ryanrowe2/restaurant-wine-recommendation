# Engineering evidence map

| Feature | Implementation and tests |
|---|---|
| Restaurant-scoped recommendation selection | [Pipeline](../examples/pipeline.py), [restaurant isolation tests](../examples/tests/test_restaurant_isolation.py), [fallback tests](../examples/tests/test_preference_fallback.py) |
| Browser questionnaire and email preview | [Demo](../examples/demo.py), [frontend tests](../examples/tests/test_frontend_demo.py) |
| Catalog import and transactions | [SQLite](../examples/catalog_store.py), [PostgreSQL](../examples/postgres_catalog.py), [migrations](../examples/migrations/) |
| Signed webhook | [Parser](../examples/webhook.py), [HTTP app](../examples/webapp.py), [security tests](../examples/tests/test_security.py) |
| Queue and reconciliation | [Delivery](../examples/delivery.py), [delivery tests](../examples/tests/test_delivery.py) |
| Model and email adapter | [Providers](../examples/providers.py), [provider tests](../examples/tests/test_provider_contracts.py) |
| Release verification | [Acceptance gate](../scripts/acceptance_gate.py), [release gate](../scripts/release_gate.py), [release acceptance](release-acceptance.md) |

See [attribution](../ATTRIBUTION.md) for publication boundaries and [verification and tradeoffs](verification-and-tradeoffs.md) for the remaining live integration work.
