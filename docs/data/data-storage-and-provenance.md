# Data storage and provenance

This document defines the OCEAVERA data and model-artefact storage conventions. The conventions do not establish that a model has been trained or that an integration is scientifically accepted. D-053 records the integration and former strict marine filter; [D-054](../records/2026-10-16-decision-policy-b-marine-water-centre.md) records the current full, temporal, marine and grid stages under Policy B, with coordinate uncertainty retained as a diagnostic. The strict marine output reports are archived as historical evidence. Source quarantines remain explicit and later analytical decisions remain open. D-050 and the original D-051 report set remain historical. Two limited OBIS feasibility samples were reviewed and their raw payloads were later removed. An earlier Area 230 API JSON/CSV retrieval was also removed at the user's request. D-035's AWS GeoParquet route was later attempted, failed its final field-schema check and retained no output. Under current D-036, the user has selected the OBIS API: preserve every downloaded JSON response unchanged under `data/raw/obis/json/` and place its complete CSV conversion under `data/raw/obis/csv/` as requested. The conversion does not replace the raw JSON source. The current acquisition result is recorded in the [dated source record](../records/2026-10-08-source-obis-area-230-api-csv.md).

## Storage choices by role

| Role | Working format | OCEAVERA convention |
| --- | --- | --- |
| Original occurrence source | OBIS API response JSON (`.json`) | Preserve every complete paginated response unchanged under `data/raw/obis/json/`. Use the Area 230 API query and cursor pages; request all returned fields, include absence and dropped records, and record page hashes, counts, response-body bytes and the final API-reported total. |
| Area 230 tabular copy | CSV (`.csv`), stored under `data/raw/obis/csv/` by explicit user decision D-036 | Convert only a manifest-verified complete JSON run. Include the union of all top-level fields, all 68 names on the OBIS Data Access page and every record without filtering or deduplication; encode nested values as compact JSON strings. Retain the exact JSON pages as the lossless source because CSV cannot represent JSON types without a conversion convention. |
| Environmental layer responses | Publisher-delivered format; NetCDF (`.nc`) for the current Bio-ORACLE ERDDAP collector | Retain each bounded publisher response byte-for-byte under `data/raw/bio_oracle/<dataset-id>/`; record the exact layer, variable, bounds, URL and checksum in its local manifest and dated source record. Keep the returned grid in NetCDF and do not flatten the full raster. |
| Current Bio-ORACLE interim dataset | NetCDF (`.nc`) product bundle with JSON manifest and structural/numerical report | The only current stage directory is `data/interim/bio_oracle/cleaning/`; its 356 NetCDF copies are directly under `<dataset-id>/`. Each copy is verified against its immutable raw source. Current products remain byte-identical to raw because no correction was justified. The report covers 2,392 variable instances: 355 products are validated/reused and one needs review for a single fill cell. See the [cleaning record](../records/2026-10-11-bio-oracle-cleaning.md). |
| Current OBIS interim dataset | One stage directory, `data/interim/obis/cleaning/`, with one cleaned CSV and support JSON | Keep the cleaned table at `occurrences_cleaned.csv`; place `source_validation_manifest.json`, the column report and run summary in the same directory. This is the only directory directly under `data/interim/obis/`; source validation does not create a sibling directory. |
| Integrated interim datasets | Full, temporal, marine and grid GeoParquet stages | Current D-054 outputs contain 23,371 full rows, 9,681 temporal rows, 2,353 marine water-centre candidates, 2,353 gridded observations and 1,389 species/cell/period summaries. All 382 environmental definitions remain present; 1,389 candidates have complete coverage, 693 partial coverage and 271 no valid environmental values. Policy B retains water-centre records despite known uncertainty crossing coast/land (1,025) or extending beyond reference coverage (29); 590 uncertainties are unknown. See the [D-054 execution report](../records/2026-10-16-policy-b-execution-report.md). D-053 strict-policy outputs are historical; the [strict spatial report](../records/2026-10-16-spatial-grid-report-strict-policy.md) preserves those counts. |
| Derived spatial tables | GeoParquet, normally using `.parquet` | Use for spatial occurrences, background samples, integrated records and spatial prediction tables when the selected tools support the format. Preserve geometry and its CRS metadata. |
| Non-spatial modelling tables | Apache Parquet (`.parquet`) | Use for tabular feature matrices or other derived tables when spatial geometry is no longer required and the format is compatible with the agreed tools. Retain stable sample/grid identifiers and lineage. |
| Dataset manifests, model metadata and compact machine-readable metrics | JSON (`.json`) | Keep metadata and summaries in tracked records outside ignored payload directories. JSON is not the storage format for large tables or rasters. |
| Trained model artefacts | Selected only after model and environment decisions | Record the actual artefact format, relevant serialization package/version, environment, dataset and fingerprint in model metadata. A scikit-learn artefact may use Joblib (`.joblib`); an XGBoost artefact may use its native JSON (`.json`) or UBJSON (`.ubj`) format if XGBoost is selected. Neither framework is selected by this guidance. |

