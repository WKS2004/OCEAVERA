# Documentation index

[D-060](records/2026-10-17-decision-horizontal-multitaxon-preparation.md) records the multi-taxon scope and the options for a future marine background redesign. D-061 records the accepted input and evaluation design for the current model run.

## Model-development evidence

The current model training, validation and evaluation follow [D-061](records/2026-10-17-decision-model-training-and-evaluation.md). See the [run report](records/2026-10-17-model-training-and-evaluation-report.md) and [Notebook 09](../notebooks/branch_work/09_pipeline_model_development_evaluation_comparison.ipynb). The [D-059 comparison](records/2026-10-16-decision-model-development.md) and its reports are retained as superseded evidence.

## Current integration evidence

The [D-054 Policy B execution report](records/2026-10-16-policy-b-execution-report.md), [decision](records/2026-10-16-decision-policy-b-marine-water-centre.md) and current [spatial report](records/2026-10-16-spatial-grid-report.md) document current water-centre candidates and uncertainty diagnostics. [D-056](records/2026-10-16-decision-paired-presence-background.md) and its [full-population construction report](records/2026-10-16-full-population-presence-background-construction.md), [data dictionary](records/2026-10-16-full-population-presence-background-data-dictionary.md) and [evaluation plan](records/2026-10-16-full-population-presence-background-evaluation-plan.md) document the 4,706-row long-format artifact. The construction is summarized in the [D-056 branch work Notebook 06](../notebooks/branch_work/06_pipeline_pseudo_absence_construction.ipynb). D-055 and the superseded nested D-056 dataset and reports remain byte-preserved in their archives. The [D-053 final technical report](records/2026-10-16-integration-final-technical-report.md) remains historical strict-policy evidence. The [integration manifest](records/2026-10-16-integration-manifest.json) and [source provenance](records/2026-10-16-gshhg-marine-reference.json) remain current. EDA evidence is in [Notebook 07](../notebooks/branch_work/07_pipeline_exploratory_data_analysis.ipynb), the [A–F report](records/2026-10-16-eda-report.md), [summary](records/2026-10-16-eda-summary.json) and [insight log](records/2026-10-16-eda-insight-log.md). Script 12 feature preparation evidence and the provisional outputs are recorded under [D-058](records/2026-10-16-decision-feature-preparation.md), its [execution report](records/2026-10-16-feature-preprocessing-report.md) and [decision log](records/2026-10-16-preprocessing-feature-log.md), with the executed [Notebook 08](../notebooks/branch_work/08_pipeline_feature_selection_engineering_preprocessing.ipynb).

## Authoritative documents

