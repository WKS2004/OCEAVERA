"""OCEAVERA - baseline and candidate model training, spatial validation and evaluation.

Input : data/interim/model_preparation/ml_candidates.parquet (produced by script 12)
Output: outputs/model_evaluation/ (metrics, predictions, figures, run metadata)

Protocol (docs/records/2026-10-16-full-population-presence-background-evaluation-plan.md):
  * Fixed spatial train/validation/test partitions from the 'split' column; never re-split.
  * Learned preprocessing (imputation, scaling, one-hot taxon) is fitted inside each training fold only.
  * Hyper-parameters are tuned with cross-validation grouped by 'spatial_block_id' inside TRAIN.
  * Validation chooses model + feature set + decision threshold; TEST is scored once for the selected
    model, the depth-only reference and the dummy baseline (no tuning against test).
  * Scores are relative suitability for presence/background labels, not occurrence probabilities.
Run: python src/modeling/13_train_and_evaluate_models.py [--input PATH] [--out DIR]
                                                          [--expected-sha256 HEX] [--strict]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import warnings
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import sklearn  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.dummy import DummyClassifier  # noqa: E402
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,  # noqa: E402
                             precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GridSearchCV, GroupKFold  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder, StandardScaler  # noqa: E402
from sklearn.svm import SVC  # noqa: E402

SEED = 20261026
TARGET, TAXON, SPLIT, BLOCK = "presence_background_label", "target_taxon_key", "split", "spatial_block_id"
GRID = "grid_cell_id"
PARTITIONS = ("train", "validation", "test")
CORE = ["bio_oracle__thetao_mean__depthsurf", "bio_oracle__so_mean__depthsurf", "bio_oracle__o2_mean__depthsurf",
        "bio_oracle__chl_mean__depthsurf", "bio_oracle__ph_mean__depthsurf", "bio_oracle__bathymetry_mean__benthic"]
ENG = ["eng_water_depth_m", "eng_log1p_water_depth", "eng_temperature_salinity_interaction"]
OPT = ["bio_oracle__no3_mean__depthsurf", "bio_oracle__po4_mean__depthsurf", "bio_oracle__slope__benthic",
       "bio_oracle__mlotst_mean__depthsurf"]
FEATURE_SETS = {"core_six": CORE, "core_plus_engineered": CORE + ENG, "domain_expanded": CORE + ENG + OPT}
DEPTH_ONLY = ["eng_water_depth_m", "eng_log1p_water_depth"]
REQUIRED_COLUMNS = [TARGET, TAXON, SPLIT, BLOCK, GRID] + sorted(set(sum(FEATURE_SETS.values(), [])))
DUMMY = "Dummy baseline"
MISSING_TAXON = "AphiaID:missing"
DEPTH = "eng_water_depth_m"
PERIOD = "analysis_period"
PRESENCE_POLICY = "all presence rows kept, including deep ones; only background rows are restricted"
NEARSHORE_MAX_DEPTH_M = 200.0
NOTE = "Scores are relative suitability for presence/background labels, not occurrence probabilities."


# --------------------------------------------------------------------------- input checks
def check_fingerprint(path: Path, strict: bool, expected: str | None = None) -> str:
    """Return the SHA-256 hex digest of ``path``.

    When ``expected`` is given and differs, print a warning, or exit under ``strict``.
    """
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if expected is not None and digest.lower() != expected.strip().lower():
        msg = f"Input fingerprint mismatch for {Path(path).name}: got {digest}, expected {expected}"
        if strict:
            sys.exit(msg)
        print(f"WARNING: {msg}", file=sys.stderr)
    return digest


def normalise_taxon(values: pd.Series) -> pd.Series:
    """Cast taxon keys to str so one-hot encoding sees one type; missing keys share one fixed label."""
    return values.astype(object).where(values.notna(), MISSING_TAXON).astype(str)


def load_partitions(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split ``df`` on the fixed 'split' column and check the spatial separation of the partitions."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Input is missing required columns: {missing}")
    df = df.copy()
    df[TAXON] = normalise_taxon(df[TAXON])
    parts = {k: df[df[SPLIT] == k].reset_index(drop=True) for k in PARTITIONS}
    empty = [k for k, v in parts.items() if not len(v)]
    if empty:
        raise ValueError(f"Empty partition(s): {empty}")
    single = [k for k in ("validation", "test") if parts[k][TARGET].nunique() < 2]
    if single:
        raise ValueError(f"Partition(s) with a single class cannot be evaluated: {single}")
    for col, what in ((BLOCK, "spatial block"), (GRID, "grid cell")):
        for i, a in enumerate(PARTITIONS):
            for b in PARTITIONS[i + 1:]:
                shared = set(parts[a][col]) & set(parts[b][col])
                if shared:
                    raise ValueError(f"{what} leakage {a}/{b}: {len(shared)} shared '{col}' value(s)")
    return parts


# --------------------------------------------------------------------------- model components
def preprocessor(num, scaled, use_taxon=True):
    steps = [SimpleImputer(strategy="median", keep_empty_features=True)] + ([StandardScaler()] if scaled else [])
    tf = [("num", Pipeline([(f"s{i}", s) for i, s in enumerate(steps)]), num)]
    if use_taxon:
        tf.append(("taxon", OneHotEncoder(handle_unknown="ignore"), [TAXON]))
    return ColumnTransformer(tf)


def model_zoo():
    """name -> (estimator, param_grid, scaled?)"""
    return {
        DUMMY: (DummyClassifier(strategy="prior"), {}, False),
        "Logistic Regression": (LogisticRegression(max_iter=3000, random_state=SEED), {"clf__C": [0.1, 1.0, 10.0]}, True),
        "Random Forest": (RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=-1),
                          {"clf__max_depth": [6, 12, None], "clf__min_samples_leaf": [1, 5]}, False),
        "Gradient Boosting": (GradientBoostingClassifier(n_estimators=200, random_state=SEED),
                              {"clf__learning_rate": [0.05, 0.1], "clf__max_depth": [2, 3]}, False),
        "SVM (RBF)": (SVC(kernel="rbf", random_state=SEED), {"clf__C": [0.5, 1.0, 4.0], "clf__gamma": ["scale"]}, True),
    }


def score(pipe, X):
    if hasattr(pipe, "predict_proba"):
        return pipe.predict_proba(X)[:, 1]
    return pipe.decision_function(X)


def metrics(y, s, thr):
    pred = (s >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    out = dict(roc_auc=roc_auc_score(y, s), pr_auc=average_precision_score(y, s), precision=precision_score(y, pred, zero_division=0),
               recall=recall_score(y, pred, zero_division=0), f1=f1_score(y, pred, zero_division=0), threshold=float(thr),
               tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp), n=int(len(y)))
    return out


def best_threshold(y, s):
    if np.allclose(s, s[0]):
        return float(s[0])
    p, r, t = precision_recall_curve(y, s)
    f = 2 * p[:-1] * r[:-1] / np.clip(p[:-1] + r[:-1], 1e-12, None)
    return float(t[int(np.nanargmax(f))])


def labels(part: pd.DataFrame) -> np.ndarray:
    return part[TARGET].astype(int).to_numpy()


# --------------------------------------------------------------------------- training and selection
def fit_candidate(est, grid: dict, scaled: bool, cols: list[str], train: pd.DataFrame):
    """Fit one model family on TRAIN, tuning with GroupKFold(5) on spatial blocks when a grid is given.

    Returns ``(fitted pipeline, mean CV PR-AUC, best params, number of NaN fold scores, CV PR-AUC std)``.
    The mean and the standard deviation describe the selected grid point across the grouped-block folds;
    both are NaN when no grid is tuned (the dummy baseline).
    """
    pipe = Pipeline([("prep", preprocessor(cols, scaled)), ("clf", clone(est))])
    X, y = train[cols + [TAXON]], labels(train)
    if not grid:
        return pipe.fit(X, y), np.nan, {}, 0, np.nan
    gs = GridSearchCV(pipe, grid, cv=GroupKFold(n_splits=5), scoring="average_precision", n_jobs=1, refit=True)
    gs.fit(X, y, groups=train[BLOCK])
    cv_std = float(gs.cv_results_["std_test_score"][gs.best_index_])
    return gs.best_estimator_, gs.best_score_, gs.best_params_, count_nan_cv(gs.cv_results_), cv_std


def count_nan_cv(cv_results: dict) -> int:
    """Number of NaN per-fold test scores (failed or undefined fits) across the whole grid."""
    keys = [k for k in cv_results if k.startswith("split") and k.endswith("_test_score")]
    return int(sum(np.isnan(np.asarray(cv_results[k], dtype=float)).sum() for k in keys))


def run_comparison(parts: dict[str, pd.DataFrame], feature_sets: dict[str, list[str]],
                   zoo: dict) -> tuple[pd.DataFrame, dict]:
    """Fit every (model, feature set) on TRAIN; score VALIDATION and pick each threshold there."""
    tr, va = parts["train"], parts["validation"]
    yva = labels(va)
    rows, fitted = [], {}
    for fs, cols in feature_sets.items():
        for name, (est, grid, scaled) in zoo.items():
            best, cvscore, params, nan_fits, cv_std = fit_candidate(est, grid, scaled, cols, tr)
            if nan_fits:
                print(f"NOTE: {name} [{fs}] has {nan_fits} NaN cross-validation fold score(s)", flush=True)
            sv = score(best, va[cols + [TAXON]])
            thr = best_threshold(yva, sv)
            m = metrics(yva, sv, thr)
            m.update(model=name, feature_set=fs, cv_pr_auc_train_blocks=cvscore, cv_pr_auc_std=cv_std, nan_cv_fits=nan_fits,
                     best_params=json.dumps(params, default=str))
            rows.append(m)
            fitted[(name, fs)] = (best, cols, thr)
            print(f"{name:20s} {fs:22s} val ROC-AUC={m['roc_auc']:.3f} PR-AUC={m['pr_auc']:.3f} F1={m['f1']:.3f}", flush=True)
    return pd.DataFrame(rows), fitted


def select_model(val: pd.DataFrame) -> tuple[str, str]:
    """Best non-dummy (model, feature set) on validation by PR-AUC, then ROC-AUC."""
    cand = val[val.model != DUMMY].sort_values(["pr_auc", "roc_auc"], ascending=False)
    if cand.empty:
        raise ValueError("No non-dummy candidate to select")
    sel = cand.iloc[0]
    return sel.model, sel.feature_set


def fit_depth_reference(parts: dict[str, pd.DataFrame]):
    """Depth-only logistic regression (no taxon) fitted on TRAIN; threshold chosen on VALIDATION."""
    tr, va = parts["train"], parts["validation"]
    dp = Pipeline([("prep", preprocessor(DEPTH_ONLY, True, use_taxon=False)), ("clf", LogisticRegression(max_iter=3000))])
    dp.fit(tr[DEPTH_ONLY], labels(tr))
    return dp, best_threshold(labels(va), score(dp, va[DEPTH_ONLY]))


# --------------------------------------------------------------------------- held-out evaluation
def evaluate_test(te: pd.DataFrame, entries: list[tuple[str, np.ndarray, float]], selected_has_proba: bool) -> pd.DataFrame:
    """Metrics on TEST for already-computed score vectors (each scored once)."""
    yte = labels(te)
    rows = []
    for label, s, t in entries:
        m = metrics(yte, s, t)
        m["model"] = label
        use_brier = label.startswith(("Dummy", "Depth")) or selected_has_proba
        m["brier"] = brier_score_loss(yte, np.clip(s, 0, 1)) if use_brier else np.nan
        rows.append(m)
    return pd.DataFrame(rows)


def block_bootstrap(y: np.ndarray, s_a: np.ndarray, s_b: np.ndarray | None, blocks: np.ndarray,
                    n: int = 500, seed: int = SEED) -> dict:
    """Spatial-block bootstrap of ROC-AUC and PR-AUC for ``s_a``, with an optional paired PR-AUC difference.

    Whole spatial blocks are resampled with replacement. A resample holding a single class is skipped, so
    ``bootstrap_n`` is the number of kept resamples (CIs are NaN and ``bootstrap_n`` is 0 when none is kept).
    When ``s_b`` is given, ``pr_auc_diff_vs_ref_ci95`` is the 95% interval of PR-AUC(``s_a``) minus
    PR-AUC(``s_b``) computed on the same resampled rows; the key is omitted when ``s_b`` is None.
    This describes already-scored predictions; it plays no part in model selection.
    """
    y, s_a, blocks = np.asarray(y), np.asarray(s_a), np.asarray(blocks)
    s_b = None if s_b is None else np.asarray(s_b)
    rng = np.random.default_rng(seed)
    uniq = pd.unique(blocks)
    members = {b: np.flatnonzero(blocks == b) for b in uniq}
    boots = []
    for _ in range(n):
        pick = rng.choice(uniq, len(uniq))
        idx = np.concatenate([members[b] for b in pick])
        if len(set(y[idx])) < 2:
            continue
        pr_a = average_precision_score(y[idx], s_a[idx])
        row = [roc_auc_score(y[idx], s_a[idx]), pr_a]
        if s_b is not None:
            row.append(pr_a - average_precision_score(y[idx], s_b[idx]))
        boots.append(row)
    keys = ["roc_auc_ci95", "pr_auc_ci95"] + (["pr_auc_diff_vs_ref_ci95"] if s_b is not None else [])
    if not boots:
        out = {k: [np.nan, np.nan] for k in keys}
    else:
        b = np.array(boots)
        out = {k: np.percentile(b[:, i], [2.5, 97.5]).tolist() for i, k in enumerate(keys)}
    out["bootstrap_n"] = len(boots)
    return out


def bootstrap_uncertainty(y: np.ndarray, s: np.ndarray, blocks: np.ndarray, n: int = 500, seed: int = SEED) -> dict:
    """Unpaired form of :func:`block_bootstrap` (ROC-AUC and PR-AUC intervals for one score vector)."""
    return block_bootstrap(y, s, None, blocks, n=n, seed=seed)


def nearshore_partitions(parts: dict[str, pd.DataFrame], max_depth_m: float = NEARSHORE_MAX_DEPTH_M
                         ) -> dict[str, pd.DataFrame]:
    """Drop BACKGROUND rows deeper than ``max_depth_m`` in every partition; keep every presence row.

    A background row whose ``eng_water_depth_m`` is NaN cannot be shown to be nearshore, so it is treated
    conservatively as not nearshore and dropped. Raises ``ValueError`` if any reduced partition is left
    with a single class.
    """
    reduced = {}
    for k in PARTITIONS:
        p = parts[k]
        keep = (p[TARGET].astype(int) == 1) | (p[DEPTH].notna() & (p[DEPTH] <= max_depth_m))
        reduced[k] = p[keep].reset_index(drop=True)
    single = [k for k, v in reduced.items() if v[TARGET].nunique() < 2]
    if single:
        raise ValueError(f"Nearshore sensitivity (backgrounds <= {max_depth_m:g} m) leaves a single class in: {single}")
    return reduced


def nearshore_sensitivity(parts: dict[str, pd.DataFrame], model_name: str, feature_set: str, zoo: dict,
                          max_depth_m: float = NEARSHORE_MAX_DEPTH_M) -> pd.DataFrame:
    """Robustness check: refit on nearshore-restricted backgrounds and score the reduced TEST once.

    Uses :func:`nearshore_partitions` (background rows with NaN depth are dropped). The selected model
    family is refitted with its own grid (GroupKFold on spatial blocks inside the reduced TRAIN), its
    threshold is chosen on the reduced VALIDATION, and the reduced TEST is scored once; the depth-only
    reference is treated the same way. The result is reported beside the main result and never feeds
    back into model selection.
    """
    reduced = nearshore_partitions(parts, max_depth_m)
    va, te = reduced["validation"], reduced["test"]
    yva, yte = labels(va), labels(te)
    est, grid, scaled = zoo[model_name]
    cols = FEATURE_SETS[feature_set]
    best, _, params, _, _ = fit_candidate(est, grid, scaled, cols, reduced["train"])
    thr = best_threshold(yva, score(best, va[cols + [TAXON]]))
    dp, dthr = fit_depth_reference(reduced)
    counts = {}
    for k in PARTITIONS:
        y = labels(reduced[k])
        counts[f"kept_{k}_presence"] = int((y == 1).sum())
        counts[f"kept_{k}_background"] = int((y == 0).sum())
        counts[f"dropped_{k}_background"] = int((labels(parts[k]) == 0).sum() - (y == 0).sum())
    rows = []
    for label, fs, s, t_, prm in (("selected model", feature_set, score(best, te[cols + [TAXON]]), thr, params),
                                  ("depth-only reference", "depth_only", score(dp, te[DEPTH_ONLY]), dthr, {})):
        m = metrics(yte, s, t_)
        rows.append(dict(analysis="nearshore_backgrounds", row=label, model=model_name if label == "selected model"
                         else "Logistic Regression (depth only)", feature_set=fs, max_depth_m=float(max_depth_m),
                         background_nan_depth="dropped",
                         presence_rows_policy=PRESENCE_POLICY, **m, best_params=json.dumps(prm, default=str), **counts))
    return pd.DataFrame(rows)


def _group_metrics(y: np.ndarray, s: np.ndarray, thr: float) -> dict:
    n, n_pos = len(y), int((y == 1).sum())
    if n == 0:
        return dict(n=0, n_presence=0, precision=np.nan, recall=np.nan, f1=np.nan, roc_auc=np.nan)
    pred = (s >= thr).astype(int)
    return dict(n=int(n), n_presence=n_pos, precision=precision_score(y, pred, zero_division=0),
                recall=recall_score(y, pred, zero_division=0) if n_pos else np.nan,
                f1=f1_score(y, pred, zero_division=0) if n_pos else np.nan,
                roc_auc=roc_auc_score(y, s) if 0 < n_pos < n else np.nan)


def error_breakdown(te: pd.DataFrame, y: np.ndarray, s: np.ndarray, thr: float, seen_taxa: set[str]) -> pd.DataFrame:
    """Test-set error patterns by ``analysis_period`` and by whether the row's taxon occurs in TRAIN.

    Background rows take the flag of their own ``target_taxon_key``. Both ``taxon_seen_in_train`` values are
    always reported (n = 0 and NaN metrics if a group is empty). ROC-AUC is NaN for a single-class group;
    recall and F1 are NaN for a group with no presence row.
    """
    y, s = np.asarray(y), np.asarray(s)
    rows = []
    if PERIOD in te.columns:
        period = te[PERIOD].astype(object).where(te[PERIOD].notna(), "missing").astype(str).to_numpy()
        for v in sorted(set(period)):
            mask = period == v
            rows.append(dict(group=PERIOD, value=v, **_group_metrics(y[mask], s[mask], thr)))
    seen = normalise_taxon(te[TAXON]).isin(set(seen_taxa)).to_numpy()
    for v in (True, False):
        mask = seen == v
        rows.append(dict(group="taxon_seen_in_train", value=v, **_group_metrics(y[mask], s[mask], thr)))
    return pd.DataFrame(rows, columns=["group", "value", "n", "n_presence", "precision", "recall", "f1", "roc_auc"])


def validation_importance(pipe, va: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    pi = permutation_importance(pipe, va[cols + [TAXON]], labels(va), scoring="average_precision",
                                n_repeats=20, random_state=SEED, n_jobs=1)
    return pd.DataFrame({"feature": cols + [TAXON], "importance_mean": pi.importances_mean,
                         "importance_std": pi.importances_std}).sort_values("importance_mean", ascending=False)


# --------------------------------------------------------------------------- figures
def plot_roc_pr(y, curves: list[tuple[str, np.ndarray]], path: Path) -> None:
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6), dpi=170)
    for lab, s in curves:
        f, t_, _ = roc_curve(y, s); ax[0].plot(f, t_, label=lab)
        p, r, _ = precision_recall_curve(y, s); ax[1].plot(r, p, label=lab)
    ax[0].plot([0, 1], [0, 1], "k:", lw=.8)
    ax[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC (test)")
    ax[1].set(xlabel="Recall", ylabel="Precision", title="Precision–Recall (test)")
    ax[0].legend(fontsize=7)
    plt.tight_layout(); plt.savefig(path); plt.close(fig)


def plot_confusion(y, s, thr, path: Path) -> None:
    cm = confusion_matrix(y, (s >= thr).astype(int), labels=[0, 1])
    fig, ax = plt.subplots(figsize=(3.4, 3), dpi=170); ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, int(v), ha="center", va="center")
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["background", "presence"], yticklabels=["background", "presence"],
           xlabel="Predicted", ylabel="Actual", title="Confusion matrix (test)")
    plt.tight_layout(); plt.savefig(path); plt.close(fig)


def plot_importance(imp: pd.DataFrame, path: Path) -> None:
    top = imp.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 3.4), dpi=170)
    ax.barh(top.feature.str.replace("bio_oracle__", "").str.replace("__", " "), top.importance_mean, xerr=top.importance_std)
    ax.set(xlabel="Drop in PR-AUC when permuted (validation)", title="Permutation importance")
    plt.tight_layout(); plt.savefig(path); plt.close(fig)


# --------------------------------------------------------------------------- suitability outputs
LAT, LON = "raster_cell_center_latitude", "raster_cell_center_longitude"
SUITABILITY_COLUMNS = ["sample_id", "split", "analysis_period", TAXON, LAT, LON, "label", "relative_suitability"]
SUITABILITY_NOTE = ("Relative suitability, not occurrence probability. For models without probability output, "
                    "relative suitability is the average rank (/n) of the decision score pooled over the validation "
                    "and test rows, so a value depends on the other rows and is not comparable across runs. It is an "
                    "ordering, not a calibrated probability.")
SUITABILITY_CBAR = "Relative suitability (not occurrence probability)"


def to_relative_suitability(raw: np.ndarray, has_proba: bool) -> tuple[np.ndarray, str]:
    """Map scores to [0, 1]: probabilities are kept, decision scores are rank-normalised (average ranks / n)."""
    raw = np.asarray(raw, dtype=float)
    if has_proba:
        return np.clip(raw, 0.0, 1.0), "probability_output"
    from scipy.stats import rankdata
    return rankdata(raw, method="average") / len(raw), "rank"


def suitability_table(pipe, cols: list[str], va: pd.DataFrame, te: pd.DataFrame, ste: np.ndarray
                      ) -> tuple[pd.DataFrame, str]:
    """Held-out (validation and test) relative-suitability rows from the already-fitted selected model.

    Test rows reuse the existing test scores `ste`; validation rows are scored by the same fitted model. For the
    rank transform, ranks are computed over the pooled validation and test scores so both share one scale.
    """
    sva = score(pipe, va[cols + [TAXON]])
    raw = np.concatenate([np.asarray(sva, dtype=float), np.asarray(ste, dtype=float)])
    rel, transform = to_relative_suitability(raw, hasattr(pipe, "predict_proba"))
    parts = []
    for name, df in (("validation", va), ("test", te)):
        parts.append(pd.DataFrame({
            "sample_id": df["sample_id"].to_numpy() if "sample_id" in df else np.arange(len(df)),
            "split": name,
            "analysis_period": df[PERIOD].to_numpy() if PERIOD in df else np.nan,
            TAXON: df[TAXON].to_numpy(),
            LAT: df[LAT].to_numpy() if LAT in df else np.nan,
            LON: df[LON].to_numpy() if LON in df else np.nan,
            "label": labels(df)}))
    table = pd.concat(parts, ignore_index=True)
    table["relative_suitability"] = rel
    return table[SUITABILITY_COLUMNS], transform


def plot_suitability_map(table: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=170, sharex=True, sharey=True)
    pts = None
    for ax, name in zip(axes, ("validation", "test")):
        sub = table[table["split"] == name].dropna(subset=[LAT, LON])
        for lab, marker, edge, text in ((0, "o", "none", "background"), (1, "^", "black", "presence")):
            g = sub[sub["label"] == lab]
            pts = ax.scatter(g[LON], g[LAT], c=g["relative_suitability"], cmap="viridis", vmin=0, vmax=1, s=22,
                             marker=marker, edgecolors=edge, linewidths=0.6, label=f"{text} (n={len(g)})")
        ax.set(title=f"{name.capitalize()} rows", xlabel="Longitude (degrees, EPSG:4326)")
        ax.legend(fontsize=7, loc="best")
    axes[0].set_ylabel("Latitude (degrees, EPSG:4326)")
    fig.suptitle("Held-out rows only: relative suitability for presence/background labels", fontsize=10)
    if pts is not None:
        fig.colorbar(pts, ax=list(axes), label=SUITABILITY_CBAR)
    fig.savefig(path); plt.close(fig)


# --------------------------------------------------------------------------- entry point
def parse_args(argv: list[str] | None):
    root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description="Train, validate and evaluate OCEAVERA presence/background models.")
    ap.add_argument("--input", default=str(root / "data/interim/model_preparation/ml_candidates.parquet"))
    ap.add_argument("--out", default=str(root / "outputs/model_evaluation"))
    ap.add_argument("--expected-sha256", default=None, help="Expected SHA-256 of the input file (optional).")
    ap.add_argument("--strict", action="store_true", help="Exit instead of warning on a fingerprint mismatch.")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    a = parse_args(argv)
    src = Path(a.input)
    digest = check_fingerprint(src, a.strict, a.expected_sha256)
    try:
        parts = load_partitions(pd.read_parquet(src))
    except ValueError as exc:
        sys.exit(str(exc))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        _evaluate(parts, out, src, digest, a.expected_sha256)


def _evaluate(parts: dict[str, pd.DataFrame], out: Path, src: Path, digest: str, expected: str | None) -> None:
    va, te = parts["validation"], parts["test"]
    yte = labels(te)
    zoo = model_zoo()
    val, fitted = run_comparison(parts, FEATURE_SETS, zoo)
    val.to_csv(out / "validation_metrics.csv", index=False)
    # model selection on validation only (the dummy baseline is excluded)
    sel_key = select_model(val)
    sel = val[(val.model == sel_key[0]) & (val.feature_set == sel_key[1])].iloc[0]
    best, cols, thr = fitted[sel_key]
    dp, dthr = fit_depth_reference(parts)
    dummy, _, dthr0 = fitted[(DUMMY, "core_six")]
    # ---- TEST: scored once ----
    ste = score(best, te[cols + [TAXON]])
    sdp = score(dp, te[DEPTH_ONLY])
    test = evaluate_test(te, [(f"{sel.model} [{sel.feature_set}] (selected)", ste, thr),
                              ("Depth-only reference (logistic regression)", sdp, dthr),
                              (DUMMY, score(dummy, te[CORE + [TAXON]]), dthr0)],
                         selected_has_proba=hasattr(best, "predict_proba"))
    test.to_csv(out / "test_metrics.csv", index=False)
    # descriptions of the already-scored TEST predictions (no influence on selection)
    ci = block_bootstrap(yte, ste, sdp, te[BLOCK].to_numpy())
    seen_taxa = set(normalise_taxon(parts["train"][TAXON]))
    error_breakdown(te, yte, ste, thr, seen_taxa).to_csv(out / "test_errors_by_group.csv", index=False)
    try:
        sens = nearshore_sensitivity(parts, sel.model, sel.feature_set, zoo)
        sens.to_csv(out / "sensitivity_nearshore_metrics.csv", index=False)
        sens_meta = dict(status="completed", max_depth_m=NEARSHORE_MAX_DEPTH_M, background_nan_depth="dropped",
                         presence_rows_policy=PRESENCE_POLICY, file="sensitivity_nearshore_metrics.csv")
    except ValueError as exc:
        print(f"WARNING: nearshore sensitivity skipped: {exc}", file=sys.stderr)
        sens_meta = dict(status="skipped", reason=str(exc), max_depth_m=NEARSHORE_MAX_DEPTH_M)
    imp = validation_importance(best, va, cols)
    imp.to_csv(out / "permutation_importance_validation.csv", index=False)
    pd.DataFrame({"sample_id": te.get("sample_id", pd.Series(range(len(te)))), "label": yte, "score": ste,
                  "split": "test"}).to_csv(out / "test_predictions.csv", index=False)
    plot_roc_pr(yte, [("Selected model", ste), ("Depth-only reference", sdp)], out / "test_roc_pr.png")
    plot_confusion(yte, ste, thr, out / "test_confusion_matrix.png")
    plot_importance(imp, out / "permutation_importance.png")
    suit, transform = suitability_table(best, cols, va, te, ste)
    suit.to_csv(out / "suitability_predictions.csv", index=False)
    plot_suitability_map(suit, out / "suitability_map.png")
    suit_meta = dict(files=["suitability_predictions.csv", "suitability_map.png"], score_transform=transform,
                     rows={k: int((suit["split"] == k).sum()) for k in ("validation", "test")},
                     partitions="validation and test only (out-of-sample); no train rows",
                     rank_scope=("pooled validation+test" if transform == "rank"
                                 else "not applicable (probability output)"),
                     note=SUITABILITY_NOTE)
    meta = dict(script=Path(__file__).name, seed=SEED, input=str(src.name), input_sha256=digest,
                input_sha256_expected=expected,
                rows={k: len(v) for k, v in parts.items()},
                selected=dict(model=sel.model, feature_set=sel.feature_set, threshold=float(thr), best_params=sel.best_params),
                test_uncertainty=dict(ci, reference="Depth-only reference (logistic regression)",
                                      method="spatial-block bootstrap on TEST; paired PR-AUC difference selected minus reference"),
                test_taxa_seen_in_train=int(normalise_taxon(te[TAXON]).isin(seen_taxa).sum()),
                nearshore_sensitivity=sens_meta,
                suitability_output=suit_meta,
                versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, pandas=pd.__version__, numpy=np.__version__),
                note=NOTE + " Test partition scored once.")
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    print("\nSelected on validation:", sel_key)
    print(test[["model", "roc_auc", "pr_auc", "precision", "recall", "f1"]].to_string(index=False))
    print(ci)


if __name__ == "__main__":
    main()
