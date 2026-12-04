# Final Modelling and Report Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish OCEAVERA's modelling stage: tested, real-data model comparison, shortcut-risk checks, a suitability output, the evidence records and branch notebook, and a fill-in sheet that closes every PENDING item in the final-report draft.

**Architecture:** Build on `src/modeling/13_train_and_evaluate_models.py` (on `pipeline/final-modelling-and-report`). Refactor it into importable functions, test them with synthetic frames in the existing `unittest` + `importlib` style, then add evaluation extras. A single real run writes `outputs/model_evaluation/`. The records, notebook 09 and the report sheet only read those outputs.

**Tech Stack:** Python 3.14, pandas 3.0.6, NumPy 2.5.4, scikit-learn 1.9.1, Matplotlib 3.11.2, GeoPandas/PyArrow for reading GeoParquet, `unittest`.

**Spec:** [PROJECT_REQUIREMENTS.md](../../../PROJECT_REQUIREMENTS.md) (R-06–R-12, submission table), [evaluation plan](../../records/2026-10-16-full-population-presence-background-evaluation-plan.md), [D-058 feature preparation](../../records/2026-10-16-decision-feature-preparation.md), the [modelling rule](../../../.agents/rules/modelling-and-evaluation.md), and the final-report draft's Chapters 8–9, 12 and Appendix C.

## Global Constraints

- Work on `claude/final-modelling-completion-plan`. Never commit to `main` or `dev`. Branch names are lowercase.
- Do not install packages or create environments without explicit user permission in the current task. Update `requirements.txt` with exact pins if a dependency changes.
- Use the input `data/interim/model_preparation/ml_candidates.parquet`, 2,308 rows × 26 columns, SHA-256 `a7fceef9b925eda28bfc6ca9d3e00ddbe9a554aca2617ee31b1dfe0e3c47c148` (16 October state; superseded on 4 December 2026 by the regenerated 2,446 × 26 table, whose SHA-256 is recorded in the Script 12 summary).
- Use the fixed partitions from column `split` (train 1,604 / validation 359 / test 345). Never re-split.
- Use `SEED = 20261026`. Use `GroupKFold(n_splits=5)` on `spatial_block_id` inside train only.
- Select the model, feature set and threshold on validation only. Score test once.
- Write scores as "relative suitability". Never write "occurrence probability". Label 0 = sampled background.
- Registration numbers are allowed only in notebook 09's contributor table (D-042).
- Keep data payloads out of Git. `outputs/model_evaluation/` holds only small CSV/PNG/JSON files. Check their size before committing them.

## Review Focus

1. **Validation/test taxa unseen in training** (103 positives, 90 taxa). Expect no crash and an all-zero one-hot encoding. Test: `test_unseen_taxon_scores_without_error` (Task 2).
2. **A feature that is all-null in train** (for example an optional layer in a small fold). Expect it to be imputed to a constant, with no exception. Test: `test_all_null_feature_column_is_tolerated` (Task 2).
3. **Constant score vectors** (dummy baseline). Expect the threshold to be the constant and the metrics to stay finite. Test: `test_best_threshold_constant_scores` (Task 2).
4. **Bootstrap resample with one class only.** Expect the replicate to be skipped and `bootstrap_n` to report the kept count. Test: `test_block_bootstrap_skips_single_class` (Task 3).
5. **Wrong or stale input file.** Expect a clear exit on missing columns, and a warning (or exit under `--strict`) on a fingerprint mismatch. Test: `test_fingerprint_mismatch_strict_exits` (Task 1).

---

### Task 0: Obtain and verify the modelling table (blocker, user decision)

**Files:** none tracked. The payload lives in `data/interim/model_preparation/` and is ignored by Git.

- [ ] **Step 1:** Ask the user which route to take. (a) Copy `ml_candidates.parquet` from a teammate's checkout. (b) Re-run scripts 01→12 in numeric order. Route (b) needs network access (OBIS ~43 MB, Bio-ORACLE ~4 GB) and the user's go-ahead.
- [ ] **Step 2:** Verify the file: `python -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" data/interim/model_preparation/ml_candidates.parquet`. Expected: `a7fceef9…c148`. If the hash differs, stop and report. Do not model on an unverified table.

### Task 1: Refactor script 13 into tested units