| Area | Document | Purpose |
| --- | --- | --- |
| Requirements | [PROJECT_REQUIREMENTS.md](../PROJECT_REQUIREMENTS.md) | Project obligations, deliverables, rubric and acceptance evidence |
| Python dependencies | [requirements.txt](../requirements.txt) | Shared, exactly pinned package inventory, including integration, notebook, plotting and Script 12 preprocessing dependencies. Update it and setup guidance together under the [contributor policy](../CONTRIBUTING.md#python-dependencies) |
| Python environment | [`.python-version`](../.python-version); [root setup instructions](../README.md#create-the-conda-environment) | Project baseline is Python 3.14; CI reads the same version file. No environment is stored in the repository; setup and package operations by agents require explicit user authorisation under the [contributor policy](../CONTRIBUTING.md#python-dependencies) |
| Project | [Overview and scope](project/project-overview-and-scope.md) | Identity, proposal commitments, scope and interpretation limits |
| Project | [Decision register](project/decision-register.md) | Planning positions, repository conventions and unresolved choices |
| Project | [Readiness and alignment](project/repository-readiness-and-alignment.md) | Current phase, evidence gaps and readiness |
| Project | [GitHub workflows](project/github-workflows.md) | Current CI, local checks, failure handling and prerequisites for scientific automation |
| Project | [Member responsibilities](project/member-responsibilities.md) | General division, pipeline matrix and navigation to detailed member duties |
| Project | [Shared responsibilities and evidence](project/member-contributions/shared-responsibilities-and-evidence.md) | Common participation, decisions, requirements, handovers and final submissions |
| Project | [Contributor identities](project/ai-team-members.md) | Exact account-to-name mapping for records |
| Project | [AI-usage recording template](project/ai-usage-log-template.md) | Ten required fields and attribution discipline |
| Project | [Repository review history](project/repository-review-history.md) | Preserved earlier unattributed maintenance reviews |
| Data | [Storage and provenance](data/data-storage-and-provenance.md) | Source-preserving formats, derived tables, model artefacts, integration boundaries and sharing |
| ML | [Workflow and evidence gates](ml/ml-workflow-and-evidence-gates.md) | Analytical sequence and shared progression |
| Blank forms | [Evidence templates](templates/README.md) | Reusable scientific and assessment forms |
| Contributor guidance | [CONTRIBUTING.md](../CONTRIBUTING.md) | Change workflow, evidence and activity recording, review |
| Rights | [LICENSE.md](../LICENSE.md) | All-rights-reserved policy and third-party boundaries |

Requirements state obligations, the overview sets boundaries, the member plan records proposed ownership, the register tracks choices and readiness records what exists. Update affected documents together when a material change crosses these responsibilities.

## Detailed member duties

| Member | Detailed responsibility file |
| --- | --- |
| Sanuda Abeysinghe | [Biological data, targets and baseline](project/member-contributions/sanuda-abeysinghe.md) |
| Ushan Srinuka | [Environmental data, integration and features](project/member-contributions/ushan-srinuka.md) |
| Adithya Gunawardana | [EDA, preprocessing and intermediate models](project/member-contributions/adithya-gunawardana.md) |
| Wanshaja Sooriyabandara | [Training, validation, evaluation and interpretation](project/member-contributions/wanshaja-sooriyabandara.md) |

The member files describe planned technical duties, including every proposal activity and personal evidence/handover expectations. All members must also follow the common guide. These are responsibility documents, separate from factual activity logs.

## Scientific evidence records

Store dated scientific, approval and detailed decision evidence in `docs/records/`, following [record conventions](../CONTRIBUTING.md#project-evidence-records). Copy the relevant blank form when authorised work produces actual evidence, then link observations, resource versions and generating artefacts from decisions or requirements.

Initial OBIS feasibility is recorded in the [Sri Lanka candidate assessment](records/2026-10-07-obis-sri-lanka-biological-feasibility.md), with linked records for bounded samples whose payloads were later removed at the user's request. The user finalised Area 230 as the complete OBIS collection scope under [D-034](records/2026-10-07-decision-obis-area-230.md). Under current [D-036](records/2026-10-08-decision-obis-area-230-api-csv.md), API JSON pages are preserved under `data/raw/obis/json/` and a verified CSV under `data/raw/obis/csv/`; counts and fingerprints are in the [current source record](records/2026-10-08-source-obis-area-230-api-csv.md). The earlier AWS/GeoParquet attempt and path conventions remain historical.

[D-038](records/2026-10-08-decision-phase-specific-derived-data-paths.md) records the former practice of retaining separate phase outputs under interim. It is superseded for interim dataset retention by [D-049](records/2026-10-11-decision-interim-one-current-dataset.md): keep one current dataset per family. Where stages use directories, keep exactly one active stage directory directly beneath each family path and replace it only after successful validation; a single-table family may use its fixed file destination. Regenerate earlier states from raw sources and scripts. OBIS has only `data/interim/obis/cleaning/`, with its source-validation manifest, cleaned CSV and JSON reports. Bio-ORACLE has only `data/interim/bio_oracle/cleaning/`, with 356 byte-verified NetCDF products and a manifest and structural/numerical summary; the earlier source-validation bundle was rechecked before replacement. The current Bio-ORACLE result has one product with a single missing value flagged for review. See the [Bio-ORACLE cleaning record](records/2026-10-11-bio-oracle-cleaning.md). [D-050](records/2026-10-12-decision-obis-bio-oracle-integration.md) is historical and its dataset/script were retired after validation of the D-051 replacement. D-051 records the catalog-backed full and temporal GeoParquet outputs. D-054 defines the active Policy B marine and grid outputs; D-056 defines the full-population long-format presence/background table. D-057 records descriptive EDA completion without approving scientific choices. D-055 and the three-taxon dataset it records remain historical and are preserved with their reports. Former strict D-053 reports are archived as historical evidence. See the [D-051 decision](records/2026-10-15-decision-spatiotemporal-integration-rework.md), [integration summary](records/2026-10-15-integration-summary.md), [manifest](records/2026-10-15-integration-manifest.json), [temporal report](records/2026-10-15-temporal-filter-report.md), [marine blocker](records/2026-10-15-marine-filter-blocker.md) and [branch notebook](../notebooks/branch_work/05_pipeline_data_integration_and_data_cleaning.ipynb).

[D-046](records/2026-10-08-decision-bio-oracle-environmental-intake.md) records the initial bounded Bio-ORACLE test, whose payload was deleted at the user's request. [D-047](records/2026-10-09-decision-bio-oracle-catalog-intake.md) expands intake to all regional v3 grids and variables; [D-048](records/2026-10-09-decision-bio-oracle-sri-lanka-bbox.md) defines the EEZ-extrema rectangle. The latest run completed all 356 grids and 2,392 variables and passed the transfer-integrity and request-scope audit. The [regional source record](records/2026-10-09-source-bio-oracle-sri-lanka-catalog.md) preserves run history and evidence.

The superseded 10 October 90% screen and EDA findings are in the [column-screening record](records/2026-10-10-obis-area-230-column-screening.md) and [EDA record](records/2026-10-10-obis-area-230-eda.md). The earlier row-filter result remains in the [historical cleaning record](records/2026-10-10-obis-area-230-cleaning.md). The current 10% protected-column and conservative row-cleaning result is 23,371 rows × 112 columns; see the [11 October cleaning record](records/2026-10-11-obis-area-230-cleaning.md). The Bio-ORACLE [cleaning record](records/2026-10-11-bio-oracle-cleaning.md) documents all 356 readable products, 2,392 environmental variable instances, and one item needing review. D-051 records the replacement integration and its marine-data gate. D-056 records a technically constructed paired-profile artifact; group approval of species, modelling population/domain and sampling remains open. No validation split, feature-engineering decision or modelling result is established.

## Branch work notebooks

At branch finalisation, record the branch's actual implementation and evidence in a notebook under ../notebooks/branch_work/, following the notebook convention and D-042/D-045. Use native Markdown cells for the title, contributor table, purpose, scope and data context before concise executable Python Code cells. Execute Code cells in order and retain concise outputs. The default is offline; saved input is read-only, and notebook data stays in memory without notebook-generated dataset files. Each notebook uses a contributor table with registration number, member name and GitHub account; a registration number is permitted only in that table. The [biological data collection branch notebook](../notebooks/branch_work/01_pipeline_biological_data_collection.ipynb) documents the OBIS Area 230 intake and handoff. The [environmental data collection branch notebook](../notebooks/branch_work/02_pipeline_environmental_data_collection.ipynb) documents the Bio-ORACLE catalogue intake, selected rectangle, run evidence and source-validation handoff. The [OBIS cleaning branch notebook](../notebooks/branch_work/03_pipeline_data_cleaning_obis.ipynb) explains the cleaning purpose, concrete column and row rules, branch output counts, preserved quality data and read-only verification. The [Bio-ORACLE cleaning branch notebook](../notebooks/branch_work/04_pipeline_data_cleaning_bio_oracle.ipynb) documents the full array scan, interim NetCDF bundle, output manifest, review item and limits. The [integration branch notebook](../notebooks/branch_work/05_pipeline_data_integration_and_data_cleaning.ipynb) summarizes the integrated outputs, independent environmental verification, current D-054 Policy B results and D-056 paired background profiles; it includes the preserved original dimensions and the new nested JSON representation. Notebook 06 remains the pseudo-absence notebook and the separate EDA is Notebook 07. Branch notebooks are implementation overviews; they do not replace factual contributor logs, scientific records or individual assessed reflections.

## Contribution records

Use the exact [contributor identities](project/ai-team-members.md) and [recording template](project/ai-usage-log-template.md). Keep meaningful AI-assisted tasks as chronological entries in the acting contributor's file under `docs/ai-contribution/`.

| Contributor | Current activity log |
| --- | --- |
| Adithya Gunawardana (`AdithyaGunawardana`) | [Contribution and AI-usage record](ai-contribution/AdithyaGunawardana-ai-usage.md) |
| Sanuda Abeysinghe (`sanudaabey`) | [Contribution and AI-usage record](ai-contribution/sanudaabey-ai-usage.md) |
| Ushan Srinuka (`Ushan-Srinuka`) | [Contribution and AI-usage record](ai-contribution/Ushan-Srinuka-ai-usage.md) |
| Wanshaja Sooriyabandara (`WKS2004`) | [Contribution and AI-usage record](ai-contribution/WKS2004-ai-usage.md) |

The [responsibility plan](project/member-responsibilities.md) documents expected technical work separately from the activity logs. Only contributors with recorded activity have logs. The absence of a log does not establish that a member has performed no work. Keep human review status, unrun checks and unavailable metadata explicit.

Earlier shared maintenance notes remain in the [repository review history](project/repository-review-history.md). Their contributor identities were not recorded and have not been retrospectively assigned. Activity records support accountability; scientific artefacts establish their corresponding findings and each member remains responsible for their own assessed learning report.
