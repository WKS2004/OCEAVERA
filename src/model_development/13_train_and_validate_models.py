"""Train and compare OCEAVERA models against one grouped validation partition."""

from __future__ import annotations

import hashlib
import importlib
import json
import platform
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data/processed/modeling_dataset.parquet"
MODEL_DIR = ROOT / "models/oceavera"
OUTPUT_DIR = ROOT / "outputs/model_development"
REPORT_DIR = ROOT / "reports/model_development"
SEED = 20261017
THREADS = 2
TARGET = "presence_background_label"
TAXON = "target_taxon_key"
FEATURES = [
    "bio_oracle__thetao_mean__depthsurf",
    "bio_oracle__so_mean__depthsurf",
    "bio_oracle__o2_mean__depthsurf",
    "bio_oracle__chl_mean__depthsurf",
    "bio_oracle__ph_mean__depthsurf",
    "eng_temperature_salinity_interaction",
    "bio_oracle__no3_mean__depthsurf",
    "bio_oracle__po4_mean__depthsurf",
]
LINEAGE = [
    "sample_id", "sample_type", "integration_source_row",
    "paired_presence_source_row", "grid_cell_id", "analysis_period",
]


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def xgb_device(estimator) -> str:
    config = json.loads(estimator.get_booster().save_config())
    return config["learner"]["generic_param"]["device"]


def detect_backend() -> tuple[object | None, dict]:
    """Make one startup device decision based on an actual synthetic CUDA fit."""
    info = {"selected": "cpu", "gpu_probe": "not attempted", "visible_gpus": []}
    nvidia = shutil.which("nvidia-smi")
    if nvidia:
        try:
            query = subprocess.run(
                [nvidia, "--query-gpu=name", "--format=csv,noheader"],
                capture_output=True, text=True, check=False, timeout=8,
            )
            if query.returncode == 0:
                info["visible_gpus"] = query.stdout.strip().splitlines()
        except (OSError, subprocess.TimeoutExpired):
            pass
    try:
        xgb = importlib.import_module("xgboost")
    except (ImportError, OSError) as error:
        info["gpu_probe"] = f"Optional XGBoost backend unavailable ({type(error).__name__}: {error})"
        return None, info
    info["xgboost_version"] = xgb.__version__
    try:
        probe = xgb.XGBClassifier(
            n_estimators=1, max_depth=1, n_jobs=THREADS, tree_method="hist",
            device="cuda", random_state=SEED,
        )
        probe.fit(np.arange(32, dtype=np.float32).reshape(16, 2), np.arange(16) % 2)
        device = xgb_device(probe)
        if not device.startswith("cuda"):
            raise RuntimeError(f"XGBoost reported {device} after the CUDA fit")
    except (AttributeError, KeyError, RuntimeError, ValueError, OSError) as error:
        info["gpu_probe"] = str(error).splitlines()[0]
        return None, info
    info.update(selected=device, gpu_probe="CUDA estimator fit verified")
    return xgb, info


def load_dataset() -> pd.DataFrame:
    columns = [*LINEAGE, TARGET, TAXON, *FEATURES]
    data = pd.read_parquet(DATASET, columns=columns)
    required = [column for column in columns if column != "integration_source_row"]
    if data.empty or data[required].isna().any().any() or not data["sample_id"].is_unique:
        raise ValueError("Missing required data or duplicate sample IDs")
    if not np.isfinite(data[FEATURES].to_numpy(dtype=float)).all():
        raise ValueError("The accepted predictors must be finite")
    if set(data[TARGET]) != {0, 1}:
        raise ValueError("Expected binary observed-presence and sampled-background labels")
    expected_type = data[TARGET].map({0: "sampled_background", 1: "observed_presence"})
    if not data["sample_type"].eq(expected_type).all():
        raise ValueError("Sample type and target disagree")
    return data


def group_existing_pairs(data: pd.DataFrame) -> pd.Series:
    """Assign each saved pair to its observed-presence raster cell."""
    positive = data.loc[data[TARGET].eq(1)]
    background = data.loc[data[TARGET].eq(0)]
    key = "paired_presence_source_row"
    if (
        positive["integration_source_row"].isna().any()
        or not positive[key].eq(positive["integration_source_row"]).all()
        or background["integration_source_row"].notna().any()
        or not positive[key].is_unique
        or not background[key].is_unique
        or set(positive[key]) != set(background[key])
    ):
        raise ValueError("The accepted dataset no longer has the expected complete pair lineage")
    if (
        not background["grid_cell_id"].is_unique
        or set(background["grid_cell_id"]) & set(positive["grid_cell_id"])
    ):
        raise ValueError("Background raster cells must be distinct and disjoint from observed cells")
    anchors = positive.set_index(key)
    for column in (TAXON, "analysis_period"):
        if not background[column].eq(background[key].map(anchors[column])).all():
            raise ValueError(f"Paired rows disagree on {column}")
    return data[key].map(anchors["grid_cell_id"]).astype(int)


