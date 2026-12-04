# OCEAVERA — Exploratory Data Analysis (Sections A–F)

**Status:** Descriptive EDA completed on the frozen candidate table. This is not a target, species, predictor or modelling approval.

## Input and population

- Source: `data/interim/pseudo_absence/presence_background_candidates.parquet` (11,442,909 bytes)
- SHA-256: `60119f49cd9b852787bf55c72f6e806690ad8bbda51f4bf5769f29a6775d2c85` (identical after execution)
- Shape/CRS/geometry: **5,918 × 527**, EPSG:4326, Point
- Environmental definitions: **382**; all were retained in the input.
- Preliminary species-level eligible subset: **4,314 rows** (2,157 positives, 2,157 sampled backgrounds).

A positive is a recorded OBIS occurrence. A background row is a sampled marine cell and is **not** a verified absence. Repeated records may share a grid cell.

## Period and class counts

| population | analysis_period | presence_background_label | rows |
| --- | --- | --- | --- |
| complete_population | 2000-2009 | 0 | 378 |
| complete_population | 2000-2009 | 1 | 378 |
| complete_population | 2010-2019 | 0 | 934 |
| complete_population | 2010-2019 | 1 | 934 |
| complete_population | 2020-2026 | 0 | 1647 |
| complete_population | 2020-2026 | 1 | 1647 |
| eligible_species_subset | 2000-2009 | 0 | 163 |
| eligible_species_subset | 2000-2009 | 1 | 163 |
| eligible_species_subset | 2010-2019 | 0 | 659 |
| eligible_species_subset | 2010-2019 | 1 | 659 |
| eligible_species_subset | 2020-2026 | 0 | 1335 |
| eligible_species_subset | 2020-2026 | 1 | 1335 |

## Taxa and environmental completeness

- Positive taxon keys: **628** (eligible-positive taxon keys: **448**).
- Distinct positive grid cells: **370**; distinct cell-periods: **496**.
- Repeated positive taxon/cell/period groups: **461**, covering **1,730** records (1,269 beyond one per group).
- Blank string values occur **123,838** times across 92 source/metadata columns; null and blank counts remain separate.
- Environmental fields fully populated in complete population: **0 / 382**; completely empty: **2**.
- Eligible subset fully populated features: **303 / 382**; infinities found: **0**.

### Taxonomic eligibility reasons

| presence_background_label | ml_eligibility_reason | rows |
| --- | --- | --- |
| 0 | missing_core_environment | 31 |
| 0 | preliminary_species_core_eligible | 2157 |
| 0 | source_cell_centre_not_marine | 80 |
| 0 | source_cell_centre_not_marine;missing_core_environment | 249 |
| 0 | unverified_species_rank | 363 |
| 0 | unverified_species_rank;missing_core_environment | 6 |
| 0 | unverified_species_rank;source_cell_centre_not_marine | 6 |
| 0 | unverified_species_rank;source_cell_centre_not_marine;missing_core_environment | 67 |
| 1 | missing_core_environment | 31 |
| 1 | preliminary_species_core_eligible | 2157 |
| 1 | source_cell_centre_not_marine | 80 |
| 1 | source_cell_centre_not_marine;missing_core_environment | 249 |
| 1 | unverified_species_rank | 363 |
| 1 | unverified_species_rank;missing_core_environment | 6 |
| 1 | unverified_species_rank;source_cell_centre_not_marine | 6 |
| 1 | unverified_species_rank;source_cell_centre_not_marine;missing_core_environment | 67 |

### Species with broad eligible cell support for review

| target_taxon_key | reported_name | eligible_source_records | eligible_distinct_cells | eligible_cell_periods | active_periods |
| --- | --- | --- | --- | --- | --- |
| AphiaID:343936 | Pelecanus philippensis | 209 | 62 | 84 | 2 |
| AphiaID:137206 | Chelonia mydas | 118 | 61 | 71 | 3 |
| AphiaID:220293 | Lepidochelys olivacea | 109 | 60 | 65 | 2 |
| AphiaID:137109 | Stenella longirostris | 116 | 29 | 38 | 3 |
| AphiaID:137207 | Eretmochelys imbricata | 35 | 18 | 19 | 3 |
| AphiaID:567792 | Onychoprion anaethetus | 96 | 16 | 18 | 2 |
| AphiaID:212606 | Sterna bergii | 72 | 15 | 18 | 2 |
| AphiaID:137135 | Chlidonias hybrida | 69 | 13 | 15 | 2 |
| AphiaID:137158 | Sterna bengalensis | 23 | 12 | 13 | 2 |
| AphiaID:159115 | Egretta garzetta | 17 | 10 | 10 | 3 |

