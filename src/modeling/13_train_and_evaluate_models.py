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

    Returns ``(fitted pipeline, mean CV PR-AUC or NaN, best params, number of NaN fold scores)``.
    """
    pipe = Pipeline([("prep", preprocessor(cols, scaled)), ("clf", clone(est))])
    X, y = train[cols + [TAXON]], labels(train)
    if not grid:
        return pipe.fit(X, y), np.nan, {}, 0
    gs = GridSearchCV(pipe, grid, cv=GroupKFold(n_splits=5), scoring="average_precision", n_jobs=1, refit=True)
    gs.fit(X, y, groups=train[BLOCK])
    return gs.best_estimator_, gs.best_score_, gs.best_params_, count_nan_cv(gs.cv_results_)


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
            best, cvscore, params, nan_fits = fit_candidate(est, grid, scaled, cols, tr)
            if nan_fits:
                print(f"NOTE: {name} [{fs}] has {nan_fits} NaN cross-validation fold score(s)", flush=True)
            sv = score(best, va[cols + [TAXON]])
            thr = best_threshold(yva, sv)
            m = metrics(yva, sv, thr)
            m.update(model=name, feature_set=fs, cv_pr_auc_train_blocks=cvscore, nan_cv_fits=nan_fits,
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


def bootstrap_uncertainty(y: np.ndarray, s: np.ndarray, blocks: np.ndarray, n: int = 500, seed: int = SEED) -> dict:
    """Spatial-block bootstrap of ROC-AUC and PR-AUC; single-class resamples are skipped."""
    rng = np.random.default_rng(seed)
    uniq = pd.unique(blocks)
    boots = []
    for _ in range(n):
        pick = rng.choice(uniq, len(uniq))
        idx = np.concatenate([np.flatnonzero(blocks == b) for b in pick])
        if len(set(y[idx])) == 2:
            boots.append((roc_auc_score(y[idx], s[idx]), average_precision_score(y[idx], s[idx])))
    if not boots:
        return {"roc_auc_ci95": [np.nan, np.nan], "pr_auc_ci95": [np.nan, np.nan], "bootstrap_n": 0}
    b = np.array(boots)
    return {"roc_auc_ci95": np.percentile(b[:, 0], [2.5, 97.5]).tolist(),
            "pr_auc_ci95": np.percentile(b[:, 1], [2.5, 97.5]).tolist(), "bootstrap_n": len(b)}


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
    val, fitted = run_comparison(parts, FEATURE_SETS, model_zoo())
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
    ci = bootstrap_uncertainty(yte, ste, te[BLOCK].to_numpy())
    imp = validation_importance(best, va, cols)
    imp.to_csv(out / "permutation_importance_validation.csv", index=False)
    pd.DataFrame({"sample_id": te.get("sample_id", pd.Series(range(len(te)))), "label": yte, "score": ste,
                  "split": "test"}).to_csv(out / "test_predictions.csv", index=False)
    plot_roc_pr(yte, [("Selected model", ste), ("Depth-only reference", sdp)], out / "test_roc_pr.png")
    plot_confusion(yte, ste, thr, out / "test_confusion_matrix.png")
    plot_importance(imp, out / "permutation_importance.png")
    meta = dict(script=Path(__file__).name, seed=SEED, input=str(src.name), input_sha256=digest,
                input_sha256_expected=expected,
                rows={k: len(v) for k, v in parts.items()},
                selected=dict(model=sel.model, feature_set=sel.feature_set, threshold=float(thr), best_params=sel.best_params),
                test_uncertainty=ci,
                versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, pandas=pd.__version__, numpy=np.__version__),
                note=NOTE + " Test partition scored once.")
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    print("\nSelected on validation:", sel_key)
    print(test[["model", "roc_auc", "pr_auc", "precision", "recall", "f1"]].to_string(index=False))
    print(ci)


if __name__ == "__main__":
    main()
