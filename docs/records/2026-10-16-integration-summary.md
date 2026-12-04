# OBIS–Bio-ORACLE integration run summary

- Cleaned OBIS rows preserved: **33,611**
- Original OBIS fields preserved exactly: **112 of 112**
- Output environmental feature columns: **382**
- Selected source products: **106** (55 baseline, 50 SSP245, one static terrain product)
- Output: `data/interim/integrated/full/integrated_observations.parquet` (10,147,671 bytes)
- Format: GeoParquet 1.1.0, compression ZSTD
- Distinct raster cells occupied by source observations: **983**

## Temporal assignments

| Time mapping | Source rows |
| --- | ---: |
| 2020–2026 (SSP245 coordinate 2020) | 12,064 |
| 2010–2019 (Bio-ORACLE coordinate 2010) | 7,012 |
| 2000–2009 (Bio-ORACLE coordinate 2000) | 805 |
| no_supported_slice | 13,730 |

## Spatial and environmental coverage

| Status | Rows |
| --- | ---: |
| matched | 33,611 |

| Environmental value status | Rows |
| --- | ---: |
| no_valid_source_values_at_cell | 12,858 |
| complete_environmental_values | 6,080 |
| outside_supported_time_range | 10,425 |
| missing_or_invalid_date | 3,283 |
| partial_environmental_values | 943 |
| ambiguous_date_assignment | 22 |

The full per-feature non-null, null, legitimate-zero and source-period counts are in the machine-readable manifest. NetCDF fill masks and scale/offset metadata were handled by netCDF4 automatic decoding exactly once.
A matched raster cell does not prove marine eligibility. The separate temporal, marine and grid workflow records that evidence gate.