GeoParquet adds spatial metadata and geometry columns to Apache Parquet; record the format/specification version and the coordinate reference system where known. The maintained [GeoParquet specification](https://geoparquet.org/releases/v1.1.0/) recommends the `.parquet` extension. Apache describes Parquet as a column-oriented data format ([Apache Parquet documentation](https://parquet.apache.org/)). NetCDF represents scientific data as related variables, dimensions and attributes, including multidimensional arrays ([Unidata NetCDF data model](https://docs.unidata.ucar.edu/netcdf-c/current/netcdf_data_model.html)). These references explain the formats; they do not verify any OCEAVERA resource's actual encoding or compatibility.

## Data lifecycle

Keep the repository's existing `data/raw/`, `data/interim/` and `data/processed/` layout. These locations map in purpose to the proposed Bronze (raw), Silver (cleaned/integrated) and Gold (analysis-ready) stages; retain the existing paths rather than adding a second directory hierarchy.

| Location | Content | Handling |
| --- | --- | --- |
| `data/raw/` | Original source downloads | Preserve unchanged and associate each resource with a source manifest. |
| `data/interim/` | Reproducible cleaning, extraction and integration products | Record inputs, transformations, versions, counts, exclusions and generating artefacts. Use GeoParquet for spatial tables and retain raster arrays in their source format. |
| `data/processed/` | Reviewed analysis-ready tables | Use GeoParquet when spatial geometry is part of the table; use Parquet for non-spatial ML tables where compatible. Document row meaning, target, schema, exclusions and dataset version. |
| `docs/records/` | Manifests, dictionaries and processing evidence | Track provenance and definitions here, outside ignored data directories. Keep credentials and sensitive payloads out. |
| `outputs/` | Reviewed figures, maps and evaluation outputs | Include deliberately after checking provenance, rights, size and ecological sensitivity. Identify the generating dataset and work. |

### Raw-history and interim-current-dataset convention

Use timestamps only to distinguish retained raw acquisition snapshots. Repeated
downloads may add raw files and consume more local storage; the collector does
not silently delete prior source responses. Under [D-049](../records/2026-10-11-decision-interim-one-current-dataset.md),
each data family has one current interim dataset. [D-051](../records/2026-10-15-decision-spatiotemporal-integration-rework.md), refined by [D-052](../records/2026-10-16-decision-integration-filtering-corrections.md),
defines a narrow integrated-family exception: full and temporal GeoParquet
outputs remain at separate fixed paths because each is an independently
validated stage. D-054 adds marine and grid outputs using Policy B: a valid
flags array without exact `ON_LAND` or `MARINE_UNSURE`, plus a strict point-in-water
match to the sourced GSHHG reference. Positional uncertainty is diagnostic and
does not determine eligibility. OBIS and Bio-ORACLE continue to use one active stage directory.
Interim versions are regenerated from raw inputs and scripts rather than
retained. Raw snapshots and their provenance are unchanged. Manifests,
diagnostics and run summaries are support metadata, not dataset copies.

At the OBIS source-validation step, provide the selected raw path to
[`03_stage_obis_csv.py`](../../src/data_preparation/03_stage_obis_csv.py). It checks
CSV row widths and records the raw file's path, dimensions, byte count and
SHA-256 in `data/interim/obis/cleaning/source_validation_manifest.json`; it
does not copy the dataset or create a `source_validation/` directory. The
cleaner verifies this provenance and writes its CSV and JSON reports into the
same `cleaning/` directory. The cleaned output therefore replaces the prior
OBIS phase directory instead of creating a sibling.

The Bio-ORACLE collector, [`05_bio_oracle_layers.py`](../../src/data_collection/05_bio_oracle_layers.py),
is a fixed, no-option script. Running it inventories the live Bio-ORACLE v3
catalogue, then downloads all matching grids and their data variables for the
EEZ-extrema rectangle under [D-048](../records/2026-10-09-decision-bio-oracle-sri-lanka-bbox.md)
and the requested 2000–2100 time window. It preserves each publisher NetCDF
response and records its query/checksum in a local manifest; an incremental run
manifest tracks completed and failed layers. Raw files and local manifests are
ignored by Git. Bio-ORACLE supplies decade-level values rather than annual
records; only publisher coordinates within the requested time bounds are
downloaded. The rectangle is not polygon-clipped and may include land or waters
outside the EEZ. The script shows stage and transfer progress, retries transient
response interruptions, and reports a final layer/variable summary with a run
manifest path. Previous catalogue and download outcomes are recorded in the
dated intake record. The earlier complete and partial snapshots were deleted
at the user's request; the latest Python-file run has all 356 of 356 layers
verified. The staging script leaves raw data unchanged. It stages a complete
collection in a temporary directory, checks payloads and receipts, then
replaces the current stage only after the full copy succeeds; if publication
fails, it restores the prior stage. Immediately before cleaning replaced that
state, the 714-file interim bundle was independently rechecked against source
payloads, receipts and run provenance; no files were missing, additional or
mismatched. The Bio-ORACLE cleaner reads raw files, validates their arrays and
publishes byte-for-byte NetCDF copies in the current `cleaning/` stage, alongside
the manifest and summary. Its report covers 356 products and 2,392 variable
instances. This is structural and numerical validation; values are not
corrected, normalized or imputed. The current D-054 integration and
temporal outputs are generated, read-back validated and independently checked
against source NetCDF values. Marine filtering and grid outputs are generated
with the documented GSHHG reference; uncertainty-crossing and unknown cases remain explicitly qualified under Policy B. D-050 output
and the first D-051 report set are historical evidence only.

| Stage or source | Stable path pattern | Status and use |
| --- | --- | --- |
| OBIS source validation | `data/interim/obis/cleaning/source_validation_manifest.json` | Implemented; records raw CSV structure and fingerprint without making a copy. The manifest is stored in the sole `cleaning/` directory; there is no sibling `source_validation/` directory. |
| OBIS occurrence cleaning | `data/interim/obis/cleaning/occurrences_cleaned.csv` plus JSON support files in that same directory | Implemented in [`04_clean_obis_occurrences_csv.py`](../../src/data_preparation/04_clean_obis_occurrences_csv.py); keeps protected fields and other columns at least 10% complete, then applies conservative row checks. Current output: 23,371 rows × 112 columns. Evidence: [current cleaning record](../records/2026-10-11-obis-area-230-cleaning.md); earlier 90% screen and row-filter trial remain historical. |
| Bio-ORACLE source-validation state | Reconstructible at `data/interim/bio_oracle/source_validation/<dataset-id>/` | Implemented in [`06_stage_bio_oracle_layers.py`](../../src/data_preparation/06_stage_bio_oracle_layers.py). It rebuilds the unchanged collection bundle from the selected complete raw run and replaces the current stage only after every layer passes checks. It can replace the current `cleaning/` state; the two directories must not coexist. |
| Current Bio-ORACLE cleaning state | `data/interim/bio_oracle/cleaning/<dataset-id>/<source-file>.nc` with `manifest.json` and `cleaning_summary.json` | Implemented in [`07_clean_bio_oracle_layers.py`](../../src/data_preparation/07_clean_bio_oracle_layers.py). It scans the staged files, retains full diagnostics in a temporary spool, then promotes the stage by directory rename. The manifest maps each interim product to its raw source and records hashes. One `kdpar_mean_range` fill cell remains under review. Evidence: [Bio-ORACLE cleaning record](../records/2026-10-11-bio-oracle-cleaning.md). |
| Integrated dataset stages | Full, temporal, marine, individual grid and species/cell/period GeoParquet files under data/interim/integrated/ | Current Policy B outputs implemented and read back under [D-054](../records/2026-10-16-decision-policy-b-marine-water-centre.md); strict D-053 marine results are archived historical evidence; all remain interim. |
| Processed model input | `data/processed/modeling_dataset.parquet` | Stable destination. The local D-058 GeoParquet is the accepted read-only input for [D-061](../records/2026-10-17-decision-model-training-and-evaluation.md). |

Pipeline scripts use fixed destinations. Each family follows D-049's single
current stage unless a recorded, scope-limited decision requires separate
validated outputs. D-051 applies only to the integrated family. Scripts
regenerate earlier states from preserved raw inputs when needed. Keep source
history under `data/raw/` and record run provenance in manifests and dated
documentation.

Data payloads are excluded from Git by default. The earlier feasibility response bodies and historical Area 230 JSON/CSV payloads were removed at the user's request; their query summaries and available fingerprints remain as historical evidence. The 8 October AWS export attempt retained no subset. The current API collection is stored locally under the two D-036 raw paths, with tracked checksums and provenance in `docs/records/`; payloads remain ignored by Git. An ignore rule does not remove an already tracked file. Keep trained model binaries out of Git unless the group has reviewed the artefact's size, provenance, rights and storage purpose.

## Spatial integration and table construction

Do not convert an entire multidimensional environmental raster into a large table merely to fit the modelling workflow. Retain the complete source array in its delivered format; extract the selected environmental values at the justified modelling locations and store those extracted values as columns in the derived spatial dataset. If later work requires a raster transformation, record the reason, source fingerprint, transformation, output format and validation.

For spatial tables, retain an explicit geometry and CRS where supported. If a later modelling table omits geometry, retain the stable observation/grid-cell identifier and enough provenance to recover its spatial meaning. Record units, resolution, coordinate system, marine mask, no-data conventions, depth stratum and temporal statistic/period for each environmental layer. Specify the extraction/join method, grid alignment, coastal-cell handling, unmatched points and any temporal approximation. Historical climatologies are not contemporaneous measurements.

Before recommending a species, region or layer, measure coverage and record quality from retrieved data. Check taxonomic identity, coordinate validity and order, observation dates, duplicate or repeated records, depth context and sampling concentration. For every material filter or join, record input versions, counts before and after, exclusions and reasons, and the generating artefact. Distinguish legitimate repeated observations from duplicates. Update the [data dictionary](../templates/data-dictionary.md) whenever field meaning or transformations change.

## Acquisition provenance

Copy the [source manifest](../templates/data-source-record.md) for each actual resource. Record publisher, stable URL/DOI/accession, exact release/layer, retrieval date, query and filters, actual file format, source citation, licence/terms, coverage, and checksum algorithm/value where practical. Record file paths relative to the repository. Do not infer a format from a publisher's name or a discussion example.

Use descriptive resource IDs and version identifiers consistently in manifests, dictionaries, notebooks and outputs. Retain the original resource identity when renaming a local file. A resource can change without changing its URL; record both retrieval details and a content fingerprint.

When an integrated dataset is created, complete the [machine-readable manifest](../templates/dataset-manifest.json), including its actual data format and specification version when applicable. Link its source records, dictionary, processing artefact, configuration, counts and fingerprint. This complements the narrative source records; blank template fields establish no acquisition evidence.

OBIS occurrences and Bio-ORACLE layers are proposed core inputs; OBIStherm is only a possible supporting resource. The D-046 test response's array shape, coordinate centers and fill/non-fill counts remain historical measurements in the [source record](../records/2026-10-09-source-bio-oracle-oceantemperature.md); that payload and its local manifest were deleted at the user's request. Under [D-047](../records/2026-10-09-decision-bio-oracle-catalog-intake.md) and [D-048](../records/2026-10-09-decision-bio-oracle-sri-lanka-bbox.md), the first complete regional acquisition and a later partial manual snapshot were deleted at the user's request. The latest Python-file run completed all 356 grids and 2,392 variables, totaling 4,017,532,960 bytes; every payload matched its recorded size and SHA-256, and all 356 per-layer receipts passed the request-scope audit. The tracked [regional intake record](../records/2026-10-09-source-bio-oracle-sri-lanka-catalog.md) preserves all three outcomes and current run details. The latest payloads and manifests remain in the ignored raw folder. The current ERDDAP axes expose baseline coordinates at 2000/2010 and SSP coordinates at 2020–2090, with no 2100 coordinate in these layers. The deleted test response's fill-cell marine meaning, exact time aggregation and compatibility remain unverified.

The current Bio-ORACLE v3 layers are decade summaries rather than annual values. The publisher defines present-day conditions as 2000–2020 and offers the 2000–2010 and 2010–2020 decades, but the downloaded per-layer metadata does not specify the exact averaging window attached to its 2000/2010 labels. Since titles vary between 2000–2018, 2000–2019 and 2000–2020, coverage through 2020 remains unresolved for individual baseline layers. SSP labels 2020–2090 reach the documented 2100 horizon; 2090 is the last decade label, with no separate 2100 timestamp. See the [regional source record](../records/2026-10-09-source-bio-oracle-sri-lanka-catalog.md) and the publisher's [documentation](https://www.bio-oracle.org/documentation.php).

## Targets, models and interpretation

Keep observed biological presences separate from constructed background/pseudo-absence labels. Missing occurrences are not confirmed absences. Preserve sample origin, sampling domain and split information so the target and evaluation can be audited.

The current D-056 output is stored as data/interim/pseudo_absence/presence_background_candidates.parquet in a separate interim family. It preserves all 2,353 Policy B observations and adds 2,353 separately sampled background rows, producing a 4,706 × 527 long-format GeoParquet. The eight added fields record label, row type, target taxon conditioning, paired source lineage, preliminary eligibility and stable sample identity. The 382 environmental features are regular columns; missing and quarantined values remain null. Label 0 means sampled background, not confirmed absence. See the [full-population data dictionary](../records/2026-10-16-full-population-presence-background-data-dictionary.md). The previous nested D-056 format and D-055 dataset/reports are preserved with hashes in the [nested archive manifest](../records/2026-10-16-nested-paired-background-archive-manifest.json) and [D-055 archive manifest](../records/2026-10-16-presence-background-archive-manifest.json). The sampling domain, target and evaluation design remain subject to group review; see [D-056](../records/2026-10-16-decision-paired-presence-background.md) and its [evaluation plan](../records/2026-10-16-full-population-presence-background-evaluation-plan.md). Sections A–F descriptive EDA is recorded in [Notebook 07](../../notebooks/branch_work/07_pipeline_exploratory_data_analysis.ipynb) and the [EDA report](../records/2026-10-16-eda-report.md); it reads the candidate without rewriting it, and it approves no features, species or target.

Document learned transformations and fit them within training partitions. Deterministic extraction of independently published environmental covariates can precede splitting; target-guided choices and learned transformations must respect the evaluation boundary.

No model family or model-file format is fixed. Select serialization only after the model, reproducible environment and intended use are agreed. Save an accepted preprocessing-plus-estimator pipeline as one artefact where the chosen framework supports it; record the actual format and environment in [model metadata](../templates/model-metadata.json). Joblib persistence uses Python pickle and can execute code when loading; only load artefacts from a trusted, verified source ([Joblib persistence and security guidance](https://joblib.readthedocs.io/en/latest/user_guide/persistence.html)). If XGBoost is selected, its [model I/O guide](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html) documents JSON and UBJSON formats and distinguishes model files from memory snapshots. Do not load untrusted model files as a shortcut to evaluation or integration.

## Later BLUEVERSE integration

OCEAVERA's analytical data remain in the repository's source and derived-data lifecycle. A later integration should transfer only reviewed, application-relevant outputs with an explicit schema, model/data version, score interpretation, domain, uncertainty and sharing conditions. The architecture discussed for the integration uses PostgreSQL with [PostGIS](https://postgis.net/documentation/manual/) for operational spatial records, JSON for ordinary API messages and [GeoJSON](https://www.rfc-editor.org/rfc/rfc7946) for modest spatial API payloads; large analytical files belong in file/object storage with database references, not as bulk payloads in the operational database. These are downstream integration conventions, not an OCEAVERA database implementation.

Zarr is not part of the current OCEAVERA storage convention. Revisit it only if later data scale or multidimensional processing needs provide a concrete reason.

**Cloud Optimized GeoTIFF (`.tif`, COG) and ONNX (`.onnx`) are optional, unfinalised integration suggestions only.** They are not required OCEAVERA outputs, not additions to the current OCEAVERA model/data format selection and not implementation commitments. A COG could be considered by the BLUEVERSE integration owners if an actual large raster-map delivery need is established; ONNX could be considered if an agreed integration requires an inference representation compatible with a non-Python runtime. Neither should be generated or added as a dependency before that need and contract are selected. See the [GDAL COG driver](https://gdal.org/en/stable/drivers/raster/cog.html) and [ONNX introduction](https://onnx.ai/onnx/intro/) for format references.

## Responsible sharing and handover

Review publisher terms and attribution requirements before reuse or redistribution. Review fine-resolution species locations for ecological sensitivity before publishing maps or coordinates. Keep credentials, tokens and unrelated personal data out of project files. Record relevant permissions or anonymisation measures without exposing sensitive details.

Follow the [complete member plan](../project/member-responsibilities.md): Sanuda owns biological preparation/target inputs, Ushan environmental preparation/spatial integration and Adithya integrated cleaning/preprocessing. Wanshaja reviews source preparation and leads evaluation with group participation. Each producing member supplies provenance, actual file formats, field definitions, row counts, exclusions, versions and generating references; combine biological and environmental definitions in the integrated dictionary/manifest. All four decide species/domain, sampling and final features from that evidence. The allocation does not establish acquisition or authorise payload redistribution.
