# CLAUDE.md

Guidance for Claude Code in this repository. The universal agent rules live in [AGENTS.md](AGENTS.md); read it and the files it links before any task. This file adds only Claude-specific working notes.

@AGENTS.md

## Branch rules

- Never commit to `main` or `dev`, and never push to them. Work on a `claude/...` branch created from the branch under development.
- Branch names must be lowercase (enforced by `.github/workflows/branch-policy.yml`).
- Commit or push only when the user asks. Stage only intended files.
- Integration route: `claude/...` → PR into `pipeline/final-modelling-and-report` (or `dev`). `main` is updated by the group, not by agents.

## Current work stream

- Remaining work is tracked in [TODO.md](TODO.md); the detailed plan is [docs/superpowers/plans/2026-12-04-final-modelling-and-report-completion.md](docs/superpowers/plans/2026-12-04-final-modelling-and-report-completion.md).
- Stages 01–12 (acquisition → feature preparation) are merged into `dev`. Script 13 (`src/modeling/13_train_and_evaluate_models.py`) is tested (`tests/test_model_evaluation.py`) and was run on the regenerated data on 4 December 2026; outputs are in `outputs/model_evaluation/` and the evidence records are dated 2026-12-04 under `docs/records/` (D-059, D-060). Remaining agent work is T8 (notebook 09) and T9 (report fill-in sheet).

## Local data

- `data/` holds only `.gitkeep` markers in a fresh checkout. Script 13 needs `data/interim/model_preparation/ml_candidates.parquet` (2,446 × 26, regenerated from fresh OBIS data on 4 December 2026; the earlier 2,308 × 26 table is superseded). Its recorded SHA-256 is `f67130a87239cd7b23124d16b02130492238a548909b3121291cb97449dd691d` in `docs/records/2026-10-16-feature-preprocessing-summary.json`. Verify the fingerprint before using a copy.
- Regenerating it means running scripts 01–12 in order, including network downloads (OBIS ~43 MB, Bio-ORACLE ~4 GB). Ask before starting downloads.

## Commands

- Tests: `python -m unittest discover -s tests -v` (tests load numbered scripts through `importlib`; follow `tests/test_feature_preprocessing.py`).
- Modelling: `python src/modeling/13_train_and_evaluate_models.py [--input PATH] [--out DIR]` → `outputs/model_evaluation/`.
- Do not create environments or install packages without explicit permission in the current task (see AGENTS.md). XGBoost is not pinned in `requirements.txt`.

## Non-negotiables (summary of AGENTS.md)

- Presence/background scores are **relative suitability**, never occurrence probability. Label 0 is a sampled background, not an absence.
- The test partition is scored once, after selection on validation. Never tune against test.
- Registration numbers appear only in a branch notebook's contributor table (D-042). Keep them out of CLAUDE.md, TODO.md, logs, records and outputs.
- Record AI-assisted work only in the verified acting contributor's log under `docs/ai-contribution/`; a Git display name alone does not verify identity.
