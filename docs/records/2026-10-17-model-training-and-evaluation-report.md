# OCEAVERA model training and evaluation

[D-061](2026-10-17-decision-model-training-and-evaluation.md) records the updated training and evaluation design, the accepted input and the assigned roles.

## Training input and device

The run reads the existing `data/processed/modeling_dataset.parquet`. It has 2,308 rows, two equally represented classes and 441 taxa. The SHA-256 is `a7fceef9b925eda28bfc6ca9d3e00ddbe9a554aca2617ee31b1dfe0e3c47c148`. The model inputs are eight numeric fields (surface temperature, salinity, dissolved oxygen, chlorophyll, pH, nitrate and phosphate, and the temperature–salinity interaction) plus taxon identity. Bathymetry and engineered depth fields are excluded. Coordinates and lineage data serve evaluation and traceability.

The startup probe detected the NVIDIA GeForce RTX 2050 in WSL2. The existing `OCEAVERA` Conda environment supplied scikit-learn 1.9.1, joblib 1.5.3 and Python 3.14.8. The optional XGBoost package was absent, so the five fitted pipelines used CPU. The [training manifest](../../outputs/model_development/training_manifest.json) records the actual backend for each pipeline.

## Grouped partitions

Seed `20261017` assigns a presence raster cell and all its paired backgrounds to the same partition. This uses all rows in the accepted view and ignores that view's original split column. Membership checks found zero cell or pair crossover.

| Partition | Rows | Observed presence | Sampled background | Groups | Taxa |
| --- | ---: | ---: | ---: | ---: | ---: |
| Training | 1,612 | 806 | 806 | 178 | 356 |
| Validation | 350 | 175 | 175 | 39 | 110 |
| Held-out test | 346 | 173 | 173 | 39 | 121 |

Train-known taxa account for 274 validation rows and 236 held-out rows. The split membership is saved with its SHA-256 in the training manifest. Geographic proximity between different groups can still make the results optimistic for prediction in a different region.

## Validation comparison

The baselines measure the value of environmental and taxon information over the class prior and a regularised linear score. A random forest tests bagged tree ensembles; boosted trees test sequential corrections for nonlinear associations; the calibrated RBF SVM tests a smooth nonlinear boundary. The SVM calibration uses three folds grouped by the same presence-cell identifier within training. One fitted joblib pipeline is saved per model under `models/oceavera/`. Script 13 checks that round-tripped pipelines reproduce their validation scores on a sample of rows.

| Model | Role | ROC-AUC on train-known taxa | Overall ROC-AUC | Overall average precision | Overall Brier score |
| --- | --- | ---: | ---: | ---: | ---: |
| Boosted trees | Candidate | 0.9810 | 0.9842 | 0.9661 | 0.0374 |
| RBF SVM | Candidate | 0.9744 | 0.9794 | 0.9695 | 0.0476 |
| Random forest | Candidate | 0.9597 | 0.9622 | 0.9567 | 0.0886 |
| Logistic regression | Baseline | 0.8485 | 0.8581 | 0.7779 | 0.1625 |
| Class prior | Baseline | 0.5000 | 0.5000 | 0.5000 | 0.2500 |

Validation ROC-AUC on train-known taxa selected boosted trees. The prespecified tie-break was the lower validation Brier score on the same subset. The [full validation metrics](../../reports/model_development/validation_metrics.csv) include the train-known results for each measure.

## Held-out evaluation

Script 14 assessed the locked boosted-trees pipeline on 346 rows in 39 groups. The interval resamples paired presence-cell groups within the fixed holdout. All 500 bootstrap replicates were usable.

| Metric | All held-out rows | Held-out rows from taxa seen in training |
| --- | ---: | ---: |
| Rows | 346 | 236 |
| ROC-AUC | 0.9880 | 0.9902 |
| Average precision | 0.9894 | 0.9918 |
| Brier score | 0.0424 | 0.0325 |
| Balanced accuracy at threshold 0.5 | 0.9451 | 0.9534 |

The overall ROC-AUC 95% grouped bootstrap interval is 0.9592–0.9966. At threshold 0.5, the model classified 162 observed presences and 165 sampled backgrounds correctly. It assigned eight background rows to the presence class and eleven observed presences to the background class. Metrics use the constructed labels.

| Observation period | Rows | Groups | ROC-AUC |
| --- | ---: | ---: | ---: |
| 2000–2009 | 12 | 4 | 0.8611 |
| 2010–2019 | 150 | 18 | 0.9781 |
| 2020–2026 | 184 | 29 | 0.9987 |

The earliest period has limited support and its balanced accuracy is 0.5833. The 2020–2026 group uses the SSP245 2020 projected environmental slice. The 110 holdout rows whose taxa have no training records contribute to pooled metrics. Seven of 121 test taxa meet the reporting rule of at least three positive groups in both training and test and both held-out labels. The table retains counts for all test taxa.

## Interpretation and practical use

Validation permutation reduced ROC-AUC most for surface nitrate (mean 0.0546), followed by chlorophyll (0.0454). This measures the fitted model's reliance on those predictors within the validation sample. Relationships among predictors can mask or share apparent reliance, and a shuffled predictor can create unrealistic combinations.

Use the score for relative comparison of observed-presence and sampled-background conditions where the covariates and taxon are supported. It can help prioritise locations for further review. The holdout supports within-sample-domain discrimination. Regional transfer, future-time prediction and a full Sri Lankan maritime-boundary claim need additional evidence. The balanced labels do not identify natural prevalence, true absence or biological occurrence probabilities. Broad background coverage can retain geographic and survey-effort contrasts even when depth is excluded.

## Artefacts and verification

- **Rebuild order:** [training and validation](../../src/model_development/13_train_and_validate_models.py), then [evaluation and interpretation](../../src/model_development/14_evaluate_models.py).
- **Training evidence:** [manifest](../../outputs/model_development/training_manifest.json), [split membership](../../outputs/model_development/split_membership.csv) and [validation metrics](../../reports/model_development/validation_metrics.csv). The five model fingerprints identify the independent baseline and candidate files under `models/oceavera/`.
- **Evaluation evidence:** [structured summary](../../outputs/model_development/evaluation_summary.json), [generated interpretation](../../reports/model_development/evaluation.md), [period metrics](../../reports/model_development/tables/heldout_by_period.csv), [taxon support](../../reports/model_development/tables/heldout_by_taxon.csv) and [diagnostic figure](../../reports/model_development/figures/heldout_diagnostics.png). Row-level held-out GeoParquet predictions are generated locally and excluded from Git because they retain occurrence geometry and identifiers.
- **Notebook:** [Notebook 09](../../notebooks/branch_work/09_pipeline_model_development_evaluation_comparison.ipynb) executed six code cells in isolated WSL2 Jupyter. It verified the processed input, split and fitted-model fingerprints, audited test prediction membership and group isolation, and displayed a four-panel diagnostics figure.
