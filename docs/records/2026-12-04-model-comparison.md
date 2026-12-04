# Model and method comparison

Completed from the [blank template](../templates/model-comparison.md) to satisfy requirement R-08 and R-09 in [PROJECT_REQUIREMENTS.md](../../PROJECT_REQUIREMENTS.md).

- **Record date / status:** 4 December 2026. Results of one real run; the group agreement on the design and the selected model is reported by the user (see [D-060](2026-12-04-decision-selected-model.md)), not independently evidenced.
- **Evaluation-design record and generating code:** [D-059](2026-12-04-decision-evaluation-design.md); [`13_train_and_evaluate_models.py`](../../src/modeling/13_train_and_evaluate_models.py).
- **Environment, configuration and run identifiers:** Python 3.14.10, scikit-learn 1.9.1, pandas 3.0.6, NumPy 2.5.4; seed 20261026. Every figure below is read from a file in [`outputs/model_evaluation/`](../../outputs/README.md) (fingerprints in the [model metadata](2026-12-04-model-metadata.json)). Tables round the file values to four decimals; the files hold full precision.

## Evaluation design

- **Target and interpretation:** label 1 is an observed presence (OBIS record); label 0 is a sampled background row. The model ranks presence rows against sampled background rows. Scores are relative suitability, not occurrence probability, and label 0 is not an absence.
- **Background/pseudo-absence design:** one globally unique, source-period-matched marine background row per observation ([D-056](2026-10-16-decision-paired-presence-background.md)).
- **Dataset version and row meaning:** `ml_candidates.parquet`, 2,446 rows by 26 columns, SHA-256 `f67130a87239cd7b23124d16b02130492238a548909b3121291cb97449dd691d` ([Script 12 summary](2026-10-16-feature-preprocessing-summary.json)). It holds 1,223 presence and 1,223 background rows. The data were regenerated from a fresh OBIS download (34,173 raw and 33,611 cleaned records against 23,934 and 23,371 earlier); earlier-draft numbers from the 2,308-row table are superseded ([count-guard record](2026-12-04-regeneration-count-guards.md)).
- **Train/validation/test or spatial split:** train 1,737 rows (883 presence, 854 background), validation 334 (147 and 187), test 375 (193 and 182); 0.5-degree blocks with zero shared cells or blocks ([`run_metadata.json`](../../outputs/model_evaluation/run_metadata.json), [Script 12 summary](2026-10-16-feature-preprocessing-summary.json)). The test partition has 40 spatial blocks, 203 grid cells and 21 distinct presence cells.
- **Leakage controls:** fixed partitions with a hard refusal on shared block or cell; imputation, scaling and one-hot encoding fitted on training data only; unknown-safe taxon encoding; `GroupKFold(5)` on spatial blocks inside the training partition; test scored once.
- **Primary metric and rationale:** PR-AUC (average precision), used for tuning and selection, because the question is how well presences rank above sampled background; ROC-AUC is the tie-break.
- **Additional metrics:** ROC-AUC, precision, recall, F1 at the validation-chosen threshold, confusion counts, Brier score on test for probability outputs.
- **Calibration method/result:** none claimed. The Brier score on test is reported for the selected model, the depth-only reference and the dummy, but calibration against constructed labels does not support occurrence probabilities (R-10).

## Validation results (15 candidates)

Source: [`validation_metrics.csv`](../../outputs/model_evaluation/validation_metrics.csv). Counts are tn/fp/fn/tp at each candidate's validation-chosen threshold. `CV PR-AUC` is the mean over the five grouped-block folds inside training for the selected grid point and `CV SD` its standard deviation; the dummy has no tuning. `nan_cv_fits` was 0 for every row.

