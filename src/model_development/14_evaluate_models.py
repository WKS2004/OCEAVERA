"""Evaluate the validation-selected model on the saved, grouped holdout."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

ROOT = Path(__file__).resolve().parents[2]
OUTPUTS = ROOT / "outputs/model_development"
REPORTS = ROOT / "reports/model_development"
TRAINING_MANIFEST = OUTPUTS / "training_manifest.json"
TARGET = "presence_background_label"
TAXON = "target_taxon_key"
PERIOD = "analysis_period"
THRESHOLD = 0.5
MIN_TAXON_POSITIVE_GROUPS = 3
BOOTSTRAP_REPLICATES = 500
PERMUTATION_REPLICATES = 10


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verified_path(record: dict, allowed_root: Path) -> Path:
    path = (ROOT / record["path"]).resolve()
    if not path.is_relative_to(allowed_root.resolve()) or not path.is_file():
        raise ValueError(f"Invalid or missing evaluation input: {path}")
    if sha256(path) != record["sha256"]:
        raise ValueError(f"Evaluation input failed its saved checksum: {path.name}")
    return path


def checked_membership(dataset: gpd.GeoDataFrame, split_path: Path) -> gpd.GeoDataFrame:
    membership = pd.read_csv(split_path, dtype={"sample_id": str})
    if not {"sample_id", "split", "group"}.issubset(membership):
        raise ValueError("Split membership lacks sample, partition or group fields")
    membership = membership[["sample_id", "split", "group"]]
    if (
        membership.isna().any().any()
        or not membership["sample_id"].is_unique
        or not dataset["sample_id"].is_unique
        or set(membership["sample_id"]) != set(dataset["sample_id"])
        or set(membership["split"]) != {"train", "validation", "test"}
    ):
        raise ValueError("Split membership must assign every sample once to train, validation or test")
    frame = dataset.drop(columns=["split", "group"], errors="ignore").merge(
        membership, on="sample_id", validate="one_to_one"
    )
    if (
        set(frame[TARGET]) != {0, 1}
        or set(frame.groupby("split")[TARGET].nunique()) != {2}
        or frame[["grid_cell_id", "paired_presence_source_row"]].isna().any().any()
    ):
        raise ValueError("Each split must contain both labels with complete cell and pair lineage")
    for identity in ("group", "grid_cell_id", "paired_presence_source_row"):
        if frame.groupby(identity)["split"].nunique().gt(1).any():
            raise ValueError(f"{identity} crosses evaluation partitions")
    pairing = frame.groupby("paired_presence_source_row").agg(
        labels=(TARGET, "nunique"), rows=(TARGET, "size"), groups=("group", "nunique"),
        taxa=(TAXON, "nunique"), periods=(PERIOD, "nunique")
    )
    if not (
        pairing["labels"].eq(2) & pairing["rows"].eq(2) & pairing["groups"].eq(1)
        & pairing["taxa"].eq(1) & pairing["periods"].eq(1)
    ).all():
        raise ValueError("Each pair must have one presence and one background in the same group")
    positive = frame.loc[frame[TARGET].eq(1)]
    if not (
        positive["integration_source_row"].eq(positive["paired_presence_source_row"]).all()
        and pd.to_numeric(positive["group"], errors="raise").eq(positive["grid_cell_id"]).all()
    ):
        raise ValueError("Evaluation groups must use the paired presence's original raster cell")
    return frame


def comparison_scores(model, features: pd.DataFrame) -> np.ndarray:
    classes = list(model.classes_)
    if len(classes) != 2 or set(classes) != {0, 1}:
        raise ValueError("Selected model must support the two defined comparison labels")
    scores = np.asarray(model.predict_proba(features))[:, classes.index(1)]
    if len(scores) != len(features) or not (np.isfinite(scores) & (scores >= 0) & (scores <= 1)).all():
        raise ValueError("Selected model predicted invalid comparison scores")
    return scores


def support_counts(frame: pd.DataFrame) -> dict:
    return {
        "rows": len(frame),
        "presences": int(frame[TARGET].eq(1).sum()),
        "backgrounds": int(frame[TARGET].eq(0).sum()),
        "groups": int(frame["group"].nunique()),
    }


def evaluate(frame: pd.DataFrame) -> dict:
    counts = support_counts(frame)
    if not counts["presences"] or not counts["backgrounds"]:
        return {**counts, "status": "Both labels required"}
    labels, scores, predicted = frame[TARGET], frame["score"], frame["predicted_label"]
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    return {
        **counts,
        "status": "Measured",
        "roc_auc": float(roc_auc_score(labels, scores)),
        "average_precision": float(average_precision_score(labels, scores)),
        "brier_score": float(brier_score_loss(labels, scores)),
        "log_loss": float(log_loss(labels, scores, labels=[0, 1])),
        "balanced_accuracy": float(balanced_accuracy_score(labels, predicted)),
        "accuracy": float(accuracy_score(labels, predicted)),
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "recall": float(recall_score(labels, predicted)),
        "specificity": float(tn / (tn + fp)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
        "true_negative": int(tn),
        "false_positive": int(fp),
        "false_negative": int(fn),
        "true_positive": int(tp),
    }


def bootstrap_intervals(holdout: pd.DataFrame, seed: int) -> dict:
    labels = holdout[TARGET].to_numpy()
    scores = holdout["score"].to_numpy()
    groups = list(holdout.groupby("group").indices.values())
    rng = np.random.default_rng(seed)
    results = {"roc_auc": [], "average_precision": [], "brier_score": []}
    if len(groups) >= 2:
        for _ in range(BOOTSTRAP_REPLICATES):
            draws = rng.integers(len(groups), size=len(groups))
            rows = np.concatenate([groups[index] for index in draws])
            sampled_y, sampled_score = labels[rows], scores[rows]
            if np.unique(sampled_y).size != 2:
                continue
            results["roc_auc"].append(roc_auc_score(sampled_y, sampled_score))
            results["average_precision"].append(average_precision_score(sampled_y, sampled_score))
            results["brier_score"].append(brier_score_loss(sampled_y, sampled_score))
    return {
        "method": "Percentile bootstrap of paired presence-cell groups in the fixed holdout",
        "seed": seed,
        "replicates_requested": BOOTSTRAP_REPLICATES,
        "replicates_valid": len(results["roc_auc"]),
        "intervals": {
            name: np.percentile(values, [2.5, 97.5]).tolist() if values else None
            for name, values in results.items()
        },
    }


def taxon_metrics(train: pd.DataFrame, holdout: pd.DataFrame) -> pd.DataFrame:
    def positive_groups(frame):
        return frame.loc[frame[TARGET].eq(1)].groupby(TAXON)["group"].nunique()

    train_groups = positive_groups(train)
    test_groups = positive_groups(holdout)
    rows = []
    for taxon, subset in holdout.groupby(TAXON, sort=True):
        train_positive = int(train_groups.get(taxon, 0))
        test_positive = int(test_groups.get(taxon, 0))
        supported = (
            min(train_positive, test_positive) >= MIN_TAXON_POSITIVE_GROUPS
            and subset[TARGET].nunique() == 2
        )
        metrics = evaluate(subset) if supported else {
            **support_counts(subset), "status": "Insufficient independent group support",
        }
        rows.append({
            TAXON: taxon, "train_positive_groups": train_positive,
            "test_positive_groups": test_positive, "metrics_reported": supported, **metrics,
        })
    return pd.DataFrame(rows)


def reliability_table(holdout: pd.DataFrame) -> pd.DataFrame:
    bins = np.minimum(9, np.floor(holdout["score"] * 10).astype(int))
    return (
        holdout.assign(score_bin=bins)
        .groupby("score_bin", as_index=False)
        .agg(rows=(TARGET, "size"), mean_score=("score", "mean"), observed_label_1_fraction=(TARGET, "mean"))
        .assign(bin_lower=lambda table: table["score_bin"] / 10,
                bin_upper=lambda table: (table["score_bin"] + 1) / 10)
    )


def validation_importance(model, validation: pd.DataFrame, features: list[str],
                          numeric: list[str], train_taxa: set, seed: int) -> pd.DataFrame:
    eligible = validation.loc[validation[TAXON].isin(train_taxa)]
    if eligible[TARGET].nunique() < 2:
        raise ValueError("Validation rows for training-supported taxa require both labels")
    x = eligible[features]
    y = eligible[TARGET]
    reference = roc_auc_score(y, comparison_scores(model, x))
    rng = np.random.default_rng(seed)
    rows = []
    for name in numeric:
        permuted = x.copy()
        decreases = []
        values = x[name].to_numpy()
        for _ in range(PERMUTATION_REPLICATES):
            permuted[name] = rng.permutation(values)
            decreases.append(reference - roc_auc_score(y, comparison_scores(model, permuted)))
        rows.append({
            "feature": name, "mean_roc_auc_decrease": float(np.mean(decreases)),
            "sd_roc_auc_decrease": float(np.std(decreases)), "repeats": len(decreases),
            "validation_rows": len(eligible), "unpermuted_validation_roc_auc": float(reference),
        })
    return pd.DataFrame(rows).sort_values("mean_roc_auc_decrease", ascending=False, ignore_index=True)


def plot_diagnostics(holdout: pd.DataFrame, reliability: pd.DataFrame, measured: dict, path: Path) -> None:
    labels, scores = holdout[TARGET], holdout["score"]
    figure, axes = plt.subplots(2, 2, figsize=(9.8, 8), layout="constrained")
    ax = axes[0, 0]
    fpr, tpr, _ = roc_curve(labels, scores)
    ax.plot(fpr, tpr, color="#00677b", label=f"ROC AUC {measured['roc_auc']:.3f}")
    ax.plot([0, 1], [0, 1], color="0.5", linestyle="--", linewidth=1)
    ax.set(xlabel="False positive rate", ylabel="True positive rate", title="ROC")
    ax.legend(loc="lower right")
    ax = axes[0, 1]
    precision, recall, _ = precision_recall_curve(labels, scores)
    ax.step(recall, precision, color="#00677b", where="post",
            label=f"Average precision {measured['average_precision']:.3f}")
    ax.axhline(labels.mean(), color="0.5", linestyle="--", linewidth=1)
    ax.set(xlabel="Recall", ylabel="Precision", title="Precision–recall", ylim=(0, 1.03))
    ax.legend(loc="lower left")
    ax = axes[1, 0]
    ax.plot([0, 1], [0, 1], color="0.5", linestyle="--", linewidth=1)
    ax.plot(reliability["mean_score"], reliability["observed_label_1_fraction"],
            color="#00677b", marker="o")
    ax.set(xlabel="Mean comparison score", ylabel="Fraction labelled observed presence",
           title="Reliability against sampled labels", xlim=(0, 1), ylim=(0, 1))
    ax = axes[1, 1]
    matrix = confusion_matrix(labels, holdout["predicted_label"], labels=[0, 1])
    ax.imshow(matrix, cmap="Blues")
    for row, column in np.ndindex(matrix.shape):
        color = "white" if matrix[row, column] > matrix.max() / 2 else "black"
        ax.text(column, row, str(matrix[row, column]), ha="center", va="center", color=color)
    ax.set_xticks([0, 1], ["Background", "Presence"])
    ax.set_yticks([0, 1], ["Background", "Presence"])
    ax.set(xlabel="Predicted label", ylabel="Dataset label", title=f"Confusion at {THRESHOLD:.1f}")
    figure.suptitle("OCEAVERA held-out model evaluation")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def interpretation(summary: dict, periods: pd.DataFrame, importance: pd.DataFrame) -> str:
    measured = summary["heldout_metrics"]
    support = summary["taxon_support"]
    interval = summary["bootstrap"]["intervals"]["roc_auc"]
    interval_text = f"{interval[0]:.3f} to {interval[1]:.3f}" if interval else "unavailable"
    comparisons = "\n".join(
        f"| {row[PERIOD]} | {row['rows']} | {row['groups']} | {row['roc_auc']:.3f} |"
        if pd.notna(row.get("roc_auc")) else f"| {row[PERIOD]} | {row['rows']} | {row['groups']} | Insufficient labels |"
        for row in periods.to_dict(orient="records")
    )
    strongest = importance.iloc[0]
    return f"""# OCEAVERA model evaluation and interpretation

