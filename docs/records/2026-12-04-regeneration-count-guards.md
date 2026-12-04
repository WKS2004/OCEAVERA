# Regeneration-safe row-count guards in the data-preparation stages

Status: implemented and verified by the unit tests (2026-12-04).

## Purpose

Let the data-preparation pipeline be regenerated from fresh source downloads without editing code, while still stopping a run that reads a wrong, stale or truncated input.

## Reason

The fresh OBIS Area 230 download of 4 December 2026 holds 34,173 raw records (33,611 after cleaning). The original 8 October snapshot held 23,934 raw records (23,371 after cleaning). Several stages compared their input with fixed counts or hashes from the earlier snapshot, so a regeneration stopped at Script 8 even when every input was correct.

## Old and new guards

| Script | Old guard | New guard |
| --- | --- | --- |
| `08_integrate_spatiotemporal_data.py` | Cleaned OBIS table must have exactly 23,371 rows and 112 fields. | 112 fields as before. The row count and SHA-256 must match `outputs.cleaned_csv` in the `cleaning_summary.json` that Script 4 writes beside the cleaned CSV. A summary with no recorded hash is refused. The error names both counts or both hashes. |
| `10_construct_pseudo_absences.py` | Policy B source must have shape 2,353 × 519. | 519 columns as before. The row count must match the individual gridded rows recorded by Script 9 in [the spatial-grid report](2026-10-16-spatial-grid-report.json). |
| `10_construct_pseudo_absences.py` | A previous candidate output is replaced only if its shape is 338 × 397, 2,353 × 527 or 4,706 × 527. | Those historical shapes are still recognised, and the D-055/D-056 archive logic is unchanged. A previous output is also recognised when its shape and SHA-256 match the output recorded in this stage's own [construction report](2026-10-16-full-population-presence-background-construction.json). Nothing changes when no previous output exists. A previous 4,706 × 527 output, if present, is replaced by the archive logic as before; this checkout held none, so none was lost. |
| `11_explore_presence_background_data.py` | Frozen SHA-256 list (candidate table, integrated datasets, Scripts 8–10, marine mask, GSHHG archive); shape 4,706 × 527; 2,353 positives, 2,353 backgrounds and 2,353 pairs. | The same files are protected. Expected hashes are read from upstream evidence: Script 10's construction report, Script 8's integration manifest, Script 9's temporal report and the GSHHG provenance record. The GSHHG archive hash stays fixed. Files with no recorded hash are protected by the existing before-and-after byte-identity check. Row, class and pair counts come from Script 10's construction report; 527 columns and 382 environmental columns stay fixed. The report text no longer quotes 2,353 as a denominator. |
| `12_feature_engineering_and_preprocessing.py` | Frozen source SHA-256; shape 4,706 × 527; 2,353 per class; eligible cohort asserted as 1,729. | The source SHA-256, row count, class counts and eligible cohort must match Script 10's construction report; 527 and 382 columns stay fixed. The eligible-cohort check now raises `ValueError` instead of using `assert`. |

## Other frozen values reviewed

- Script 9: only fixed schema counts (112 original OBIS fields, 382 environmental features) and the published GSHHG archive hash; no row counts. Unchanged.
- `src/modeling` and `tests/`: no frozen snapshot row counts that would stop a regeneration.
- Historical records under `docs/records` keep the earlier snapshot figures and are unchanged.

## Scientific rules

No scientific rule, threshold, eligibility condition, sampling design or modelling decision was changed. Only the source of each expected count changed, from a fixed constant to the evidence recorded by the producing stage.

## Tests

New synthetic tests in `tests/test_integration_spatial.py`, `tests/test_pseudo_absences.py`, `tests/test_feature_preprocessing.py` and `tests/test_eda.py` check two things. A matching input of a different size from the earlier snapshot is accepted. A mismatching row count, hash or eligible cohort raises the guard error. Recognition of the previous output is also tested. `python -m unittest discover -s tests` ran 103 tests: OK. No data-preparation script was run for this change.
