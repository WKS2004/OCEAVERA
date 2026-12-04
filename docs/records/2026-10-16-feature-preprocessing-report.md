# OCEAVERA — Feature Selection, Engineering and Preprocessing

**Status:** provisional candidates for review; no species, target, feature set or model is approved.

Frozen source: `data\interim\pseudo_absence\presence_background_candidates.parquet` — 5,918 × 527, SHA-256 `60119f49cd9b852787bf55c72f6e806690ad8bbda51f4bf5769f29a6775d2c85`. The source remains unchanged.

Derived GeoParquet: `data\interim\model_preparation\ml_candidates.parquet` — **2,446 × 26**, 262,740 bytes, SHA-256 `f67130a87239cd7b23124d16b02130492238a548909b3121291cb97449dd691d`; GeoParquet 1.1.0, EPSG:4326, ZSTD.

## Population and repeats

The 2,157 eligible positive observations are paired with 2,157 existing background rows. Eligibility excludes 802 positive and 802 paired background rows. Deduplication retains 1,223 positives and 934 fewer repeated taxon/cell/period positives, plus their matched backgrounds, yielding 2,446 rows. These are records, not independent cells.

Exclusion reasons below are nonexclusive: a row with multiple eligibility reasons contributes to each reason count.

| Label | Exclusion reason | Rows |
|---:|---|---:|
| 0 | missing_core_environment | 353 |
| 0 | source_cell_centre_not_marine | 402 |
| 0 | unverified_species_rank | 442 |
| 1 | missing_core_environment | 353 |
| 1 | source_cell_centre_not_marine | 402 |
| 1 | unverified_species_rank | 442 |

| Label | Eligible distinct taxa | Excluded distinct taxa |
|---:|---:|---:|
| 0 | 448 | 290 |
| 1 | 448 | 290 |

## Spatial split

Raster-centre blocks are 0.5° wide; selected seed: 20261030. Cross-partition cell overlap: 0; block overlap: 0.

| Partition | Rows | Row share | Presence rows | Background rows | Positive taxa | Positive cells | Blocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 1,737 | 71.0% | 883 | 854 | 375 | 195 | 184 |
| validation | 334 | 13.7% | 147 | 187 | 78 | 44 | 40 |
| test | 375 | 15.3% | 193 | 182 | 119 | 21 | 40 |

## Feature configurations

All 382 source Bio-ORACLE features were screened on training rows only. All-null training features: 2. The source audit has 7 quarantined feature definitions and 14 feature-period entries; the associated values were confirmed null and were not admitted as predictors.

| Configuration | Numeric environmental predictors | Features |
|---|---:|---|
| core_six | 6 | `bio_oracle__thetao_mean__depthsurf, bio_oracle__so_mean__depthsurf, bio_oracle__o2_mean__depthsurf, bio_oracle__chl_mean__depthsurf, bio_oracle__ph_mean__depthsurf, bio_oracle__bathymetry_mean__benthic` |
| core_plus_engineered | 9 | `bio_oracle__thetao_mean__depthsurf, bio_oracle__so_mean__depthsurf, bio_oracle__o2_mean__depthsurf, bio_oracle__chl_mean__depthsurf, bio_oracle__ph_mean__depthsurf, bio_oracle__bathymetry_mean__benthic, eng_water_depth_m, eng_log1p_water_depth, eng_temperature_salinity_interaction` |
| domain_expanded | 13 | `bio_oracle__thetao_mean__depthsurf, bio_oracle__so_mean__depthsurf, bio_oracle__o2_mean__depthsurf, bio_oracle__chl_mean__depthsurf, bio_oracle__ph_mean__depthsurf, bio_oracle__bathymetry_mean__benthic, eng_water_depth_m, eng_log1p_water_depth, eng_temperature_salinity_interaction, bio_oracle__no3_mean__depthsurf, bio_oracle__po4_mean__depthsurf, bio_oracle__slope__benthic, bio_oracle__mlotst_mean__depthsurf` |

`target_taxon_key` is a separate categorical condition for the shared multi-species model. It is not included in numeric feature counts. Optional candidates were admitted using training coverage only.

## Candidate feature missingness and ranges

Counts describe derived candidate rows before imputation. Zero is a valid value; missing values remain missing.

| Predictor | Missing rows | Exact zeros | Minimum | Maximum |
|---|---:|---:|---:|---:|
| `bio_oracle__thetao_mean__depthsurf` | 0 | 0 | 27.967383973958672 | 29.602479963979434 |
| `bio_oracle__so_mean__depthsurf` | 0 | 0 | 32.696256080238925 | 34.80220441578142 |
| `bio_oracle__o2_mean__depthsurf` | 0 | 0 | 198.2143090620602 | 203.95800544693324 |
| `bio_oracle__chl_mean__depthsurf` | 0 | 0 | 0.10996111292601948 | 1.0237699765305524 |
| `bio_oracle__ph_mean__depthsurf` | 0 | 0 | 8.00804588394445 | 8.065124749592488 |
| `bio_oracle__bathymetry_mean__benthic` | 0 | 34 | -4422.1943359375 | 0.0 |
| `eng_water_depth_m` | 0 | 34 | -0.0 | 4422.1943359375 |
| `eng_log1p_water_depth` | 0 | 34 | -0.0 | 8.394617414487884 |
| `eng_temperature_salinity_interaction` | 0 | 0 | 940.9620043133402 | 1019.8100483272459 |
| `bio_oracle__no3_mean__depthsurf` | 0 | 0 | 0.0033032540781063277 | 1.08259739137853 |
| `bio_oracle__po4_mean__depthsurf` | 0 | 0 | 0.007373681766370072 | 0.19729499745520224 |
| `bio_oracle__slope__benthic` | 0 | 0 | 0.0015107116882988147 | 12.327468431857774 |
| `bio_oracle__mlotst_mean__depthsurf` | 0 | 0 | 6.843409327364079 | 24.844009804922777 |

## Engineering and preprocessing

- `eng_water_depth_m` = `max(0, -bathymetry)`; source nulls stay null and zero depth remains valid.
- `eng_log1p_water_depth` = `log1p(eng_water_depth_m)`.
- `eng_temperature_salinity_interaction` = temperature × salinity; exploratory interaction only.
- Six `ColumnTransformer` templates were serialized and reloaded without fitting: median imputation, optional `StandardScaler`, and `OneHotEncoder(handle_unknown='ignore')` for species.

## Limitations

- One-to-one pseudo-backgrounds are NOT confirmed biological absences.
- SSP245 2020 projection is used as an assumption for 2020–2026 occurrences.
- Global background sampling is biased toward deep offshore cells; interpret scores carefully.
- Source-cell repeat observations are reduced only in derived modelling candidates.
- Spatial blocks prevent shared-cell leakage but do not fully remove spatial autocorrelation.
- Background/positive pairing links may cross geographic blocks; pair source IDs are never predictors.
- Many rare taxa are not independently supported across all splits; review support CSV.
- Unseen validation/test taxon categories receive all-zero one-hot encoding; do not evaluate unseen taxa as established suitability models.
- One-hot species identity and all environment variables must be supplied consistently at inference.
- No imputers, scalers, encoders, selectors or models have been fitted. Fit training-only inside each validation fold.
- No final ecological feature or species selection and no source data mutation occurred.
