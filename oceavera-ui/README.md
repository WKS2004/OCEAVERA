# OCEAVERA UI

Static dashboard (`index.html` plus `data.js`); open `index.html` in a browser, no server needed.

## Regenerate with real model outputs

```
python make_real_data.py --outputs <path to outputs/model_evaluation>
```

Reads `run_metadata.json`, `validation_metrics.csv`, `test_metrics.csv`, `permutation_importance_validation.csv` and `suitability_predictions.csv`, and rewrites `data.js` (schema documented in the script docstring). The map shows the selected model only, as mean relative suitability per 0.1 degree cell over out-of-sample (validation and test) rows; cells without rows are not modelled. Scores are relative suitability, not occurrence probability, and label 0 is a sampled background, not an absence.

`make_mock_data.py` still produces placeholder data (`run.mock = true`, which shows a banner) for layout checks.