The validation-selected `{summary['winner']}` model was assessed on **{measured['rows']} rows in {measured['groups']} held-out paired presence-cell groups**. ROC AUC was **{measured['roc_auc']:.3f}** (95% grouped bootstrap interval {interval_text}), average precision was **{measured['average_precision']:.3f}**, and Brier score was **{measured['brier_score']:.3f}**. The fixed {THRESHOLD:.1f} threshold gave balanced accuracy of **{measured['balanced_accuracy']:.3f}**, with {measured['false_positive']} sampled backgrounds classified as presence and {measured['false_negative']} observed presences classified as background.

## Coverage by observation period

| Analysis period | Rows | Paired presence-cell groups | ROC AUC |
| --- | ---: | ---: | ---: |
{comparisons}

The 2020–2026 stratum uses the SSP245 2020 projected environmental slice. Period metrics describe the fixed held-out samples.

## Taxon support and predictor reliance

Of {support['taxa_in_holdout']} taxa in the holdout, {support['taxa_with_reported_metrics']} met the reporting rule of at least {MIN_TAXON_POSITIVE_GROUPS} positive groups in both training and test, with both test labels available. The taxon table retains counts for all held-out taxa and suppresses discrimination metrics where support is insufficient. There are {support['heldout_rows_for_unseen_taxa']} pooled test rows whose taxa have no training records.

