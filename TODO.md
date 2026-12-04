# OCEAVERA — remaining work

Status on 4 December 2026, from the repository docs, the initial submission (17 Sep 2026) and the final-report draft (dated 12 Oct 2026, with PENDING placeholders). Detailed steps are in the [completion plan](docs/superpowers/plans/2026-12-04-final-modelling-and-report-completion.md).

## Done (evidence in repo)

- [x] Stages 01–12: OBIS/Bio-ORACLE acquisition, cleaning, integration, Policy B, presence/background (D-056), EDA (D-057), feature preparation and spatial split (D-058); notebooks 01–08 and tests.
- [x] Script 13 drafted: baseline + LR, RF, GB, SVM (+ optional XGBoost), grouped-block CV, validation selection, single test scoring.

## Blocker

- [x] **T0 — Regenerate `ml_candidates.parquet`** by running scripts 01–12 (done 4 December 2026; fresh OBIS download of 34,173 raw / 33,611 cleaned records). The table is now 2,446 × 26 with SHA-256 `f67130a87239cd7b23124d16b02130492238a548909b3121291cb97449dd691d`; the 12 Oct draft numbers are superseded.

## Agent tasks (this branch)

- [x] **T0b** — Fix Windows-unsafe epoch parsing in script 08 (4 failing tests).
- [x] **T1** — Make script 13 testable: split `main()` into functions; replace `assert` leakage checks with `ValueError`; add a fingerprint check.
- [x] **T2** — Unit tests for script 13 on synthetic data: unseen taxa, all-null column, constant scores, leakage refusal, end-to-end smoke run.
- [x] **T3** — Evaluation additions: CV fold std, paired selected-vs-depth-only bootstrap, nearshore (≤200 m) sensitivity run, test errors by period and by seen/unseen taxon.
- [x] **T4** — Suitability output: out-of-sample prediction table and score map; export for the `ui/output-ui` dashboard.
- [x] **T5** — Remove the optional XGBoost branch from script 13 (decided: drop).
- [x] **T6** — Run script 13 on the real data; keep outputs and run metadata.
- [x] **T7** — Evidence records: evaluation design (D-059), model comparison, recommendations and limitations, problem-framing canvas, model metadata JSON; update the decision register, readiness, PROJECT_REQUIREMENTS status and the READMEs.
- [x] **T8** — Branch notebook `notebooks/branch_work/09_pipeline_final_modelling_and_report.ipynb` (read-only, offline, executed).
- [x] **T9** — Final-report fill-in sheet: the value for every PENDING placeholder in the draft, plus corrections.

## Human-only tasks (cannot be done by an agent)

- [ ] Group agreement on target, domain, features, evaluation and the selected model: reported by the user on 4 December 2026 and recorded as such in D-059/D-060; the group still needs to confirm it in writing.
- [x] Acting contributor identity confirmed by the user in the session (4 December 2026); the AI-usage log entry is written.
- [ ] Update the final-report document (kept outside the repo) from the T9 sheet; add the repository URL.
- [ ] Record the three-minute YouTube demo.
- [ ] Each member writes their own one-A4 Personal Learning Journey (not AI-generated).
- [ ] Optional: stakeholder engagement and approval evidence for the Industry Explorer bonus.
- [ ] Open the PR `claude/...` → `pipeline/final-modelling-and-report` → `dev`. Do not target `main`.