**Files:**
- Modify: `src/modeling/13_train_and_evaluate_models.py`
- Test: `tests/test_model_evaluation.py` (new; loads the script with `importlib` exactly as `tests/test_feature_preprocessing.py` does, module name `oceavera_model_step13`)

**Interfaces (produces):**
- `EXPECTED_SHA256: str` = the value from Global Constraints
- `load_partitions(df: pd.DataFrame) -> dict[str, pd.DataFrame]`. Returns the keys `train`, `validation` and `test`. Raises `ValueError` when a partition is empty, when a `spatial_block_id` **or** a `grid_cell_id` appears in two partitions, or when required columns are missing.
- `check_fingerprint(path: Path, strict: bool) -> str`. Returns the hex digest. On a mismatch it prints a warning, or calls `sys.exit` when `strict=True`.
- `run_comparison(parts, feature_sets: dict[str, list[str]], zoo: dict) -> tuple[pd.DataFrame, dict]`. Returns the validation-metrics frame and a `fitted` mapping `(model, feature_set) -> (pipeline, cols, threshold)`.
- `select_model(val: pd.DataFrame) -> tuple[str, str]`. Excludes `"Dummy baseline"` and sorts by `pr_auc`, then `roc_auc`, both descending.
- `main(argv: list[str] | None = None) -> None`. Adds a `--strict` flag. The existing `preprocessor`, `model_zoo`, `score`, `metrics` and `best_threshold` keep their signatures.

- [ ] **Step 1: Write the failing tests.** Add `synthetic_candidates(n_blocks=24)`: two labels per block, 4 taxa, all 13 predictor columns, `split` assigned by block (16 train / 4 validation / 4 test), and unique `grid_cell_id`s. Add these tests:
  - `test_load_partitions_rejects_block_leakage`: copy one train block id into a test row → `assertRaises(ValueError)`.
  - `test_load_partitions_rejects_cell_leakage`: same, using `grid_cell_id`.
  - `test_load_partitions_returns_three_parts`: the lengths sum to `len(df)`.
  - `test_select_model_excludes_dummy`: a frame where the dummy has the highest `pr_auc` → the returned model is not `"Dummy baseline"`.
  - `test_fingerprint_mismatch_strict_exits`: a temporary file with `strict=True` → `assertRaises(SystemExit)`.
- [ ] **Step 2:** Run `python -m unittest tests.test_model_evaluation -v`. Expected: FAIL (`AttributeError: ... has no attribute 'load_partitions'`).
- [ ] **Step 3:** Implement the interfaces above. Move the bodies out of `main()` without changing their behaviour. Replace each `assert` with `ValueError`.
- [ ] **Step 4:** Re-run. Expected: 5 tests pass.
- [ ] **Step 5:** Commit: `git add src/modeling/13_train_and_evaluate_models.py tests/test_model_evaluation.py && git commit -m "Refactor model evaluation script into tested units"`.

### Task 2: Edge-case tests for preprocessing and scoring

**Files:** Test: `tests/test_model_evaluation.py`. Modify the script only if a test exposes a defect.

- [ ] **Step 1: Write the tests:**
  - `test_unseen_taxon_scores_without_error`: fit `Pipeline([("prep", preprocessor(CORE, True)), ("clf", LogisticRegression())])` on train. Score a validation frame whose `target_taxon_key` values are all `"AphiaID:999999"`. Expect finite scores of length `len(va)`.
  - `test_all_null_feature_column_is_tolerated`: set `bio_oracle__no3_mean__depthsurf` to NaN in train, fit on `FEATURE_SETS["domain_expanded"]`, and check that no exception is raised.
  - `test_best_threshold_constant_scores`: `best_threshold(np.array([0,1,0,1]), np.full(4, .5)) == .5`.
  - `test_metrics_confusion_counts_sum`: `tn+fp+fn+tp == n`.
  - `test_smoke_run_writes_outputs`: call `main(["--input", tmp_parquet, "--out", tmp_dir])` with a reduced zoo (patch `model_zoo` to return the dummy and LR only). Expect `validation_metrics.csv`, `test_metrics.csv` and `run_metadata.json` to exist, and `test_metrics.csv` to have 3 rows.
- [ ] **Step 2:** Run `python -m unittest tests.test_model_evaluation -v`. Expected: all pass. Fix the script for any failure (preserve `keep_empty_features=True` and `handle_unknown="ignore"`).
- [ ] **Step 3:** Commit: `git commit -am "Test model evaluation edge cases"`.

