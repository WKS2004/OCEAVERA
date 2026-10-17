# Model artefacts

## OCEAVERA model run

[Script 13](../src/model_development/13_train_and_validate_models.py) saves one fitted pipeline per baseline or candidate under `models/oceavera/`. The training manifest records the selected model, all model fingerprints, the processed dataset identity, feature order, environment and partition evidence. See the [D-061 run report](../docs/records/2026-10-17-model-training-and-evaluation-report.md).

Each pipeline conditions on taxon identity and the selected environmental fields. Its score distinguishes observed presence from sampled background under this sampling design. For reproducibility use the recorded package versions, pipeline and feature schema. Load only trusted local joblib files with a matching fingerprint.
