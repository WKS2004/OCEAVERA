# Windows-safe epoch parsing in spatiotemporal integration

Status: implemented and verified by the unit tests (2026-12-04).

## Purpose

Make year extraction from epoch values in the spatiotemporal integration script behave identically on Windows and other platforms.

## Defect

`datetime.fromtimestamp(value, tz=timezone.utc)` raises `OSError` or `ValueError` on Windows for negative (pre-1970) values. The surrounding handlers converted this to `None`, so `parse_year` reported such values as unparseable on Windows.

## Fix

`src/data_preparation/08_integrate_spatiotemporal_data.py` now computes `datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=...)` for the millisecond sites, and `timedelta(seconds=...)` for the seconds-based site. Rounding, range checks and `None` for invalid input are unchanged.

## Affected count semantics

- Retained 2000-2026 rows are unaffected.
- Pre-1970 records were previously classified as invalid-date instead of before-2000 on Windows; they are now classified as before-2000, as on other platforms.
- Tests that now pass: `test_epoch_fields_use_milliseconds_even_at_the_unix_epoch` (three subtests) and `test_obis_year_fields_support_iso_and_epoch_milliseconds` in `tests/test_integration_spatial.py`.

## Scientific rules

No scientific rule, threshold or modelling decision was changed.