### Task 3: Evaluation additions required by Chapter 9

**Files:** Modify `src/modeling/13_train_and_evaluate_models.py`. Test in `tests/test_model_evaluation.py`.

**Interfaces (produces):**
- Add a `cv_pr_auc_std` column to `validation_metrics.csv`, taken from `gs.cv_results_["std_test_score"][gs.best_index_]`. It is NaN for the dummy.
- `block_bootstrap(y, s_a, s_b, blocks, n=500, seed=SEED) -> dict` with the keys `roc_auc_ci95`, `pr_auc_ci95`, `pr_auc_diff_vs_ref_ci95` (`s_a − s_b`) and `bootstrap_n`. A single-class resample is skipped. When `s_b is None`, the diff key is omitted.
- `nearshore_sensitivity(parts, model_name, feature_set, zoo, max_depth_m=200.0) -> pd.DataFrame`. Drops **background** rows with `eng_water_depth_m > 200` in every partition, refits the selected model family with the same grid, chooses the threshold on validation and scores test once. It writes `sensitivity_nearshore_metrics.csv` with one row each for the selected model and the depth-only reference, plus the row counts kept per partition.
- `error_breakdown(te, y, s, thr, seen_taxa: set[str]) -> pd.DataFrame`. Groups the test rows by `analysis_period` and by `taxon_seen_in_train ∈ {True, False}` (backgrounds take the flag of their row's `target_taxon_key`). Columns: group, n, precision, recall, f1, roc_auc (NaN if single-class). It writes `test_errors_by_group.csv`.

- [ ] **Step 1: Write the tests:**
  - `test_block_bootstrap_skips_single_class`: blocks where one block holds all positives → `bootstrap_n < n` and the CIs are finite.
  - `test_bootstrap_diff_zero_for_identical_scores`: `s_a == s_b` → the diff CI is `[0.0, 0.0]`.
  - `test_nearshore_drops_only_deep_backgrounds`: synthetic frame → no presence rows are lost, and every kept background has `eng_water_depth_m <= 200`.
  - `test_error_breakdown_flags_unseen`: the breakdown has rows `taxon_seen_in_train=False` and `True`.
- [ ] **Step 2:** Run the tests. Expected: FAIL (the functions do not exist yet).
- [ ] **Step 3:** Implement the functions. Call them from `main()`: compute the bootstrap for the selected model against the depth-only reference, and store it in `run_metadata.json["test_uncertainty"]`.
- [ ] **Step 4:** Run `python -m unittest discover -s tests -v`. Expected: all pass, including the earlier stage tests.
- [ ] **Step 5:** Commit: `git commit -am "Add fold variability, paired bootstrap, nearshore sensitivity and error breakdown"`.

### Task 4: Suitability output

**Files:** Modify `src/modeling/13_train_and_evaluate_models.py`. Test in `tests/test_model_evaluation.py`.

**Interfaces (produces):**
- `outputs/model_evaluation/suitability_predictions.csv` with the columns `sample_id, split, analysis_period, target_taxon_key, raster_cell_center_latitude, raster_cell_center_longitude, label, relative_suitability`. It holds **validation and test rows only** (out-of-sample), scored by the selected model.
- `outputs/model_evaluation/suitability_map.png`: a scatter of those rows at cell centres, coloured by `relative_suitability` (0–1 colourbar titled "Relative suitability (not occurrence probability)"), with presence marked by a separate marker edge. Axes are in EPSG:4326 degrees.
- If the selected model has no `predict_proba` (SVM), rank-normalise its decision scores to [0, 1] and record `"score_transform": "rank"` in the run metadata.

- [ ] **Step 1:** Test `test_suitability_table_is_out_of_sample`: after the smoke run, the `split` values ⊆ {validation, test} and `relative_suitability` lies in [0, 1].
- [ ] **Step 2:** Run it. Expected: FAIL. Implement. Run it again. Expected: PASS.
- [ ] **Step 3 (optional, only if the user asks):** On branch `ui/output-ui`, replace `oceavera-ui/make_mock_data.py`'s mock generation with a reader of `suitability_predictions.csv`, then regenerate `data.js`. Make this a separate commit on a `claude/...` branch cut from `ui/output-ui`.
- [ ] **Step 4:** Commit: `git commit -am "Write out-of-sample suitability table and map"`.

### Task 5: XGBoost decision

- [ ] **Step 1:** Ask the user. (a) Approve installing XGBoost: pin `xgboost==<installed version>` in `requirements.txt`, update the setup text in `README.md`, and record the version in the run metadata. (b) Remove the optional `try: import xgboost` branch so the comparison is deterministic across machines: Dummy, LR, RF, GB, SVM = baseline + 4 alternatives, which already meets the "≥3 alternatives" requirement. **Recommended: (b).** The draft report's Table 8.1 already treats XGBoost/SVM as optional, so (b) changes nothing in the report.
- [ ] **Step 2:** Apply the choice, run the tests, and commit.

### Task 6: Real-data run

- [ ] **Step 1:** `python src/modeling/13_train_and_evaluate_models.py --strict`. Expected: 15 validation lines (5 models × 3 feature sets), a selected model, a 3-row test table, and CIs.
- [ ] **Step 2:** Check that `run_metadata.json["input_sha256"]` equals the expected hash, that `rows == {"train":1604,"validation":359,"test":345}`, and that every output file in Tasks 3–4 exists.
- [ ] **Step 3:** Check the outputs' size (`du -sh outputs/model_evaluation`). Commit them if they are under ~2 MB and contain no raw payload. Use the message "Add model evaluation outputs from real-data run".

### Task 7: Evidence records and documentation updates

**Files (create; copy the forms from `docs/templates/`):**
- `docs/records/2026-12-04-decision-model-evaluation-design.md` (D-059: partitions, CV, metrics, threshold rule, nearshore sensitivity, test-once rule).
- `docs/records/2026-12-04-model-comparison.md` (from `model-comparison.md`: Table 8.2 values, CV std, selection rationale).
- `docs/records/2026-12-04-recommendations-and-limitations.md` (from the template; reuse the draft report §10 content with the actual numbers).
- `docs/records/2026-12-04-problem-framing-canvas.md` (R-01; mark the stakeholder as "BLUEVERSE context, no named external stakeholder engaged").
- `docs/records/2026-12-04-model-metadata.json` (from `model-metadata.json`: dataset hash, features, seed, versions, metrics with partition ids).

**Files (modify):** `docs/project/decision-register.md` (add D-059 and D-060 "selected model"; set D-009/D-011/D-012 status to "proposed — group agreement pending" unless the user records an agreement), `docs/project/repository-readiness-and-alignment.md` (phase paragraph), `PROJECT_REQUIREMENTS.md` (rubric status column and checklist items that the evidence now meets), `outputs/README.md`, `src/README.md`, `notebooks/README.md` (index entry for 09).

- [ ] **Step 1:** Write each record using only numbers from `outputs/model_evaluation/*`. Every number must trace to a file.
- [ ] **Step 2:** Validate: `python .agents/scripts/validate_agent_resources.py` and a link check: `grep -o '](\.\.*/[^)]*)' <file>`, then confirm that each target exists.
- [ ] **Step 3:** Commit: "Record model evaluation design, comparison and recommendations".

### Task 8: Branch notebook 09

**Files:** Create `notebooks/branch_work/09_pipeline_final_modelling_and_report.ipynb`, following [notebooks/README.md](../../../notebooks/README.md) sections 1–8.

- [ ] **Step 1:** The first Markdown cell holds the title, project, branch `pipeline/final-modelling-and-report` and review date. The second Markdown cell is the contributor table (Registration Number | Member Name | GitHub Account). Get the values from the user at authoring time; they are allowed only in this cell. Then add purpose/scope and data/provenance cells before any code.
- [ ] **Step 2:** Code cells read `outputs/model_evaluation/*` and the input parquet read-only. They make no network calls and write no dataset files. They display the validation table, test table, CIs, sensitivity, error breakdown, and the ROC/PR, confusion, importance and suitability figures.
- [ ] **Step 3:** Execute in order: `jupyter nbconvert --to notebook --execute --inplace notebooks/branch_work/09_pipeline_final_modelling_and_report.ipynb`. Expected: exit 0, with outputs retained.
- [ ] **Step 4:** Privacy check: `grep -cE "IT[0-9]{8}" notebooks/branch_work/09_*.ipynb` should match only the table cell. Then `git grep -nE "IT[0-9]{8}" -- ':!notebooks/branch_work'` should return nothing.
- [ ] **Step 5:** Commit: "Add branch notebook 09 for final modelling".

### Task 9: Final-report fill-in sheet

**Files:** Create `reports/final-report-fill-in.md`. The report document itself is kept outside the repo.

- [ ] **Step 1:** For each placeholder in the draft, give the replacement text or values and their source file: Abstract PENDING; §8.2 model list; Table 8.2 (15 rows, or 12 if XGBoost/SVM row naming changes); §8.5 discussion; Table 9.1; §9.4 confusion matrix, fold variability and shortcut-check outcome; §9.5 top predictors and direction; §9.6 suitability figure and score definition; §12 result sentence; Appendix C script/notebook names (`src/modeling/13_train_and_evaluate_models.py`, `09_pipeline_final_modelling_and_report.ipynb`); repository URL (ask the user); Figure 2.1 boxes 8–9 restyled as "evidence present".
- [ ] **Step 2:** List the corrections: the AI declaration (page ii) should also name Claude Code for the modelling-stage code. §9.3 must report the nearshore sensitivity result even if it weakens the headline. §8.2 should say "XGBoost not used" if Task 5 chose (b).
- [ ] **Step 3:** Commit: "Add final report fill-in sheet".

### Task 10: Hand-off (human actions)

- [ ] Confirm the acting contributor identity, then append the AI-usage entry to `docs/ai-contribution/<account>-ai-usage.md`.
- [ ] Record the group agreement on D-009 (target, domain) and on the selected model.
- [ ] Open the PR `claude/final-modelling-completion-plan` → `pipeline/final-modelling-and-report`, then that branch → `dev`. Do not target `main`.
- [ ] Demo video, individual learning reports, and final report assembly (group).

---

## Addendum (4 Dec 2026): decisions and execution setup

**User decisions.** Regenerate the data (scripts 01–12); carry on if the regenerated numbers differ and update every figure (option a); drop XGBoost (Task 5 option b); the group agrees the target, domain, features, evaluation design and the selected model; push is allowed; connect the dashboard at the end; late-shift not used unless the coordinator asks.

**Environment (set up with the user's authorisation).** Miniconda installed for the current user only; environment `OCEAVERA` created from conda-forge only (the Anaconda terms-of-service step was deliberately not accepted on the user's behalf). Interpreter: the `OCEAVERA` environment interpreter, Python 3.14.10 (the baseline is 3.14.x). All pins in `requirements.txt` installed unchanged. Run everything with that interpreter.

**New Task 0b: Windows-safe epoch parsing.** `tests/test_integration_spatial.py` has 4 failing tests on Windows: `datetime.fromtimestamp()` raises for pre-1970 values, so `parse_year` in `src/data_preparation/08_integrate_spatiotemporal_data.py` (lines ~151, ~165 and ~303) returns `None`. Retained rows (2000–2026) are unaffected, but pre-1970 records would be counted as "invalid date" instead of "before 2000". Fix by computing `datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=…)` (or seconds at line ~303). Done when `python -m unittest discover -s tests` passes. Record it as a short dated note in `docs/records/`; it changes no scientific rule. Must land before script 08 runs.

**Agent roles and models.** The coordinator (main session) plans, sequences, commits and talks to the user. Workers and reviewers are separate agents; agents never commit (the coordinator does, after review).

| Task | Worker | Reviewer |
| --- | --- | --- |
| T0 data regeneration (run and monitor scripts 01–12) | coordinator + sonnet when a script fails | haiku (hash, row counts, file checks) |
| T0b date fix | sonnet | sonnet |
| T1 refactor script 13, T2 edge-case tests | **opus** | **opus** |
| T3 evaluation additions (bootstrap, sensitivity, error breakdown) | **opus** | **opus** |
| T4 suitability table and map | sonnet | sonnet |
| T6 real run: execution | coordinator | **opus** (reads results for sanity and leakage) |
| T7 evidence records and doc updates | sonnet | **opus** (claims must match outputs) |
| T8 notebook 09 | sonnet | sonnet; haiku runs the privacy and link greps |
| T9 report fill-in sheet | sonnet | **opus** |
| Final whole-branch review | n/a | **opus** |
| Dashboard hookup (after everything) | sonnet | sonnet |

Rule of thumb: opus where a mistake would put a wrong number or a leakage into the report; sonnet for ordinary implementation and writing; haiku only for mechanical checks with a pass/fail answer.