| Model | Feature set | Val PR-AUC | Val ROC-AUC | Precision | Recall | F1 | Threshold | tn/fp/fn/tp | CV PR-AUC | CV SD | Best parameters |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dummy baseline | core_six | 0.4401 | 0.5000 | 0.4401 | 1.0000 | 0.6112 | 0.5083 | 0/187/0/147 |  |  | {} |
| Logistic Regression | core_six | 0.9145 | 0.9483 | 0.8571 | 0.9388 | 0.8961 | 0.4337 | 164/23/9/138 | 0.8862 | 0.0999 | {"clf__C": 0.1} |
| Random Forest | core_six | 0.9534 | 0.9689 | 0.9205 | 0.9456 | 0.9329 | 0.5567 | 175/12/8/139 | 0.9548 | 0.0374 | {"clf__max_depth": null, "clf__min_samples_leaf": 1} |
| Gradient Boosting | core_six | 0.9591 | 0.9682 | 0.8924 | 0.9592 | 0.9246 | 0.4336 | 170/17/6/141 | 0.9690 | 0.0241 | {"clf__learning_rate": 0.1, "clf__max_depth": 3} |
| SVM (RBF) | core_six | 0.9487 | 0.9702 | 0.9324 | 0.9388 | 0.9356 | 0.0822 | 177/10/9/138 | 0.9532 | 0.0307 | {"clf__C": 4.0, "clf__gamma": "scale"} |
| Dummy baseline | core_plus_engineered | 0.4401 | 0.5000 | 0.4401 | 1.0000 | 0.6112 | 0.5083 | 0/187/0/147 |  |  | {} |
| Logistic Regression | core_plus_engineered | 0.9412 | 0.9509 | 0.8519 | 0.9388 | 0.8932 | 0.3561 | 163/24/9/138 | 0.9309 | 0.0686 | {"clf__C": 0.1} |
| Random Forest | core_plus_engineered | 0.9561 | 0.9713 | 0.9195 | 0.9320 | 0.9257 | 0.5867 | 175/12/10/137 | 0.9634 | 0.0284 | {"clf__max_depth": null, "clf__min_samples_leaf": 1} |
| Gradient Boosting | core_plus_engineered | 0.9647 | 0.9740 | 0.8981 | 0.9592 | 0.9276 | 0.4179 | 171/16/6/141 | 0.9690 | 0.0258 | {"clf__learning_rate": 0.1, "clf__max_depth": 3} |
| SVM (RBF) | core_plus_engineered | 0.9489 | 0.9697 | 0.9388 | 0.9388 | 0.9388 | 0.1588 | 178/9/9/138 | 0.9649 | 0.0221 | {"clf__C": 4.0, "clf__gamma": "scale"} |
| Dummy baseline | domain_expanded | 0.4401 | 0.5000 | 0.4401 | 1.0000 | 0.6112 | 0.5083 | 0/187/0/147 |  |  | {} |
| Logistic Regression | domain_expanded | 0.9691 | 0.9719 | 0.9441 | 0.9184 | 0.9310 | 0.7485 | 179/8/12/135 | 0.9253 | 0.0735 | {"clf__C": 0.1} |
| Random Forest | domain_expanded | 0.9663 | 0.9791 | 0.9712 | 0.9184 | 0.9441 | 0.7200 | 183/4/12/135 | 0.9543 | 0.0431 | {"clf__max_depth": null, "clf__min_samples_leaf": 1} |
| Gradient Boosting | domain_expanded | 0.9661 | 0.9705 | 0.8868 | 0.9592 | 0.9216 | 0.2949 | 169/18/6/141 | 0.9411 | 0.0600 | {"clf__learning_rate": 0.1, "clf__max_depth": 3} |
| SVM (RBF) | domain_expanded | 0.9636 | 0.9715 | 0.9392 | 0.9456 | 0.9424 | 0.0866 | 178/9/8/139 | 0.9623 | 0.0308 | {"clf__C": 4.0, "clf__gamma": "scale"} |

Selection (validation only, dummy excluded, PR-AUC then ROC-AUC): Logistic Regression on `domain_expanded` (PR-AUC 0.9691, threshold 0.7485). Random Forest and Gradient Boosting on the same features follow at 0.9663 and 0.9661. All alternatives beat the dummy by a wide margin, and the four non-dummy models on `domain_expanded` lie within 0.0054 of each other in validation PR-AUC. That is smaller than the fold standard deviations (0.0308 to 0.0735 on `domain_expanded`), so the ranking among them is not a strong finding. Validation prevalence of presence is 147/334 (0.4401), which is the dummy's PR-AUC.

## Test results (scored once)

