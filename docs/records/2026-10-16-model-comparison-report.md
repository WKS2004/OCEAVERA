# OCEAVERA — Model Development and Comparison

**Status:** Historical comparison superseded by [D-061](2026-10-17-decision-model-training-and-evaluation.md). Paths and fingerprints below identify the earlier run's outputs before replacement.
**Input:** `data/interim/model_preparation/ml_candidates.parquet`; 2,308 × 26; SHA-256 `a7fceef9b925eda28bfc6ca9d3e00ddbe9a554aca2617ee31b1dfe0e3c47c148`.
**Feature manifest SHA-256:** `156e714fac9f0709eed459e371794a72763ad5dc393cde3ada9a9d4c1c32a774`. **Seed:** `20261016`.
**Target:** 1 is observed taxon presence; 0 is sampled marine background, not confirmed absence.

## Design and environment

One shared taxon-conditioned classifier was compared using the fixed D-058 train/validation/test split. All preprocessing was fitted on training rows only. Validation ROC-AUC for taxa with both labels in training determined the winner; validation Brier score was the tie-breaker. The winner was locked before the sealed test split was checked and evaluated once at threshold 0.5.

| Partition | Rows | Background | Presence |
| --- | ---: | ---: | ---: |
| train | 1,604 | 801 | 803 |
| validation | 359 | 180 | 179 |
| test | 345 | 173 | 172 |

The split has zero raster-cell and 0.5-degree spatial-block crossover. D-058 reports 547 of 1,154 matched presence/background pairs crossing partition boundaries; the pair identifier is not a model feature, but this remaining pair relationship limits independence.

| Feature hypothesis | Numeric predictors |
| --- | ---: |
| `core_six` | 6 |
| `core_plus_engineered` | 9 |
| `domain_expanded` | 13 |

Taxon identity is one-hot encoded separately in every pipeline. The models were Dummy prior and logistic regression baselines, Random Forest, Gradient Boosting and RBF SVM. XGBoost was unavailable and skipped. Fifteen candidate pipelines were fitted (five algorithms × three feature sets), then the selected pipeline was refitted on training rows only; a separate training-fitted depth-only logistic model was used as a negative control. RBF SVM probabilities use cross-validated calibration entirely within the training partition.

GPU hardware visible: **True** (NVIDIA GeForce RTX 2050, 4096 MiB). Training backend: **CPU; no installed GPU-capable candidate backend**. XGBoost is not installed; No installed GPU-capable model backend

Runtime: Python 3.14.8; NumPy 2.5.4; pandas 3.0.6; GeoPandas 1.2.0; PyArrow 26.0.0; scikit-learn 1.9.1; SciPy 1.18.1; joblib 1.5.3.

## Validation-only candidate ranking

The table is sorted by the primary selection score. The Brier score breaks exact ROC-AUC ties; it is not an independent winner criterion.

| Feature set | Algorithm | Train-known validation ROC-AUC | Train-known Brier | Pooled validation ROC-AUC | Pooled F1 |
| --- | --- | ---: | ---: | ---: | ---: |
| `domain_expanded` | `svm_rbf` | 0.9548 | 0.1285 | 0.9670 | 0.8369 |
| `domain_expanded` | `random_forest` | 0.9518 | 0.1097 | 0.9576 | 0.8485 |
| `domain_expanded` | `logistic_regression` | 0.9510 | 0.1017 | 0.9620 | 0.8546 |
| `core_six` | `gradient_boosting` | 0.9498 | 0.1579 | 0.9582 | 0.7818 |
| `core_six` | `logistic_regression` | 0.9410 | 0.0832 | 0.9579 | 0.9259 |
| `core_plus_engineered` | `random_forest` | 0.9400 | 0.1188 | 0.9498 | 0.8257 |
| `core_plus_engineered` | `logistic_regression` | 0.9374 | 0.1082 | 0.9569 | 0.8743 |
| `core_plus_engineered` | `gradient_boosting` | 0.9353 | 0.1639 | 0.9506 | 0.7727 |
| `core_plus_engineered` | `svm_rbf` | 0.9344 | 0.1482 | 0.9496 | 0.8293 |
| `core_six` | `svm_rbf` | 0.9340 | 0.1390 | 0.9483 | 0.8328 |
| `core_six` | `random_forest` | 0.9126 | 0.1654 | 0.9253 | 0.7152 |
| `domain_expanded` | `gradient_boosting` | 0.8455 | 0.1803 | 0.8782 | 0.7742 |
| `core_plus_engineered` | `dummy_prior` | 0.5000 | 0.2500 | 0.5000 | 0.6654 |
| `core_six` | `dummy_prior` | 0.5000 | 0.2500 | 0.5000 | 0.6654 |
| `domain_expanded` | `dummy_prior` | 0.5000 | 0.2500 | 0.5000 | 0.6654 |

**Validation winner:** `domain_expanded / svm_rbf`; train-known ROC-AUC 0.9548. It had the highest validation primary score. Its validation Brier score was 0.1285.

## Sealed test evaluation

| Cohort | n | Presence / background | Accuracy | Balanced accuracy | Precision | Recall | F1 | MCC | ROC-AUC | Average precision | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All test rows | 345 | 172 / 173 | 0.9449 | 0.9449 | 0.9527 | 0.9360 | 0.9443 | 0.8900 | 0.9781 | 0.9713 | 0.0449 |
| Taxa with both classes in training | 256 | 132 / 124 | 0.9492 | 0.9498 | 0.9685 | 0.9318 | 0.9498 | 0.8991 | 0.9786 | 0.9737 | 0.0438 |

