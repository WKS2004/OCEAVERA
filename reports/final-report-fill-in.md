# Final report fill-in sheet

This sheet gives the value or wording to paste for every `[PENDING ...]` placeholder in the final-report draft dated 12 October 2026, and every number that changed when the pipeline was regenerated from a fresh OBIS download on 4 December 2026. The report document is kept outside this repository. Section and table numbers below are those of the draft.

Scope and rules for pasting:

- Every figure comes from a file in this repository (named in each row). Nothing is estimated. Items that the repository cannot settle are marked **HUMAN TO CONFIRM**.
- Say **relative suitability**, never "occurrence probability". Label 0 is a **sampled background** row, not an absence. The 1:1 ratio is a construction choice.
- Test results are single-use: the test partition was scored once, after the model, feature set and threshold were fixed on validation.
- Registration numbers stay out of this sheet. Only the report's own title page and Table 11.1 carry them.
- The repository link is a placeholder: **HUMAN TO CONFIRM** the final URL.

Primary sources: [`outputs/model_evaluation/`](../outputs/model_evaluation/) (`validation_metrics.csv`, `test_metrics.csv`, `sensitivity_nearshore_metrics.csv`, `test_errors_by_group.csv`, `permutation_importance_validation.csv`, `suitability_predictions.csv`, `run_metadata.json`), the [feature-preprocessing summary](../docs/records/2026-10-16-feature-preprocessing-summary.json), the [presence/background construction report](../docs/records/2026-10-16-full-population-presence-background-construction.json), the [spatial-grid report](../docs/records/2026-10-16-spatial-grid-report.json), the [temporal-filter report](../docs/records/2026-10-16-temporal-filter-report.json), the [EDA summary](../docs/records/2026-10-16-eda-summary.json) and [EDA report](../docs/records/2026-10-16-eda-report.md), the OBIS cleaning summary written by Script 4 (a local, untracked file at `data/interim/obis/cleaning/cleaning_summary.json`), and the [regeneration count guards](../docs/records/2026-12-04-regeneration-count-guards.md). Model decisions: [D-059](../docs/records/2026-12-04-decision-evaluation-design.md) and [D-060](../docs/records/2026-12-04-decision-selected-model.md); see also the [model comparison](../docs/records/2026-12-04-model-comparison.md).

## 1. Headline facts to keep consistent

- Selected model: **Logistic Regression** on the **`domain_expanded`** feature set (13 numeric predictors plus the taxon key as a categorical condition), regularisation C = 0.1, decision threshold 0.7485 fixed on validation.
- XGBoost was **not used** (dropped before the real run). The fifth candidate is an **SVM with an RBF kernel**.
- Modelling table: **2,446 rows x 26 columns** (1,223 presence, 1,223 sampled background). Partitions: train **1,737**, validation **334**, test **375**.
- Selection rule (D-059): highest validation PR-AUC, then ROC-AUC; the dummy baseline is excluded from selection.
- The group's agreement on the target, domain, features, evaluation design and selected model is a **report by the user** (D-060), not independent evidence.

## 2. Old figure -> new figure -> source file

The draft used the 8 October 2026 snapshot (23,934 raw OBIS records). The regenerated snapshot of 4 December 2026 has 34,173. Replace every old figure below.