Source: [`test_metrics.csv`](../../outputs/model_evaluation/test_metrics.csv). Test prevalence of presence is 193/375 (0.5147).

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier | Threshold | tn/fp/fn/tp |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic Regression [domain_expanded] (selected) | 0.9902 | 0.9864 | 1.0000 | 0.9585 | 0.9788 | 0.0396 | 0.7485 | 182/0/8/185 |
| Depth-only reference (logistic regression) | 0.9818 | 0.9707 | 0.8726 | 0.9585 | 0.9136 | 0.0708 | 0.5169 | 155/27/8/185 |
| Dummy baseline | 0.5147 | 0.5000 | 0.5147 | 1.0000 | 0.6796 | 0.2498 | 0.5083 | 0/182/0/193 |

The selected model exceeds the depth-only reference by 0.0085 in PR-AUC, 0.0157 in ROC-AUC and 0.0653 in F1 (differences of the file values).

## Uncertainty on the test partition

Source: `test_uncertainty` in [`run_metadata.json`](../../outputs/model_evaluation/run_metadata.json). Spatial-block bootstrap, 500 resamples kept (`bootstrap_n` = 500), paired for the difference.

| Quantity | 95% interval |
| --- | --- |
| Selected model ROC-AUC (point 0.9864) | 0.6128 to 0.9981 |
| Selected model PR-AUC (point 0.9902) | 0.0417 to 0.9995 |
| PR-AUC, selected minus depth-only reference (point 0.0085) | 0.0006 to 0.0693 |

The intervals are very wide because the test partition has only 40 spatial blocks and 21 distinct presence cells, so some resamples hold almost no presences and score poorly. The lower bound of the paired difference is barely above zero (0.0006), so the evidence that the selected model beats the depth-only reference is weak. The bootstrap resamples the test predictions only; it does not include the variability of fitting, tuning or choosing the model.

## Nearshore sensitivity (background rows deeper than 200 m removed)

Source: [`sensitivity_nearshore_metrics.csv`](../../outputs/model_evaluation/sensitivity_nearshore_metrics.csv). Background rows deeper than 200 m (or with missing depth) were dropped from every partition; every presence row was kept. The selected family was refitted, its threshold chosen on the reduced validation partition and the reduced test partition scored once.

| Row | PR-AUC | ROC-AUC | Precision | Recall | F1 | Threshold | tn/fp/fn/tp |
| --- | --- | --- | --- | --- | --- | --- | --- |
| selected model | 0.9996 | 0.9933 | 0.9897 | 1.0000 | 0.9948 | 0.5069 | 8/2/0/193 |
| depth-only reference | 0.9906 | 0.8285 | 0.9655 | 0.8705 | 0.9155 | 0.9223 | 4/6/25/168 |

Rows kept (kept/dropped backgrounds): train 57 kept and 797 dropped (883 presences kept); validation 18 kept and 169 dropped (147 presences); test 10 kept and 172 dropped (193 presences). Almost all background rows are deeper than 200 m, so the nearshore test partition holds 10 backgrounds and 193 presences. This check is therefore underpowered: with 95% of its rows positive, PR-AUC is close to 1 for any score (the depth-only reference reaches 0.9906), and ROC-AUC rests on 10 negatives. The one informative signal is ROC-AUC, where depth alone falls to 0.8285 and the selected model stays at 0.9933, but with 10 negatives that gap is itself uncertain. The sensitivity run neither confirms nor refutes that the selected model uses more than depth.

## Errors by group on the test partition

Source: [`test_errors_by_group.csv`](../../outputs/model_evaluation/test_errors_by_group.csv), at the selected threshold 0.7485.

| Group | Value | n | Presences | Precision | Recall | F1 | ROC-AUC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| analysis_period | 2000-2009 | 19 | 7 | 1.0000 | 0.5714 | 0.7273 | 0.9167 |
| analysis_period | 2010-2019 | 153 | 98 | 1.0000 | 0.9592 | 0.9792 | 0.9885 |
| analysis_period | 2020-2026 | 203 | 88 | 1.0000 | 0.9886 | 0.9943 | 0.9947 |
| taxon_seen_in_train | True | 353 | 180 | 1.0000 | 0.9556 | 0.9773 | 0.9851 |
| taxon_seen_in_train | False | 22 | 13 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