At the fixed 0.5 threshold the overall confusion matrix is TN=165, FP=8, FN=11, TP=161. **89 test rows** belong to taxa absent from training or with one training class.

### Depth-only negative control

Test ROC-AUC 0.9281; average precision 0.9102; balanced accuracy 0.8958; Brier 0.0902. This strong result shows that the broad coastal-presence versus deep-background depth contrast can explain much of the constructed-label separation.

### Held-out environmental periods

| Period | n | Presence / background | ROC-AUC | Average precision | Balanced accuracy | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000-2009 | 16 | 3 / 13 | 0.9744 | 0.9167 | 0.6667 | 0.0874 |
| 2010-2019 | 102 | 45 / 57 | 0.9739 | 0.9634 | 0.9491 | 0.0508 |
| 2020-2026 | 227 | 124 / 103 | 0.9782 | 0.9757 | 0.9467 | 0.0393 |

The `2020–2026` rows use the SSP245 2020 projected environmental assumptions, not observed annual 2020–2026 conditions. The 2000–2009 cohort is small and its metrics are imprecise.

### Water-depth-restricted test cohorts

| Cohort | n | Presence / background | ROC-AUC | Average precision | Balanced accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| water_depth_le_200_m | 138 | 123 / 15 | 0.8228 | 0.9677 | 0.8211 |
| water_depth_le_1000_m | 166 | 144 / 22 | 0.8879 | 0.9756 | 0.8725 |

The spatial-block bootstrap used 250 valid resamples; 95% percentile interval for test ROC-AUC: **0.9200–0.9923**. This approximate interval does not make spatial blocks fully independent.

### Taxon-level test diagnostics: 4 reported, 164 suppressed

Only taxa meeting the prior provisional support rule and minimum held-out class counts are shown; these diagnostics do not approve species selection.

| Taxon key | n | Presence / background | ROC-AUC | Balanced accuracy |
| --- | ---: | ---: | ---: | ---: |
| `AphiaID:137109` | 15 | 10 / 5 | 0.9600 | 0.8500 |
| `AphiaID:137206` | 31 | 15 / 16 | 0.9958 | 0.9333 |
| `AphiaID:220293` | 22 | 11 / 11 | 0.8926 | 0.8182 |
| `AphiaID:343936` | 49 | 38 / 11 | 0.9115 | 0.9414 |

## Artifacts

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `models/experimental/oceavera/selected_experimental_classifier.joblib` | 47,627 | `8d29c670bb3f7659b91c5f18294f03654b15bdb113144f8f771fe819561324bf` |
| `models/experimental/oceavera/selected_experimental_classifier.manifest.json` | 11,520 | `7ae16eb54805bd519d9b463312c5908ada8a1eb0f1d0dbbe871a4bf4368e730e` |
| `reports/model_development/tables/validation_model_comparison.csv` | 2,163 | `44f4a6c1e1033b3ca3b9865c99a49ac6948f98dba1de85667e7ae0b37b5f60d9` |
| `reports/model_development/tables/heldout_species_support_metrics.csv` | 18,223 | `0488d1e4c3151e060ea75939c32360988c19c93340d142e942b950c661acda91` |
| `data/interim/model_development/validation_predictions.parquet` | 24,722 | `adb400800bfe415aba47b9027446f4c39fc938f9bd1fe9d54f8db13eaa160d5c` |
| `data/interim/model_development/test_predictions.parquet` | 25,975 | `8cbb813b2689960735664870749c866b2fd2afcc901635e69df2363a22c60eb7` |

The saved validation/test predictions were GeoParquet 1.1.0, EPSG:4326, WKB Point geometry and ZSTD-compressed. The earlier Script 13 checked row order, scores, geometry and metadata on read-back. The locally generated joblib model reproduced its held-out scores on read-back. The [historical JSON summary](2026-10-16-model-comparison-summary.json) remains the detailed machine-readable record for that run.

## Recommendation and limitations

- Treat this as a technically completed, provisional model comparison. Do not promote the validation winner to an approved species-distribution model or suitability map.
- Before a further model experiment, reconsider the globally sampled background domain and coastal/deep contrast. A more ecologically constrained background sensitivity design requires separate scientific agreement.
- The model is species-conditioned but support is sparse: only 282 taxa had both labels in training, 89 test rows were unsupported by that rule, and only four test taxa met the current provisional reporting rule.
- Spatial cells and blocks do not cross partitions, but 547 matched pairs span partitions; spatial autocorrelation and pair dependence remain possible.
- Presence/background discrimination is not biological absence prediction. High AUC, including the depth-only result, is not evidence of calibrated occurrence probability or ecological causation.
- Environmental periods are decadal source summaries; 2020–2026 is represented by the SSP245 2020 projection assumption. The held-out 2000–2009 sample is sparse.
- The RTX 2050 was visible, but no compatible GPU estimator was installed. XGBoost was skipped rather than installed; all fitted candidates in this run used CPU.

Human scientific review, species selection, model approval, BLUEVERSE acceptance and deployment remain pending.
