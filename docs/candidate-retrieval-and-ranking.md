# Candidate retrieval and ranking

The recommendation engine takes a restaurant ID, a catalog and normalized preferences. Restaurant identity and serving format are eligibility rules throughout the search.

## Worked example

Valley Table, red, dry, bold and spicy, by the glass, red meat: 11 total catalog records, six at the selected restaurant, four available by the glass. The first two stages discover Juniper Ridge and Slate Orchard. The engine then searches red/dry without required tags, red/semi-dry with all tags, with any tag, and without required tags. The sixth stage discovers Poppy Lantern. Its internal category is red and displayed type is rosé; see [catalog notes](catalog-ingestion.md). Copper Summit is excluded because it is bottle-only.

| Priority tier (zero-based) | Selected wine | Shared taste tags | Meal match |
|---|---|---|---|
| 0 | Juniper Ridge | 2 | Yes |
| 1 | Slate Orchard | 1 | Yes |
| 5 | Poppy Lantern | 0 | No |

## Search and ordering

For the requested category, the engine tries the requested sweetness, adjacent sweetness (dry/semi-dry or sweet/semi-sweet), then unrestricted sweetness. At each step it tries all selected descriptors, any selected descriptor, then no required descriptors. If necessary it repeats with an unrestricted category. Duplicate stages are removed. With no selected descriptors only the unrestricted descriptor step is needed. Each wine keeps its earliest matching stage. The search stops after a complete stage finds at least three eligible wines. Sort by earliest stage, then meal match, then shared tag count, then wine ID. The demo returns the first three; the configured model path can consider up to 12 from the reached stages.

The model returns three unique candidate IDs. It must retain wines from tiers stricter than the third-best tier, and cannot pick a wine from a later tier. Python constructs descriptions locally from catalog facts and a template. If model selection fails, the worker uses the deterministic ranking.

See [pipeline](../examples/pipeline.py), [provider adapter](../examples/providers.py), [output contract](../examples/recommendation_contract.json) and [fallback tests](../examples/tests/test_preference_fallback.py).
