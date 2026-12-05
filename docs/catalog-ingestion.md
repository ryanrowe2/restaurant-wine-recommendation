# Catalog ingestion and database design

The sample CSV contains 11 wines at three restaurants: Valley Table (six), Harbor House (four) and Single Oak Café (one). Each row has a restaurant ID, wine ID, display details, category, sweetness, taste tags, glass/bottle availability and meal pairings.

![Catalog data model](../diagrams/data-model.svg)

Restaurant ID plus wine ID identifies a wine. Imports validate the entire replacement before updating a restaurant's catalog in a transaction. An empty replacement requires explicit authorization for an existing restaurant. Database constraints and validation triggers protect required fields and normalized tags.

The optional PostgreSQL adapter has nine versioned migrations. Its stable identity mapping and reviewed pairing archive preserve approved information across inventory replacement, including periods when a wine is absent. The SQLite event store tracks requests separately from catalog records.

## Sample catalog note

Poppy Lantern (`venue_a/a03`) has internal category `red` and display type `rosé`. The demo offers rosé as a separate category. The worked example therefore discovers it during red/semi-dry relaxation, not during category relaxation. The existing data is retained; any category correction requires a separate catalog change and new ranking evidence.

See [CSV](../examples/synthetic_wines.csv), [SQLite catalog adapter](../examples/catalog_store.py), [PostgreSQL adapter](../examples/postgres_catalog.py) and [migrations](../examples/migrations/).