These are candidates for group review, not an automatic focal-species choice. Some taxa and records may need ecological, taxonomic and observation-quality assessment.

### Taxon overview (first 15 by eligible record support)

| target_taxon_key | reported_name | original_records | distinct_occupied_cells | eligible_source_records | eligible_distinct_cells | active_periods |
| --- | --- | --- | --- | --- | --- | --- |
| AphiaID:343936 | Pelecanus philippensis | 239 | 74 | 209 | 62 | 2 |
| AphiaID:137206 | Chelonia mydas | 124 | 66 | 118 | 61 | 3 |
| AphiaID:137109 | Stenella longirostris | 119 | 32 | 116 | 29 | 3 |
| AphiaID:220293 | Lepidochelys olivacea | 112 | 63 | 109 | 60 | 2 |
| AphiaID:567792 | Onychoprion anaethetus | 98 | 17 | 96 | 16 | 2 |
| AphiaID:212606 | Sterna bergii | 80 | 17 | 72 | 15 | 2 |
| AphiaID:137135 | Chlidonias hybrida | 98 | 20 | 69 | 13 | 2 |
| AphiaID:137207 | Eretmochelys imbricata | 38 | 20 | 35 | 18 | 3 |
| AphiaID:137136 | Chlidonias leucopterus | 36 | 7 | 35 | 6 | 2 |
| AphiaID:137158 | Sterna bengalensis | 33 | 18 | 23 | 12 | 2 |
| AphiaID:254983 | Tursiops aduncus | 27 | 13 | 22 | 8 | 3 |
| AphiaID:137089 | Balaenoptera edeni | 22 | 9 | 22 | 9 | 2 |
| AphiaID:219628 | Acanthurus leucosternon | 22 | 7 | 22 | 7 | 3 |
| AphiaID:105795 | Carcharhinus melanopterus | 19 | 10 | 18 | 9 | 2 |
| AphiaID:159115 | Egretta garzetta | 36 | 16 | 17 | 10 | 3 |

## Core environment

Values below are descriptive; units follow source/catalogue conventions. In particular, the oxygen unit notation requires interpretation.

| population | label | feature | n | median | mean | q25 | q75 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| complete_population | 0 | bio_oracle__thetao_mean__depthsurf | 2959 | 29.047172153728464 | 28.995053170949408 | 28.87059886791082 | 29.169388909949262 |
| complete_population | 0 | bio_oracle__so_mean__depthsurf | 2959 | 34.11166675191258 | 33.98707864881837 | 33.534428872285545 | 34.400444870881586 |
| complete_population | 0 | bio_oracle__o2_mean__depthsurf | 2959 | 200.65144157338443 | 200.7507369791294 | 200.06419835409585 | 201.32876817238463 |
| complete_population | 0 | bio_oracle__chl_mean__depthsurf | 2959 | 0.1365838901062054 | 0.166963254326671 | 0.127204085655726 | 0.1609894465379136 |
| complete_population | 0 | bio_oracle__ph_mean__depthsurf | 2959 | 8.031181490158206 | 8.03515794823945 | 8.026739576651146 | 8.041836984801233 |
| complete_population | 0 | bio_oracle__bathymetry_mean__benthic | 2959 | -3771.5 | -3336.7240156887224 | -4144.708251953125 | -3284.1666259765625 |
| complete_population | 1 | bio_oracle__thetao_mean__depthsurf | 2606 | 28.79385128880389 | 28.79191193072052 | 28.550076756459557 | 29.09642427991436 |
| complete_population | 1 | bio_oracle__so_mean__depthsurf | 2606 | 33.85095631337939 | 33.71599756738546 | 33.663054900338615 | 33.92237097678505 |
| complete_population | 1 | bio_oracle__o2_mean__depthsurf | 2606 | 202.10693231077803 | 202.0313554435076 | 202.0486810213791 | 202.67960620834208 |
| complete_population | 1 | bio_oracle__chl_mean__depthsurf | 2606 | 0.2714920784065934 | 0.2555145775556838 | 0.2258971341552913 | 0.2894023813791626 |
| complete_population | 1 | bio_oracle__ph_mean__depthsurf | 2606 | 8.034917055100173 | 8.035643260043662 | 8.02684270287791 | 8.040702410412594 |
| complete_population | 1 | bio_oracle__bathymetry_mean__benthic | 2606 | -16.55555534362793 | -318.9873259221693 | -109.58333587646484 | -7.0 |
| eligible_species_subset | 0 | bio_oracle__thetao_mean__depthsurf | 2157 | 29.07820294348144 | 29.02132919411435 | 28.904026648157583 | 29.17921959868677 |
| eligible_species_subset | 0 | bio_oracle__so_mean__depthsurf | 2157 | 34.10377775058178 | 33.983802530534874 | 33.52856519056047 | 34.39727987736791 |
| eligible_species_subset | 0 | bio_oracle__o2_mean__depthsurf | 2157 | 200.5857903165348 | 200.6821514598931 | 200.0228710379372 | 201.26786254718036 |
| eligible_species_subset | 0 | bio_oracle__chl_mean__depthsurf | 2157 | 0.1360697590966474 | 0.1650983225161807 | 0.1266745597873473 | 0.1589999420199199 |
| eligible_species_subset | 0 | bio_oracle__ph_mean__depthsurf | 2157 | 8.030505556781954 | 8.033510460883445 | 8.026513411891854 | 8.040418642239738 |
| eligible_species_subset | 0 | bio_oracle__bathymetry_mean__benthic | 2157 | -3777.361083984375 | -3352.762481935382 | -4144.6943359375 | -3333.3056640625 |
| eligible_species_subset | 1 | bio_oracle__thetao_mean__depthsurf | 2157 | 28.79385128880389 | 28.794643668687392 | 28.550076756459557 | 29.099781714697528 |
| eligible_species_subset | 1 | bio_oracle__so_mean__depthsurf | 2157 | 33.852661141396474 | 33.73761692552126 | 33.75914396226242 | 33.88991831863579 |
| eligible_species_subset | 1 | bio_oracle__o2_mean__depthsurf | 2157 | 202.10693231077803 | 202.01068309915468 | 202.03796919293504 | 202.6196017548616 |
| eligible_species_subset | 1 | bio_oracle__chl_mean__depthsurf | 2157 | 0.2714920784065934 | 0.2586304115083303 | 0.2461040619611786 | 0.2894023813791626 |
| eligible_species_subset | 1 | bio_oracle__ph_mean__depthsurf | 2157 | 8.032190399841118 | 8.03396198340473 | 8.026826402294194 | 8.040660830071252 |
| eligible_species_subset | 1 | bio_oracle__bathymetry_mean__benthic | 2157 | -16.55555534362793 | -235.85951368912092 | -72.66666412353516 | -8.13888931274414 |