def reserve_groups(groups: pd.Series, fraction: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Choose the closest row count among deterministic, group-disjoint draws."""
    draws = GroupShuffleSplit(n_splits=128, test_size=fraction, random_state=seed)
    return min(
        draws.split(np.zeros(len(groups)), groups=groups),
        key=lambda split: abs(len(split[1]) - len(groups) * fraction),
    )


def assign_partitions(data: pd.DataFrame) -> pd.DataFrame:
    groups = group_existing_pairs(data)
    development, test = reserve_groups(groups, 0.15, SEED)
    train, validation = reserve_groups(groups.iloc[development], 0.15 / 0.85, SEED + 1)
    split = pd.Series("test", index=data.index)
    split.iloc[development[train]] = "train"
    split.iloc[development[validation]] = "validation"
    for column in ("grid_cell_id", "paired_presence_source_row"):
        if split.groupby(data[column]).nunique().gt(1).any():
            raise AssertionError(f"{column} crosses partitions")
    if split.groupby(groups).nunique().gt(1).any():
        raise AssertionError("An observed-cell group crosses partitions")
    if not data[TARGET].groupby(split).nunique().eq(2).all():
        raise ValueError("Each partition must contain both classes")
    return pd.DataFrame({"sample_id": data["sample_id"], "split": split, "group": groups})


def pipeline(classifier, *, scaled: bool = False):
    transform = ColumnTransformer([
        ("numeric", StandardScaler() if scaled else "passthrough", FEATURES),
        ("taxon", OneHotEncoder(handle_unknown="ignore", sparse_output=False), [TAXON]),
    ])
    return make_pipeline(transform, classifier)


def model_specs(xgb, device: str, calibration_folds: list) -> dict:
    if xgb is None:
        forest = RandomForestClassifier(
            n_estimators=250, max_depth=10, min_samples_leaf=3,
            random_state=SEED, n_jobs=THREADS,
        )
        boosted = HistGradientBoostingClassifier(
            max_iter=150, max_leaf_nodes=15, l2_regularization=1,
            early_stopping=False, random_state=SEED,
        )
    else:
        common = dict(
            tree_method="hist", device=device, n_jobs=THREADS, random_state=SEED,
            objective="binary:logistic",
        )
        forest = xgb.XGBClassifier(
            **common, n_estimators=1, num_parallel_tree=250, learning_rate=1.0,
            max_depth=8, subsample=0.8, colsample_bynode=0.8,
        )
        boosted = xgb.XGBClassifier(
            **common, n_estimators=150, max_depth=4, learning_rate=0.06,
            subsample=0.85, colsample_bytree=0.85,
        )
    calibrated_svm = CalibratedClassifierCV(
        pipeline(SVC(C=2.0, gamma="scale"), scaled=True),
        cv=calibration_folds, method="sigmoid", ensemble=True, n_jobs=1,
    )
    return {
        "prior": ("baseline", "cpu", DummyClassifier(strategy="prior")),
        "logistic": ("baseline", "cpu", pipeline(LogisticRegression(), scaled=True)),
        "random_forest": ("candidate", device, pipeline(forest)),
        "boosted_trees": ("candidate", device, pipeline(boosted)),
        "rbf_svm": ("candidate", "cpu", calibrated_svm),
    }


def metrics(target, scores) -> dict:
    return {
        "rows": len(target),
        "roc_auc": float(roc_auc_score(target, scores)),
        "average_precision": float(average_precision_score(target, scores)),
        "brier": float(brier_score_loss(target, scores)),
    }


def run() -> None:
    xgb, device = detect_backend()
    print(f"Training device: {device['selected']}. {device['gpu_probe']}", flush=True)
    source_hash = sha256(DATASET)
    data = load_dataset()
    membership = assign_partitions(data)
    train = data.loc[membership["split"].eq("train")]
    validation = data.loc[membership["split"].eq("validation")]
    groups = membership.loc[train.index, "group"]
    calibration = list(GroupKFold(n_splits=3).split(train, train[TARGET], groups))
    inputs = [*FEATURES, TAXON]
    known = validation[TAXON].isin(train[TAXON])
    if validation.loc[known, TARGET].nunique() != 2:
        raise ValueError("Validation lacks both classes among taxa represented in training")

    for directory in (OUTPUT_DIR, REPORT_DIR, MODEL_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    model_records = {}
    validation_records = []
    with TemporaryDirectory(prefix=".training-", dir=ROOT) as directory, threadpool_limits(THREADS):
        staging = Path(directory)
        models = model_specs(xgb, device["selected"], calibration)
        for name, (role, backend, estimator) in models.items():
            start = perf_counter()
            estimator.fit(train[inputs], train[TARGET])
            if backend.startswith("cuda") and not xgb_device(estimator.steps[-1][1]).startswith("cuda"):
                raise RuntimeError(f"{name} left CUDA after the startup probe")
            scores = estimator.predict_proba(validation[inputs])[:, 1]
            overall = metrics(validation[TARGET], scores)
            supported = metrics(validation.loc[known, TARGET], scores[known.to_numpy()])
            artifact = staging / f"{name}.joblib"
            joblib.dump(estimator, artifact, compress=3)
            reloaded = joblib.load(artifact)
            np.testing.assert_allclose(
                reloaded.predict_proba(validation[inputs].iloc[:8])[:, 1], scores[:8],
                rtol=0, atol=1e-12,
            )
            model_records[name] = {
                "path": (MODEL_DIR / artifact.name).relative_to(ROOT).as_posix(),
                "sha256": sha256(artifact),
                "bytes": artifact.stat().st_size,
                "role": role,
                "backend": backend,
                "estimator": type(estimator.steps[-1][1] if hasattr(estimator, "steps") else estimator).__name__,
                "validation": overall,
                "train_known_taxa_validation": supported,
                "fit_and_validation_seconds": round(perf_counter() - start, 3),
            }
            validation_records.append({
                "model": name, "role": role, "backend": backend,
                **overall, **{f"train_known_{key}": value for key, value in supported.items()},
            })
            print(f"{name}: validation ROC-AUC {overall['roc_auc']:.4f}", flush=True)

        comparison = pd.DataFrame(validation_records).sort_values(
            ["train_known_roc_auc", "train_known_brier", "model"],
            ascending=[False, True, True],
        )
        winner = str(comparison.iloc[0]["model"])
        comparison["selected"] = comparison["model"].eq(winner)
        split_file = staging / "split_membership.csv"
        membership.to_csv(split_file, index=False)
        comparison_file = staging / "validation_metrics.csv"
        comparison.to_csv(comparison_file, index=False)
        partition_summary = {}
        for name, rows in data.groupby(membership["split"]):
            partition_summary[name] = {
                "rows": len(rows),
                "presences": int(rows[TARGET].sum()),
                "backgrounds": int(rows[TARGET].eq(0).sum()),
                "groups": int(membership.loc[rows.index, "group"].nunique()),
                "taxa": int(rows[TAXON].nunique()),
                "rows_with_train_known_taxa": int(rows[TAXON].isin(train[TAXON]).sum()),
            }
        manifest = {
            "schema_version": 1,
            "dataset": {"path": DATASET.relative_to(ROOT).as_posix(),
                        "sha256": source_hash, "rows": len(data),
                        "taxa": int(data[TAXON].nunique())},
            "split": {"path": (OUTPUT_DIR / split_file.name).relative_to(ROOT).as_posix(),
                      "sha256": sha256(split_file), "partitions": partition_summary,
                      "method": "grouped draw by observed-presence raster cell and existing pair",
                      "cross_partition_cells": 0, "cross_partition_pairs": 0},
            "features": {"numeric": FEATURES, "categorical": [TAXON]},
            "seed": SEED,
            "target": TARGET,
            "device": device,
            "environment": {"python": platform.python_version(),
                            "scikit_learn": sklearn.__version__, "joblib": joblib.__version__,
                            "numpy": np.__version__, "pandas": pd.__version__},
            "selection": "Maximise train-known-taxon validation ROC-AUC, then minimise Brier score",
            "winner": winner,
            "models": model_records,
        }
        manifest_file = staging / "training_manifest.json"
        manifest_file.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        if sha256(DATASET) != source_hash:
            raise RuntimeError("The processed file changed during training")
        for artifact in staging.glob("*.joblib"):
            artifact.replace(MODEL_DIR / artifact.name)
        split_file.replace(OUTPUT_DIR / split_file.name)
        comparison_file.replace(REPORT_DIR / comparison_file.name)
        manifest_file.replace(OUTPUT_DIR / manifest_file.name)
    print(f"Validation selected {winner}; run Script 14 for held-out evaluation.", flush=True)


if __name__ == "__main__":
    run()
