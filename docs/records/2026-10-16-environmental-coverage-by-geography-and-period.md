# Environmental coverage by geographic-quality flags and observation period

- Temporal observations: **19,881**
- Cross-tab reconciliation: **19,881 / 19,881 rows**
- Missing or invalid JSON flags: **0** (not interpreted as marine verification)

| Geographic-quality group | Period | Total records | Complete environment | Partial environment | No valid values | Distinct species-rank IDs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ON_LAND | 2000-2009 | 417 | 168 | 0 | 249 | 83 |
| MARINE_UNSURE (excluding ON_LAND overlap) | 2000-2009 | 1 | 1 | 0 | 0 | 1 |
| Neither ON_LAND nor MARINE_UNSURE | 2000-2009 | 387 | 211 | 109 | 67 | 81 |
| ON_LAND | 2010-2019 | 5,767 | 1,006 | 0 | 4,761 | 254 |
| MARINE_UNSURE (excluding ON_LAND overlap) | 2010-2019 | 0 | 0 | 0 | 0 | 0 |
| Neither ON_LAND nor MARINE_UNSURE | 2010-2019 | 1,245 | 753 | 321 | 171 | 282 |
| ON_LAND | 2020-2026 | 9,604 | 2,367 | 15 | 7,222 | 518 |
| MARINE_UNSURE (excluding ON_LAND overlap) | 2020-2026 | 0 | 0 | 0 | 0 | 0 |
| Neither ON_LAND nor MARINE_UNSURE | 2020-2026 | 2,460 | 1,574 | 498 | 388 | 481 |

Coverage is measured against the feature columns supported by that period, including static terrain. The groups are diagnostic only; they do not select species or filter observations. `ON_LAND` has priority over `MARINE_UNSURE`; malformed/missing flag arrays are counted separately and are not treated as proof of marine location.

Current marine selection is Policy B under D-054. Exact `ON_LAND` and `MARINE_UNSURE` flags remain excluded; for other records, a water-centre match is required and uncertainty is recorded as a diagnostic.
