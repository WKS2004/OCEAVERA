# OCEAVERA — remaining work

Status on 4 December 2026, from the repository docs, the initial submission (17 Sep 2026) and the final-report draft (dated 12 Oct 2026, with PENDING placeholders). Detailed steps are in the [completion plan](docs/superpowers/plans/2026-12-04-final-modelling-and-report-completion.md).

## Done (evidence in repo)

- [x] Stages 01–12: OBIS/Bio-ORACLE acquisition, cleaning, integration, Policy B, presence/background (D-056), EDA (D-057), feature preparation and spatial split (D-058); notebooks 01–08 and tests.
- [x] Script 13 drafted: baseline + LR, RF, GB, SVM (+ optional XGBoost), grouped-block CV, validation selection, single test scoring.

## Blocker

- [ ] **T0 — Regenerate `ml_candidates.parquet`** by running scripts 01–12 (in progress; environment `OCEAVERA` ready). Numbers will differ from the 12 Oct draft if OBIS changed: update every figure. Not expected to match the D-058 SHA-256.

## Agent tasks (this branch)

- [ ] **T0b** — Fix Windows-unsafe epoch parsing in script 08 (4 failing tests).
- [ ] **T1** — Make script 13 testable: split `main()` into functions; replace `assert` leakage checks with `ValueError`; add a fingerprint check.
- [ ] **T2** — Unit tests for script 13 on synthetic data: unseen taxa, all-null column, constant scores, leakage refusal, end-to-end smoke run.
- [ ] **T3** — Evaluation additions: CV fold std, paired selected-vs-depth-only bootstrap, nearshore (≤200 m) sensitivity run, test errors by period and by seen/unseen taxon.
- [ ] **T4** — Suitability output: out-of-sample prediction table and score map; export for the `ui/output-ui` dashboard.
- [ ] **T5** — Remove the optional XGBoost branch from script 13 (decided: drop).
- [ ] **T6** — Run script 13 on the real data; keep outputs and run metadata.
- [ ] **T7** — Evidence records: evaluation design (D-059), model comparison, recommendations and limitations, problem-framing canvas, model metadata JSON; update the decision register, readiness, PROJECT_REQUIREMENTS status and the READMEs.
- [ ] **T8** — Branch notebook `notebooks/branch_work/09_pipeline_final_modelling_and_report.ipynb` (read-only, offline, executed).
- [ ] **T9** — Final-report fill-in sheet: the value for every PENDING placeholder in the draft, plus corrections.

## Human-only tasks (cannot be done by an agent)

- [ ] Group agreement on target, domain, features and evaluation (D-009 is still open); record it.
- [ ] Confirm the acting contributor's identity so AI-usage logs can be written.
- [ ] Update the final-report document (kept outside the repo) from the T9 sheet; add the repository URL.
- [ ] Record the three-minute YouTube demo.
- [ ] Each member writes their own one-A4 Personal Learning Journey (not AI-generated).
- [ ] Optional: stakeholder engagement and approval evidence for the Industry Explorer bonus.
- [ ] Open the PR `claude/...` → `pipeline/final-modelling-and-report` → `dev`. Do not target `main`.