### Six-core complete rows

- Complete population: **5,565**
- Eligible subset: **4,314**
- Of full-population positives, **2,606 / 2,959** have all six core values; backgrounds: **2,959 / 2,959**.
- This asymmetry reflects the candidate construction's six-core completeness rule for sampled backgrounds and must be considered before interpreting class contrasts or choosing preprocessing.
- IQR flags are descriptive only; no values were removed. Median depth and nearshore contrasts require review as potential sampling-domain confounding.

## Correlation screening

- Distinct cell-period profiles: `{"complete_population": 3455, "eligible_species_subset": 2511}`
- Features with period-specific source quarantines in the accepted catalogue: **7**; affected feature-period definitions: **14**.
- High-correlation candidate pairs at |Spearman ρ| ≥ 0.95: **3,712 rows** across cohorts/periods.

### Highest-correlation candidate pairs

| population | period | feature_a | feature_b | spearman_rho | paired_valid_profiles |
| --- | --- | --- | --- | --- | --- |
| complete_population | 2010-2019 | bio_oracle__po4_max__depthsurf | bio_oracle__po4_range__depthsurf | 0.9999986492939212 | 1098 |
| eligible_species_subset | 2010-2019 | bio_oracle__po4_max__depthsurf | bio_oracle__po4_range__depthsurf | 0.999998329679016 | 799 |
| complete_population | 2010-2019 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.9999952408007295 | 1098 |
| eligible_species_subset | 2010-2019 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.999994024485494 | 799 |
| complete_population | 2000-2009 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.9999917489600816 | 446 |
| eligible_species_subset | 2000-2009 | bio_oracle__po4_max__depthsurf | bio_oracle__po4_range__depthsurf | 0.9999848375724952 | 185 |
| complete_population | 2000-2009 | bio_oracle__po4_max__depthsurf | bio_oracle__po4_range__depthsurf | 0.99998430949786 | 446 |
| eligible_species_subset | 2000-2009 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.999977256358743 | 185 |
| eligible_species_subset | 2020-2026 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.9999513333430486 | 1527 |
| complete_population | 2020-2026 | bio_oracle__no3_max__depthsurf | bio_oracle__no3_range__depthsurf | 0.9999500635157036 | 1851 |
| complete_population | 2010-2019 | bio_oracle__mlotst_max__depthsurf | bio_oracle__mlotst_range__depthsurf | 0.9997612264210952 | 1098 |
| eligible_species_subset | 2010-2019 | bio_oracle__mlotst_max__depthsurf | bio_oracle__mlotst_range__depthsurf | 0.9997568153515288 | 799 |