Precision is 1.0 everywhere because the selected model produced no false positive on the test partition (182 true negatives, 0 false positives). Recall is lowest for 2000-2009 (0.5714 on 7 presences), where the sample is too small for a firm reading. Taxa unseen in training (22 rows, 13 presences) were all ranked correctly, but 13 presences cannot support a general claim about new taxa. Seen taxa total 353 test rows (the `test_taxa_seen_in_train` count in the metadata).

## Permutation importance (validation, selected model)

Source: [`permutation_importance_validation.csv`](../../outputs/model_evaluation/permutation_importance_validation.csv), mean drop in PR-AUC. The largest are `eng_log1p_water_depth` (0.0584), `bio_oracle__slope__benthic` (0.0570) and `bio_oracle__mlotst_mean__depthsurf` (0.0260); all other features are below 0.0096. Depth and slope of the sea floor therefore carry most of the signal. Importance describes association with the constructed label, not ecological causation.

## Suitability output

Source: [`suitability_predictions.csv`](../../outputs/model_evaluation/suitability_predictions.csv) and [`suitability_map.png`](../../outputs/model_evaluation/suitability_map.png). The table holds 709 out-of-sample rows (334 validation and 375 test; no training rows), with `sample_id`, `split`, `analysis_period`, `target_taxon_key`, cell-centre latitude and longitude, `label` and `relative_suitability` in [0, 1]. The selected model has a probability output, so the score is its output probability (`score_transform` is `probability_output`); it is read as a relative suitability ordering of presence against sampled background. In this table the mean score is 0.9165 for test presences and 0.1172 for test background rows (0.8978 and 0.1401 on validation). The map shows these held-out cell centres only; it is not a prediction over the whole domain, and it is not an occurrence-probability map.

## What the near-perfect test scores mean, and what they do not

- **They mean** that on held-out spatial blocks the selected model ranks observed presence rows above sampled background rows almost without error (test ROC-AUC 0.9864, PR-AUC 0.9902, no false positive at the chosen threshold).
- **They do not mean** that the model predicts where a species occurs with that accuracy. Label 0 is a background sampled from the marine domain, not an absence, and most background rows are deeper than 200 m (only 10 of 182 test backgrounds have a known depth of 200 m or less), so depth alone separates the classes well. The task is therefore easier than predicting presence among comparable places.
- **Depth is a strong predictor.** A logistic regression on depth alone reaches test ROC-AUC 0.9707 and PR-AUC 0.9818. The selected model's margin over it is small (PR-AUC difference 0.0085), and the 95% interval of that difference runs from 0.0006 to 0.0693, so it is close to zero at the lower end.
- **The intervals are wide.** ROC-AUC could plausibly be as low as 0.6128 on resampled test blocks. A single test run with 40 blocks cannot narrow this.
- **They are not occurrence probabilities.** Output is relative suitability; any use as a probability of occurrence needs sampling-effort and observation evidence the project does not have.
- **Observation bias is not removed.** OBIS records reflect where people looked; the models may partly learn accessibility and survey effort.

## Recommendation

- **Approach best supported for the stated decision:** the validation-selected Logistic Regression on `domain_expanded` as a transparent relative-suitability ranking, reported next to the depth-only reference.
- **Evidence:** the tables above; the selection rule is in [D-059](2026-12-04-decision-evaluation-design.md) and the choice is in [D-060](2026-12-04-decision-selected-model.md).
- **Uncertainty and limitations:** see the uncertainty section and the [recommendations and limitations record](2026-12-04-recommendations-and-limitations.md).
- **Conditions for use:** screening and prioritisation of areas for review within the Sri Lankan Area 230 domain, not occurrence probability or abundance estimates.
- **Sensitivity to sampling or validation choices:** the nearshore check had too few background rows to test the depth shortcut. A background drawn from comparable depths and effort would be the informative follow-up.
- **Linked practical recommendation and supporting outputs:** [recommendations and limitations](2026-12-04-recommendations-and-limitations.md); [`outputs/model_evaluation/`](../../outputs/README.md).