On validation rows from taxa present during training, permuting `{strongest['feature']}` gave the largest mean decrease in ROC AUC ({strongest['mean_roc_auc_decrease']:.3f}). This diagnostic describes reliance by the fitted model. Correlated predictors can share or mask that reliance, and shuffling values can create unrealistic combinations.

## Intended use and limits

Use the observed-versus-background score to compare candidate locations under the saved sampling design and only where the taxon and covariate coverage support that comparison. Label 0 is sampled background with unknown true occupancy. The balanced sample ratio and the reliability diagram cannot establish natural prevalence or biological occurrence probabilities. False discoveries and misses above refer to the constructed labels.

Each group keeps a source-presence raster cell and its associated backgrounds together. The holdout tests discrimination within the sampled regional domain. Nearby cells can still occur in different partitions, and the interval reflects the sampled holdout groups rather than transfer to new regions, future conditions or other background definitions. Broad uniform marine backgrounds can retain survey-effort and coastal contrasts even with depth excluded. The collection rectangle does not establish full Sri Lankan maritime-boundary coverage.

For use outside this evidence domain, first check local covariate coverage and taxon support and assess the sensitivity of results to the observation effort and the background definition. A regional or time-forward transfer claim needs independent data matching the proposed use.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    manifest = json.loads(TRAINING_MANIFEST.read_text(encoding="utf-8"))
    manifest_hash = sha256(TRAINING_MANIFEST)
    if manifest["target"] != TARGET:
        raise ValueError("Training manifest uses an unexpected evaluation target")
    winner = manifest["winner"]
    dataset_path = verified_path(manifest["dataset"], ROOT / "data/processed")
    split_path = verified_path(manifest["split"], OUTPUTS)
    model_record = manifest["models"][winner]
    model_path = verified_path(model_record, ROOT / "models/oceavera")
    dataset = gpd.read_parquet(dataset_path)
    if len(dataset) != manifest["dataset"]["rows"] or dataset.crs is None or dataset.crs.to_epsg() != 4326:
        raise ValueError("Evaluation dataset differs from the dataset shape or CRS contract")
    frame = checked_membership(dataset, split_path)
    numeric = manifest["features"]["numeric"]
    features = [*numeric, *manifest["features"]["categorical"]]
    if not numeric or len(set(features)) != len(features) or not set(features).issubset(frame):
        raise ValueError("Evaluation feature list is empty, duplicated or absent from the dataset")
    model = joblib.load(model_path)
    train = frame.loc[frame["split"].eq("train")]
    validation = frame.loc[frame["split"].eq("validation")]
    test = frame.loc[frame["split"].eq("test")].copy()
    train_taxa = set(train[TAXON])
    test["training_supported_taxon"] = test[TAXON].isin(train_taxa)
    test["score"] = comparison_scores(model, test[features])
    test["predicted_label"] = test["score"].ge(THRESHOLD).astype("int8")
    metrics = evaluate(test)
    supported_metrics = evaluate(test.loc[test["training_supported_taxon"]])
    periods = pd.DataFrame([{PERIOD: period, **evaluate(group)}
                            for period, group in test.groupby(PERIOD, sort=True)])
    taxa = taxon_metrics(train, test)
    reliability = reliability_table(test)
    importance = validation_importance(model, validation, features, numeric, train_taxa, manifest["seed"])

    files = {
        "summary": OUTPUTS / "evaluation_summary.json",
        "predictions": OUTPUTS / "heldout_predictions.parquet",
        "report": REPORTS / "evaluation.md",
        "period_metrics": REPORTS / "tables/heldout_by_period.csv",
        "taxon_metrics": REPORTS / "tables/heldout_by_taxon.csv",
        "reliability": REPORTS / "tables/reliability.csv",
        "validation_importance": REPORTS / "tables/validation_permutation_importance.csv",
        "diagnostics": REPORTS / "figures/heldout_diagnostics.png",
    }
    summary = {
        "winner": winner,
        "winning_model": model_record,
        "training_manifest_sha256": manifest_hash,
        "dataset_sha256": manifest["dataset"]["sha256"],
        "split_membership_sha256": manifest["split"]["sha256"],
        "threshold": THRESHOLD,
        "heldout_metrics": metrics,
        "training_supported_heldout_metrics": supported_metrics,
        "bootstrap": bootstrap_intervals(test, manifest["seed"]),
        "taxon_support": {
            "min_positive_groups_in_train_and_test": MIN_TAXON_POSITIVE_GROUPS,
            "taxa_in_dataset": int(frame[TAXON].nunique()),
            "taxa_in_training": len(train_taxa),
            "taxa_in_holdout": len(taxa),
            "taxa_with_reported_metrics": int(taxa["metrics_reported"].sum()),
            "heldout_rows_for_unseen_taxa": int((~test["training_supported_taxon"]).sum()),
        },
        "scope": {
            "model_selection": "Training manifest specifies the winner chosen using validation data",
            "holdout": "New paired presence-cell groups within the sampled domain",
            "target": "Observed presence versus sampled marine background",
            "split_counts": {name: support_counts(part) for name, part in frame.groupby("split")},
            "dataset_point_bounds_wgs84": dataset.total_bounds.tolist(),
            "interpretation": "Comparison scores describe the fixed sampling design. Geographic transfer and occurrence probability require separate evidence.",
        },
        "files": {key: path.relative_to(ROOT).as_posix() for key, path in files.items()},
    }
    for path in files.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    prediction_columns = ["sample_id", TAXON, PERIOD, "grid_cell_id", "group", TARGET,
                          "score", "predicted_label", "training_supported_taxon", "geometry"]
    pending_predictions = files["predictions"].with_name(".heldout_predictions.pending.parquet")
    try:
        test[prediction_columns].to_parquet(
            pending_predictions, index=False, compression="zstd", schema_version="1.1.0"
        )
        restored = gpd.read_parquet(pending_predictions)
        if list(restored.columns) != prediction_columns or restored.crs != test.crs:
            raise ValueError("Held-out prediction publication changed the columns or CRS")
        # Arrow may restore an object-string column as pandas StringDtype.
        # Compare the values in order, independently of the in-memory dtype.
        changed_columns = [
            column for column in prediction_columns if column != "geometry"
            and not np.array_equal(restored[column], test[column])
        ]
        if not np.array_equal(restored.geometry.to_wkb(), test.geometry.to_wkb()):
            changed_columns.append("geometry")
        if changed_columns:
            raise ValueError(f"Held-out prediction publication changed values: {changed_columns}")
        pending_predictions.replace(files["predictions"])
    finally:
        pending_predictions.unlink(missing_ok=True)
    for key, table in [
        ("period_metrics", periods), ("taxon_metrics", taxa),
        ("reliability", reliability), ("validation_importance", importance),
    ]:
        table.to_csv(files[key], index=False)
    plot_diagnostics(test, reliability, metrics, files["diagnostics"])
    files["report"].write_text(interpretation(summary, periods, importance), encoding="utf-8")
    if sha256(TRAINING_MANIFEST) != manifest_hash:
        raise ValueError("Training manifest changed during evaluation")
    verified_path(manifest["dataset"], ROOT / "data/processed")
    verified_path(manifest["split"], OUTPUTS)
    verified_path(model_record, ROOT / "models/oceavera")
    summary["output_sha256"] = {key: sha256(path) for key, path in files.items() if key != "summary"}
    pending_summary = files["summary"].with_suffix(".pending.json")
    try:
        pending_summary.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        pending_summary.replace(files["summary"])
    finally:
        pending_summary.unlink(missing_ok=True)
    print(f"Evaluated {winner}: {metrics['rows']} holdout rows, ROC AUC {metrics['roc_auc']:.4f}, "
          f"average precision {metrics['average_precision']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