These are redundancy prompts, not causal relationships or feature-removal decisions. Repeated cells and period-specific environmental slices constrain interpretation.

### Feature-selection investigation candidates

1. Review highly correlated max/range and related summary-statistic pairs within each environmental family, period and raster-cell support.
2. Compare depth and coast-distance contrasts under a scientifically justified accessible marine domain before treating bathymetry or location as predictive signal.
3. Resolve or retain quarantine/missingness treatment for the affected feature-period definitions, and exclude IDs, provenance, target-construction and quality fields from predictor candidates unless a leakage-safe use is justified.

These steps identify what to investigate next; they do not remove or approve features.

## Spatial and sampling diagnostics

- Same-taxon, same-period background-to-nearest-recorded-point distance: median **323.72 km**, p90 **562.66 km** (n=2,959).
- Maximum observed source records in a taxon/cell/period: **36**.
- Coast-distance summaries use raster-cell centres and GSHHG 2.3.7 in a local projected CRS. They are descriptive nearshore/offshore diagnostics; the shoreline is from 2017 and not metre-accuracy current truth.

### Coastline-distance and bathymetry by class/period

| population | period | label | unique_cells | median_distance_to_coast_km | q25_distance_to_coast_km | q75_distance_to_coast_km | median_bathymetry_m |
| --- | --- | --- | --- | --- | --- | --- | --- |
| complete_population | 2000-2009 | 0 | 378 | 242.78921775588046 | 112.17371340458983 | 356.8955170625175 | -3799.90283203125 |
| complete_population | 2000-2009 | 1 | 71 | 50.09333635163801 | 12.894117616789273 | 146.6817543272046 | -2333.541748046875 |
| complete_population | 2010-2019 | 0 | 934 | 222.98011953358974 | 110.01542178784932 | 335.58052131178056 | -3771.3333740234375 |
| complete_population | 2010-2019 | 1 | 181 | 8.158101750339576 | 1.9994511044192464 | 30.01283902701388 | -65.23611259460449 |
| complete_population | 2020-2026 | 0 | 1647 | 223.33901519554448 | 111.28961701407877 | 331.56055460303025 | -3767.8056640625 |
| complete_population | 2020-2026 | 1 | 244 | 3.485945427190291 | 1.1246851847507604 | 10.348915666002021 | -27.805556297302246 |
| eligible_species_subset | 2000-2009 | 0 | 163 | 264.1881511361235 | 108.70952467467635 | 357.42721282278353 | -3828.333251953125 |
| eligible_species_subset | 2000-2009 | 1 | 22 | 79.43102677061802 | 7.1025653944560645 | 204.4427619270866 | -3534.638916015625 |
| eligible_species_subset | 2010-2019 | 0 | 659 | 227.04445100621913 | 114.70498285827011 | 338.3332826103069 | -3786.72216796875 |
| eligible_species_subset | 2010-2019 | 1 | 140 | 8.912292335536446 | 2.973380930264251 | 28.87007333982995 | -58.875 |
| eligible_species_subset | 2020-2026 | 0 | 1335 | 226.93157134982619 | 111.77819462662805 | 333.99293295229984 | -3767.8056640625 |
| eligible_species_subset | 2020-2026 | 1 | 192 | 5.74388868996167 | 1.7407892721723373 | 11.099543847098094 | -26.06944465637207 |

## Source quarantines and interpretation limits

- The accepted feature catalogue records **7 feature definitions** with quarantined period(s); **14 feature-period definitions** are affected. All **382** columns remain present, including quarantined definitions.
- 2020–2026 environmental assignment uses SSP245 2020 projected data; it is not an annual measurement.
- A 1:1 sample class ratio does not represent prevalence. Environmental separation does not establish biological absence or causal habitat preference.
- Do not treat repeated occurrence records as independent cells, interpret maps as suitability, or include identifiers/lineage/quality fields as predictors without leakage review.

## Evidence artefacts

- **16 CSV tables**: [`reports/eda/tables/`](../../reports/eda/tables/)
- **8 figures**: [`reports/eda/figures/`](../../reports/eda/figures/)
- Machine-readable summary: [`2026-10-16-eda-summary.json`](2026-10-16-eda-summary.json)
- Insight log: [`2026-10-16-eda-insight-log.md`](2026-10-16-eda-insight-log.md)

## Next evidence gate

Review candidate species using independent occupied-cell support, agree an accessible marine background domain and a cell-grouped spatial validation design, then justify any feature handling within training folds. No species was selected automatically. No splitting, imputation, scaling, feature deletion or model training occurred.