| Draft location | Old figure | New figure | Source file |
| --- | --- | --- | --- |
| Abstract; 3.1; Table 3.1; Table B.1 (D-009); Conclusion; Figure 4.1 | 23,934 raw OBIS records | **34,173** | `data/raw/obis/csv/area-230-*.manifest.json` (`records`); [guards record](../docs/records/2026-12-04-regeneration-count-guards.md) |
| 3.1 retrieval date; Reference [2] access date | 8 October 2026 (Oct. 8, 2026) | **4 December 2026** (download run began 08:02 UTC) | OBIS JSON run manifest (`started_at_utc`) |
| 3.1 pages / size | 24 pages (43.3 MB of JSON) | **35 pages** (34,173 records at 1,000 per page); response body **62,558,874 bytes (62.6 MB)** | OBIS JSON run manifest (`response_body_bytes`). 35 pages follows from 34,173 records at 1,000 per page; the MB convention (decimal, 62.6 MB) is stated in the cell |
| 3.1 columns in CSV | 230-column CSV | **232-column CSV** | OBIS cleaning summary (`columns.source_count`) |
| 3.1 coordinate range | 2.93 to 11.32 N; 77.13 to 85.06 E | unchanged: **2.93 to 11.32 N; 77.13 to 85.06 E** | raw CSV (min/max of `decimalLatitude`, `decimalLongitude`) |
| 3.1 flagged records | 563 dropped, 50 absence, 6 both, 607 flagged, 23,327 not flagged | **562** dropped, **50** absence, **6** both, **606** flagged, **33,567** not flagged | raw CSV flags. **HUMAN TO CONFIRM**: the OBIS area page count on the day (the draft's 23,327 matched the unflagged count; the live page was not re-read) |
| 3.1 "retained all 607" | 607 | **606** | as above |
| 3.2, Table 3.1, Figure 2.1 (Bio-ORACLE) | 356 products, 4.02 GB, 2,392 variable instances, 139 variables | unchanged: **356 products**, re-downloaded and verified; **4,017,532,960 bytes (4.02 GB decimal)** across 356 NetCDF files in `data/raw/bio_oracle/` (summed locally). The 2,392 variable instances and 139 variables are unchanged catalogue figures from the [catalogue record](../docs/records/2026-10-09-decision-bio-oracle-catalog-intake.md); the intake was not re-counted by variable |
| 4.1; Table 3.1 cleaned OBIS | 23,371 rows x 112 columns; 230 -> 112 columns (118 removed) | **33,611 rows x 112 columns**; **232 -> 112 columns (120 removed)** | OBIS cleaning summary (`outputs.cleaned_csv`, `columns`) |
| 4.1 dropped rows | 563 | **562** (all by `dropped = true`; 0 exact duplicates, 0 invalid coordinates) | cleaning summary (`rows.exclusion_counts`) |
| 4.1 repeated occurrenceID | 58 repeated values | **4,962 repeated-ID occurrences beyond the unique count**: of 33,611 rows, 3,071 have a blank occurrenceID and 30,540 a nonblank one, of which 25,578 are distinct (30,540 − 25,578 = 4,962; same definition as the draft's 58, recomputed from `occurrences_cleaned.csv`). The summary field `repeated_occurrenceID_output_groups_total_extra = [4962, 9924, 4962]` reports the same 4,962 extra occurrences (9,924 rows involved) | cleaning summary (`duplicate_diagnostics`) |
| 4.2 Bio-ORACLE validation | 7 feature definitions, 14 feature-period combinations, `tas_range` and `clt_sd` all null | unchanged: **7 / 14**; the two all-null training columns are `clt_sd` and `tas_range` | feature-preprocessing summary (`source_quarantine_audit`, `training_feature_screen`) |
| Table 3.1 integrated (full) | 23,371 x 513 | **33,611 x 513** | `data/interim/integrated/full/integrated_observations.parquet` (read-only metadata) |
| Table 3.1 temporal / marine / grid | 9,681 / 2,353 / 2,353 rows | **19,881 / 2,959 / 2,959 rows** | [temporal report](../docs/records/2026-10-16-temporal-filter-report.json); [grid report](../docs/records/2026-10-16-spatial-grid-report.json) (`retained_policy_b_water_centre_candidates`) |
| Table 3.1; 5.1 presence/background | 4,706 x 527 (9.4 MB) | **5,918 x 527 (11.4 MB; 11,442,909 bytes)** | construction report (`output`) |
| Table 3.1; 7.1; Appendix A modelling table | 2,308 x 26 (0.25 MB) | **2,446 x 26 (0.26 MB; 262,740 bytes)** | feature-preprocessing summary (`output`) |
| Abstract; 4.3 temporal filter | 9,681 records in 2000-2026 | **19,881** | temporal report (`retained_rows`) |
| Table 4.1 rows | 2000-2009: 651; 2010-2019: 2,564; 2020-2026: 6,466; before 2000: 10,386; missing/invalid date: 3,282; ambiguous: 22; total 9,681 of 23,371 | **805; 7,012; 12,064; 10,425; 3,283; 22; total 19,881 of 33,611** | temporal report (`counts_by_analysis_period`, `counts_by_reason`) |
| 4.4 inside GSHHG water polygon | 2,815 | **3,655** | grid report (`counts.inside_marine_polygon`) |
| 4.4 flagged ON_LAND or MARINE_UNSURE | 6,424 | **15,789** (15,788 ON_LAND, 41 MARINE_UNSURE, 40 with both flags) | grid report (`counts`) |
| Abstract; 4.4 Policy B retained | 2,353 (376 / 596 / 1,381) | **2,959 (378 / 934 / 1,647)** | grid report; construction report (`source.period_row_counts`) |
| Abstract; 4.4 occupied grid cells | 362 | **370** | construction report (`source.distinct_occupied_grid_cells`) |
| 4.4 stricter-policy count | 1,299 | **1,869** = 1,275 water-centre records whose known footprint lies wholly in water + 594 with unknown uncertainty (the same rule that gave 709 + 590 = 1,299 in the draft; counts from the script 9 run output and the [spatial-grid report](../docs/records/2026-10-16-spatial-grid-report.json)). The `*-strict-policy.json` files remain historical and were not regenerated | [strict-policy grid report](../docs/records/2026-10-16-spatial-grid-report-strict-policy.json) |
| 4.4 coverage | 2,082 with at least one environmental value; 1,389 complete | **2,606** with at least one value; **1,682** complete, **924** partial, **353** none (`environmental_coverage_status`) | `data/interim/integrated/gridded/grid_observations.parquet` (read-only count) |
| 4.4 original-field checks | 2,617,552 values matched | **3,764,432 values** (33,611 rows × 112 original fields), each compared with the cleaned CSV in the GeoParquet read-back of Script 8 (`Verified original OBIS fields: 112/112`). The separate independent environmental verification record was not re-run; do not quote it for the new snapshot | [independent verification](../docs/records/2026-10-16-independent-environmental-verification.json) |
| Abstract; 5.1; Table 5.1 | 4,706 rows; 2,353 / 2,353 | **5,918 rows; 2,959 / 2,959** | construction report (`output.class_counts`) |
| 5.2 bullets | 2,353 observations; 362 cells | **2,959 observations; 370 cells** | construction report (`sampling.protected_occupied_cells`) |
| Table 5.1 candidate pool | 24,175 / 23,799 / 23,203 | **24,168 / 23,790 / 22,856** (2000s / 2010s / 2020s) | construction report (`sampling.per_period`) |
| Table 5.1 taxa | 614 valid AphiaIDs (501 at species rank) | **628 (508 at species rank)** | construction report (`source.taxonomic_summary`) |
| Table 5.1; 7.1 eligible positives | 1,729 (624 ineligible) | **2,157 (802 ineligible)** | construction report (`species_level_eligibility`) |
| Table 5.1; 5.3 verification | 898,846 background positions, 0 mismatches | **1,130,338 positions, 0 mismatches** | construction report (`source_environment_verification`) |
| Table 6.1 | 376 / 596 / 1,381 per class | **378 / 934 / 1,647 per class** | EDA report ("Period and class counts") |
| 6.1 | 614 taxon keys; 362 cells; 331 repeated groups covering 1,107 records; largest group 36 | **628; 370; 461 groups covering 1,730 records; largest group 36** | EDA summary (`sections.B`, `sections.C`) |
| Table 6.2 (eligible records / distinct cells / periods) | Chelonia 110/61/2 ... | **Pelecanus philippensis 209 / 62 / 2; Chelonia mydas 118 / 61 / 3; Lepidochelys olivacea 109 / 60 / 2; Stenella longirostris 116 / 29 / 3; Eretmochelys imbricata 35 / 18 / 3** | [EDA report](../docs/records/2026-10-16-eda-report.md) ("Species with broad eligible cell support"). The draft's old rows had the periods column mis-aligned; check the layout |
| 6.1 "no taxon has more than 61" | 61 | **62** | same table |
| 6.2 | 303 of 382 fully populated; 2 empty; 99,424 blank strings over 92 columns | **303 of 382; 2 empty; 123,838 blank strings over 92 columns** | EDA summary (`sections.B`) |
| Table 6.3 heading | eligible subset, n = 1,729 per class | **n = 2,157 per class** | EDA report |
| Table 6.3 values (background / presence) | temp 29.09 / 28.84; salinity 34.13 / 33.85; oxygen 200.54 / 202.07; chlorophyll 0.136 / 0.271; pH 8.030 / 8.030; bathymetry -3,772 / -14.5 | **temp 29.08 / 28.79; salinity 34.10 / 33.85; oxygen 200.59 / 202.11; chlorophyll 0.136 / 0.271; pH 8.031 / 8.032; bathymetry -3,777 / -16.6** | EDA report ("Core environment", eligible subset, medians) |
| 6.3 depth sentence | median -15 m vs -3,772 m | **-16.6 m vs -3,777 m** | same |
| 6.4 distance to coast | 5.8 km (2020-2026), 8.4 km (2010-2019) vs about 226 km | **5.7 km (2020-2026), 8.9 km (2010-2019) vs about 227 km** (eligible subset medians) | EDA report ("Coastline-distance and bathymetry") |
| 6.4 background to nearest same-taxon record | 334 km | **323.7 km** (median, same-taxon same-period, complete population) | EDA report ("Spatial and sampling diagnostics") |
| 6.5 high-correlation pairs | 3,602 | **3,712** (po4_max / po4_range still the top pair, rho about 0.99999) | EDA report ("Correlation screening") |
| 7.1 | 1,729 eligible; 575 removed; 2,308 rows (1,154 + 1,154); 441 taxa | **2,157 eligible; 934 removed; 2,446 rows (1,223 + 1,223); 448 taxa** | feature-preprocessing summary (`population`, `taxon_support`) |
| Table 7.1 (per class) | 344 / 324 / 271 | **442 (unverified species rank) / 402 (source cell not marine) / 353 (missing core environment)** | feature-preprocessing summary |
| 7.2 | feature set, four optional layers admitted, silicate/SiO4/PP unavailable | unchanged | feature-preprocessing summary (`feature_screening`) |
| 7.3 split seed | 20261026 | **20261030** (the split search used 30 candidate seeds; the model seed in Script 13 stays 20261026) | feature-preprocessing summary (`spatial_split.selected_seed`) |
| Table 7.3 | see old table | see table below | feature-preprocessing summary (`spatial_split.split_sizes`) |
| 7.3 limits | 103 positives / 90 taxa unseen; 10 taxa in all three partitions; 547 of 1,154 pairs cross partitions | **81 validation/test positives from 73 taxa unseen in training; 13 taxa in all three partitions; 562 of 1,223 pairs cross partitions** | feature-preprocessing summary (`spatial_split`, `taxon_support`) |
| 8.1 | 2,308-row table | **2,446-row table** | as above |
| 10.2 limitations | 90 validation/test taxa unseen in training | **73** | as above |
| Conclusion | 23,934 raw records; 2,308-row table | **34,173 raw records; 2,446-row table** | as above |
| Appendix A | 2,308 x 26; 4,706 x 527 | **2,446 x 26; 5,918 x 527** | as above |
| Appendix B (D-0xx outcomes) | "Implemented; 23,934 records", "356 products", "2,353 marine candidates", "4,706 rows", "2,308 rows", "D-001 to D-058" | **34,173 records; 356 products; 2,959 marine candidates; 5,918 rows; 2,446 rows; D-001 to D-060** | [decision register](../docs/project/decision-register.md) |
| 2.2 environment | Python 3.14.8 | **Python 3.14.10** (run on Windows with the `OCEAVERA` environment; other pins unchanged: NumPy 2.5.4, pandas 3.0.6, scikit-learn 1.9.1) | `run_metadata.json` (`versions`). **HUMAN TO CONFIRM** the 3.14.8 baseline statement should be updated rather than kept |

Table 7.3 (new):

| Partition | Rows | Presence | Background | Positive taxa | Positive cells | Blocks |
| --- | --- | --- | --- | --- | --- | --- |
| Train | 1,737 | 883 | 854 | 375 | 195 | 184 |
| Validation | 334 | 147 | 187 | 78 | 44 | 40 |
| Test | 375 | 193 | 182 | 119 | 21 | 40 |

Figures to regenerate or replace (they show old numbers): Figure 4.1 (record counts through the stages: 34,173 -> 33,611 -> 19,881 -> 2,959 -> 5,918 -> 2,446), Figures 6.1 to 6.4 (from `reports/eda/figures/`, regenerated), and Figure 2.1 (see item 5).

## 3. PENDING placeholders

### 3.1 Abstract (page iii)

Replace "The report sets out the baseline-plus-alternatives comparison and spatial evaluation design. [PENDING ...]" with:

> The report sets out the baseline-plus-alternatives comparison and spatial evaluation design. Four model families were compared with a dummy baseline on three feature configurations, with model and feature set chosen on a spatially separated validation partition. The selected model, a logistic regression on the 13-predictor `domain_expanded` set, reached a held-out test ROC-AUC of 0.986 and PR-AUC of 0.990 (precision 1.00, recall 0.96, F1 0.98 at a threshold fixed on validation). A logistic regression on depth alone reached ROC-AUC 0.971 and PR-AUC 0.982, so most of the separation between observations and sampled background comes from depth, and the gain from the full model is small, with wide uncertainty (block-bootstrap 95% interval for test ROC-AUC 0.61 to 1.00). Scores are relative habitat suitability for presence versus sampled background, not occurrence probabilities.

Then fix the earlier sentences with the numbers in section 2 (34,173 retained as 33,611; 19,881 in 2000-2026; 2,959 records in 370 occupied cells; 5,918-row dataset; 2,446 rows; training 1,737, validation 334, test 375).

### 3.2 Section 8.2 (model list)

Replace "[PENDING: confirm the final list of models against the final notebook]" with:

> The final list was confirmed against the evaluation run: a dummy baseline, Logistic Regression, Random Forest, Gradient Boosting and a support-vector machine with an RBF kernel. XGBoost was not used; the fifth candidate is the SVM.

Table 8.1: rename the last row to "SVM (RBF) | Alternative 4 | Margin-based non-linear learner as a further contrast | Scaled templates" and drop "XGBoost or" and "(optional)". Appendix B: change "XGBoost/SVM" to "SVM (RBF); XGBoost not used", and refer to D-059 and D-060 for the evaluation design and the selected model.

### 3.3 Section 8.4 and Table 8.2 (validation, 15 rows)

Replace "[PENDING: fill from the final notebook outputs; do not estimate]" with: "Table 8.2 reports validation metrics of every model on each feature configuration. Precision, recall and F1 use a threshold chosen on validation. The last column is the mean and standard deviation of PR-AUC over five spatial-block folds inside the training partition." Rename the last row group from "XGBoost / SVM" to "SVM (RBF)". Source: [`validation_metrics.csv`](../outputs/model_evaluation/validation_metrics.csv) (334 validation rows: 147 presence, 187 sampled background).

| Model | Feature set | ROC-AUC | PR-AUC | Precision | Recall | F1 | CV PR-AUC (train blocks, mean ± SD) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dummy baseline | core_six | 0.500 | 0.440 | 0.440 | 1.000 | 0.611 | n/a |
| Logistic Regression | core_six | 0.948 | 0.915 | 0.857 | 0.939 | 0.896 | 0.886 ± 0.100 |
| Random Forest | core_six | 0.969 | 0.953 | 0.921 | 0.946 | 0.933 | 0.955 ± 0.037 |
| Gradient Boosting | core_six | 0.968 | 0.959 | 0.892 | 0.959 | 0.925 | 0.969 ± 0.024 |
| SVM (RBF) | core_six | 0.970 | 0.949 | 0.932 | 0.939 | 0.936 | 0.953 ± 0.031 |
| Dummy baseline | core_plus_engineered | 0.500 | 0.440 | 0.440 | 1.000 | 0.611 | n/a |
| Logistic Regression | core_plus_engineered | 0.951 | 0.941 | 0.852 | 0.939 | 0.893 | 0.931 ± 0.069 |
| Random Forest | core_plus_engineered | 0.971 | 0.956 | 0.919 | 0.932 | 0.926 | 0.963 ± 0.028 |
| Gradient Boosting | core_plus_engineered | 0.974 | 0.965 | 0.898 | 0.959 | 0.928 | 0.969 ± 0.026 |
| SVM (RBF) | core_plus_engineered | 0.970 | 0.949 | 0.939 | 0.939 | 0.939 | 0.965 ± 0.022 |
| Dummy baseline | domain_expanded | 0.500 | 0.440 | 0.440 | 1.000 | 0.611 | n/a |
| Logistic Regression | domain_expanded | 0.972 | 0.969 | 0.944 | 0.918 | 0.931 | 0.925 ± 0.073 |
| Random Forest | domain_expanded | 0.979 | 0.966 | 0.971 | 0.918 | 0.944 | 0.954 ± 0.043 |
| Gradient Boosting | domain_expanded | 0.970 | 0.966 | 0.887 | 0.959 | 0.922 | 0.941 ± 0.060 |
| SVM (RBF) | domain_expanded | 0.972 | 0.964 | 0.939 | 0.946 | 0.942 | 0.962 ± 0.031 |

### 3.4 Section 8.5 (discussion, 2-3 paragraphs)

Replace the placeholder with:

> All four model families clearly beat the dummy baseline (validation ROC-AUC 0.5, PR-AUC 0.440, which equals the validation presence share) on every feature set. With the six core predictors the families differ by up to about 0.04 in PR-AUC (logistic regression 0.915; Random Forest 0.953; Gradient Boosting 0.959; SVM 0.949). Adding the engineered depth terms and then the four optional layers (`domain_expanded`) helped most for the linear model (PR-AUC 0.915, 0.941, 0.969) and little for the others (Random Forest 0.953, 0.956, 0.966; Gradient Boosting 0.959, 0.965, 0.966; SVM 0.949, 0.949, 0.964). On `domain_expanded` the four families are within 0.007 PR-AUC of each other (0.964 to 0.969) and within 0.02 of each other in ROC-AUC (0.970 to 0.979), a gap smaller than the spatial-fold variability, so the ranking among them is not decisive.
>
> Logistic Regression on `domain_expanded` had the highest validation PR-AUC (0.969) and was selected by the rule fixed in advance (PR-AUC, then ROC-AUC; D-059). Random Forest on the same set had the highest validation ROC-AUC (0.979) and precision (0.971) but a slightly lower PR-AUC (0.966). Variability across spatial-block folds inside the training partition was substantial: the cross-validated PR-AUC of the selected model was 0.925 with a standard deviation of 0.073 over five block folds, against 0.954 +/- 0.043 for Random Forest and 0.962 +/- 0.031 for the SVM on the same set. The choice of the linear model therefore rests on one validation partition (147 presence rows) and should be read as a reasonable, interpretable choice rather than proof that it is the best learner. The group agreed this choice (reported by the user; D-060).
>
> The depth-only reference described in Chapter 9 reached test ROC-AUC 0.971 and PR-AUC 0.982, against 0.986 and 0.990 for the selected model, so the extra environmental predictors add a small margin over depth alone; the paired block-bootstrap interval for the PR-AUC difference (0.0006 to 0.069) only just excludes zero. XGBoost was not used.

Sources: [`validation_metrics.csv`](../outputs/model_evaluation/validation_metrics.csv), [`test_metrics.csv`](../outputs/model_evaluation/test_metrics.csv), `run_metadata.json` (`test_uncertainty`). The depth-only reference is only scored on the test partition, so do not quote a validation figure for it.

### 3.5 Section 9.3 (shortcut risk) and Section 9.4 (held-out test)

Update 9.3 from "planned checks" to completed ones, and replace the 9.4 placeholder. The nearshore sensitivity result must be reported even though it is thin.

> **Shortcut-check outcome.** (i) The depth-only reference (logistic regression on water depth and its log) scored test ROC-AUC 0.971 and PR-AUC 0.982, close to the selected model (0.986 and 0.990), so most of the separation is a depth effect. (ii) In the nearshore repeat, background rows deeper than 200 m were removed (all presence rows kept) and the models were refitted. The selected model reached test ROC-AUC 0.993 and the depth-only reference 0.828. Only 10 test background rows remained against 193 presence rows (train 57 against 883; validation 18 against 147), so this check is very weak: its PR-AUC values (0.9996 and 0.991) are inflated by a presence share of 95% and must not be compared with Table 9.1, and the ROC-AUC rests on 10 background rows. It shows the selected model still ranks nearshore backgrounds below presences more clearly than depth alone does, but it cannot settle whether habitat or sampling location drives the result. (iii) Test errors by group (all precision 1.00): recall was 0.57 for 2000-2009 (19 rows, 7 presences), 0.96 for 2010-2019 (153 rows) and 0.99 for 2020-2026 (203 rows); for taxa seen in training recall was 0.96 (353 rows) and for taxa unseen in training 1.00 (22 rows, 13 presences).

> **Held-out test results (Table 9.1).** Scores were computed once on the 375 test rows (193 presence, 182 sampled background) with the threshold 0.7485 fixed on validation. At that threshold the confusion matrix is 182 true background, 0 false presence, 8 missed presence and 185 true presence (Figure: `test_confusion_matrix.png`). The 95% spatial-block bootstrap intervals (500 resamples of the test blocks) are wide: ROC-AUC 0.613 to 0.998 and PR-AUC 0.042 to 0.9995, because the test partition has only 40 blocks and 21 distinct presence cells. Spatial-fold variability inside training is given in section 3.4.

Table 9.1 (rows in the draft's order; the "Brier" column is optional):

| Model | Feature set | ROC-AUC | PR-AUC | Precision | Recall | F1 | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic Regression (selected) | domain_expanded | 0.986 | 0.990 | 1.000 | 0.959 | 0.979 | 0.040 |
| Depth-only reference (logistic regression) | depth only (bathymetry-derived depth) | 0.971 | 0.982 | 0.873 | 0.959 | 0.914 | 0.071 |
| Dummy baseline | -- | 0.500 | 0.515 | 0.515 | 1.000 | 0.680 | 0.250 |
Sources: [`test_metrics.csv`](../outputs/model_evaluation/test_metrics.csv), [`sensitivity_nearshore_metrics.csv`](../outputs/model_evaluation/sensitivity_nearshore_metrics.csv), [`test_errors_by_group.csv`](../outputs/model_evaluation/test_errors_by_group.csv), `run_metadata.json`, figures `test_confusion_matrix.png`, `test_roc_pr.png`. The draft's Table 9.1 shows a blank second row under "depth-only reference"; delete it. The confusion-matrix figure is for the selected model only. Brier scores describe the constructed labels, not occurrence probability.

### 3.6 Section 9.5 (interpretation)

Replace the placeholder with:

> Permutation importance on the validation partition (mean drop in PR-AUC over 20 shuffles) ranks log water depth first (0.058), then seabed slope (0.057) and mixed-layer depth (0.026); nitrate (0.010), oxygen (0.005), bathymetry (0.005) and water depth (0.005) follow, and the remaining predictors and the taxon key contribute 0.002 or less. Depth-related columns are strongly correlated, so permuting one understates the joint effect of depth. The direction of the depth association agrees with the exploratory comparison (presence rows lie in much shallower cells: median -16.6 m against -3,777 m for background rows in the eligible subset). Signs from refitting the selected model (Logistic Regression, C = 0.1, `domain_expanded`) on the training partition, standardised coefficients: seabed slope **+0.83** (steeper seabed, higher relative suitability) and mixed-layer depth **−1.03** (deeper mixed layer, lower relative suitability); log water depth is −1.34. These are associations after standardisation with correlated depth terms, not ecological causes. No partial-dependence plot was produced, so remove "partial-dependence plots" from the sentence or generate them first.

Source: [`permutation_importance_validation.csv`](../outputs/model_evaluation/permutation_importance_validation.csv), figure `permutation_importance.png`. Keep the closing sentence about relative suitability inside the sampled nearshore domain and taxa represented in training.

### 3.7 Section 9.6 (suitability output)

Replace the placeholder with:

> Figure 9.1 maps the relative-suitability score of the selected model for the held-out rows only (334 validation rows and 375 test rows; no training rows), by raster-cell centre, with presence and sampled-background rows marked separately. The score is the model's output between 0 and 1 and is read only as a **relative suitability** ordering for presence versus sampled background in the sampled nearshore domain; it is not an occurrence probability, because label 0 is a sampled background and not an absence, and the 1:1 class ratio is a construction choice. On the test rows the mean score was 0.92 for presence rows and 0.12 for background rows. Scores are uncertain: the 95% interval for test ROC-AUC runs from 0.61 to 1.00, taxa unseen in training receive no taxon-specific information, and most of the contrast follows depth. The table of scores is `suitability_predictions.csv`.

Sources: [`suitability_predictions.csv`](../outputs/model_evaluation/suitability_predictions.csv) (columns `sample_id`, `split`, `analysis_period`, `target_taxon_key`, cell-centre coordinates, `label`, `relative_suitability`), [`suitability_map.png`](../outputs/model_evaluation/suitability_map.png), `run_metadata.json` (`suitability_output`). The sentence "a static dashboard prototype ... runs on mock data" is correct for this branch (the dashboard has not been connected to this table). **HUMAN TO CONFIRM** its status at submission and update the sentence if the dashboard is connected.

### 3.8 Section 12 (conclusion sentence)

Replace the placeholder with:

> On the regenerated data, a logistic regression on 13 environmental predictors with a taxon condition ranked held-out presence rows above sampled background rows with test ROC-AUC 0.986 and PR-AUC 0.990 (intervals 0.61 to 1.00 and 0.04 to 1.00), but a depth-only model scored almost as well (0.971 and 0.982), so the result shows that observations sit in different depth and coastal conditions from the sampled background, not that habitat preference is established.

Also change "23,934 raw OBIS records ... 2,308 rows" to "34,173 raw OBIS records ... 2,446 rows" and keep the closing sentence about relative habitat-suitability screening.

### 3.9 Appendix C (script and notebook names, repository URL)

- Table C.1 last row: **Script** `modeling/13_train_and_evaluate_models.py`; **Notebook** `09_pipeline_final_modelling_and_report.ipynb` (`notebooks/branch_work/09_pipeline_final_modelling_and_report.ipynb`; executed offline, outputs retained).
- "Scripts ... take no arguments" is no longer true for Script 13: it accepts `--input`, `--out` and `--strict`; the others are run without flags. Reword to "numbered in execution order; Script 13 takes optional paths".
- Runtime line: "Python 3.14.10" (see section 2, row 2.2). Tests: `python -m unittest discover -s tests` ran **105 tests: OK** on the completed branch (see the [guards record](../docs/records/2026-12-04-regeneration-count-guards.md)).
- Repository link: `https://github.com/WKS2004/OCEAVERA` (branch `claude/final-modelling-completion-plan`; use the `dev` or `main` address once merged). The repository is not named in this sheet because the remote address is not recorded in the repository documents.

## 4. Figure 2.1 (boxes 8 and 9)

Boxes 8 ("Modelling & comparison") and 9 ("Evaluation & output") are drawn as "results to be inserted". Restyle them as **evidence present in the project repository** (same style as boxes 1 to 7), and update the box-5 caption if it quotes counts. The legend entry "Results to be inserted from the final notebook outputs" can then be removed. Box 8 text: "Baseline + alternatives under one spatial protocol; Logistic Regression selected". Box 9 text: "Held-out metrics, importance, suitability output".

## 5. Corrections to the draft

### 5.1 AI Use Declaration (page ii)

The draft names ChatGPT, DeepSeek, OpenAI Codex desktop and Claude (for drafting the report). It does not name Claude for the modelling-stage engineering. State only what is true: append the following (**HUMAN TO CONFIRM** that every member agrees with the wording and that the model names match what each session displayed):

> During the final modelling stage, Claude Code (Anthropic) was also used. Two Claude models, Claude Opus 5.5 and Claude Sonnet 5.5, assisted with the engineering of the model training and evaluation script (`src/modeling/13_train_and_evaluate_models.py`), its unit tests, the regeneration of pipeline stages 08 to 13 from a fresh OBIS download, a Windows date-parsing fix and the regeneration-safe row-count guards in the data-preparation scripts, the evidence records and decision records for the model comparison, the branch notebook, and this fill-in of the report's results. The group reviewed this work and made the decisions on target, domain, features, evaluation design and the selected model; the group did not accept AI output automatically, and each AI-assisted task is recorded in the contributor's log under `docs/ai-contribution/`.

Do not write "reviewed line by line" or any claim of review beyond what the group actually did. The user reported the group's agreement on the design and the selected model in the working session (D-060); that report is the only recorded acceptance.

Also change the sentence "Claude (Anthropic) was used to draft the text of this final report" only if that is still true; keep it if so. In 11.3, the line "AI assistance is declared on page ii" stays. Replace "re-ran the pipeline scripts" with a statement that is true for the final run: scripts 01 to 13 were re-run on 4 December 2026 and the tests pass.

### 5.2 Wording and framing rules

- Replace any "probability" for model scores with "relative suitability". Label 0 is "sampled background" and never "absence" (check Table 9.1, 9.6 and the Conclusion).
- Describe the near-perfect scores with the depth-only reference and the wide intervals beside them. Do not claim the model predicts where species live.
- 9.2 says "Variability across spatial folds": quote the training-block cross-validation figures in section 3.4, and the test-block bootstrap intervals in section 3.5.
- 6.6 and 9.3 mention restricting the background domain: the nearshore (200 m) repeat is now done; say what it showed (section 3.5).
- Table B.1: the D-009 / D-011 / D-012 rows (target, domain, method list) should say "agreed by the group (reported by the user, 4 December 2026)", not "scientific approval pending". Add D-059 (evaluation design) and D-060 (selected model). **HUMAN TO CONFIRM** the final status wording in the [decision register](../docs/project/decision-register.md).

### 5.3 Other items to check

- Table 11.1 and the title page keep registration numbers; no number appears in this sheet.
- Reference [2] and Reference [9] access dates: [2] changes to 4 December 2026; [9] (Marine Regions, accessed 9 October 2026) was not re-accessed by this work, so **HUMAN TO CONFIRM** whether to keep it.
- The report date (12 October 2026) and the declaration signed date need the group's decision if the report is resubmitted.
- Abstract and 2.1 mention "356 products": unchanged. "106 NetCDF products" in the Abstract is also unchanged (106 NetCDF products verified against the background values).
- Appendix B row for D-053/D-054 "Validation ... calibration": calibration was reported only as a Brier score on the test partition; no calibration curve was produced.

## 6. Checks run when compiling this sheet

- Every number was read from the files named above on 4 December 2026: the CSVs and JSON in `outputs/model_evaluation/`, the records under `docs/records/`, and read-only counts from the regenerated parquet files. No data, output or source file was changed.
- The modelling table fingerprint recorded for this run is `f67130a87239cd7b23124d16b02130492238a548909b3121291cb97449dd691d` (the earlier 2,308-row table had `a7fceef9...c148`; the old fingerprint no longer applies).
- The old figures in the left column of section 2 were taken from the draft's text as supplied; the "new" column replaces them one for one.
