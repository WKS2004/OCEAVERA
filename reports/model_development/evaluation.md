# OCEAVERA model evaluation and interpretation

The validation-selected `boosted_trees` model was assessed on **346 rows in 39 held-out paired presence-cell groups**. ROC AUC was **0.988** (95% grouped bootstrap interval 0.959 to 0.997), average precision was **0.989**, and Brier score was **0.042**. The fixed 0.5 threshold gave balanced accuracy of **0.945**, with 8 sampled backgrounds classified as presence and 11 observed presences classified as background.

## Coverage by observation period

| Analysis period | Rows | Paired presence-cell groups | ROC AUC |
| --- | ---: | ---: | ---: |
| 2000-2009 | 12 | 4 | 0.861 |
| 2010-2019 | 150 | 18 | 0.978 |
| 2020-2026 | 184 | 29 | 0.999 |

The 2020–2026 stratum uses the SSP245 2020 projected environmental slice. Period metrics describe the fixed held-out samples.

## Taxon support and predictor reliance

Of 121 taxa in the holdout, 7 met the reporting rule of at least 3 positive groups in both training and test, with both test labels available. The taxon table retains counts for all held-out taxa and suppresses discrimination metrics where support is insufficient. There are 110 pooled test rows whose taxa have no training records.

On validation rows from taxa present during training, permuting `bio_oracle__no3_mean__depthsurf` gave the largest mean decrease in ROC AUC (0.055). This diagnostic describes reliance by the fitted model. Correlated predictors can share or mask that reliance, and shuffling values can create unrealistic combinations.

## Intended use and limits

Use the observed-versus-background score to compare candidate locations under the saved sampling design and only where the taxon and covariate coverage support that comparison. Label 0 is sampled background with unknown true occupancy. The balanced sample ratio and the reliability diagram cannot establish natural prevalence or biological occurrence probabilities. False discoveries and misses above refer to the constructed labels.

Each group keeps a source-presence raster cell and its associated backgrounds together. The holdout tests discrimination within the sampled regional domain. Nearby cells can still occur in different partitions, and the interval reflects the sampled holdout groups rather than transfer to new regions, future conditions or other background definitions. Broad uniform marine backgrounds can retain survey-effort and coastal contrasts even with depth excluded. The collection rectangle does not establish full Sri Lankan maritime-boundary coverage.

For use outside this evidence domain, first check local covariate coverage and taxon support and assess the sensitivity of results to the observation effort and the background definition. A regional or time-forward transfer claim needs independent data matching the proposed use.
