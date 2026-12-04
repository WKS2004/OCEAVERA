"""OCEAVERA - baseline and candidate model training, spatial validation and evaluation.

Input : data/interim/model_preparation/ml_candidates.parquet (2,308 rows; produced by script 12)
Output: outputs/model_evaluation/ (metrics, predictions, figures, run metadata)

Protocol (docs/records/2026-10-16-full-population-presence-background-evaluation-plan.md):
  * Fixed spatial train/validation/test partitions from the 'split' column; never re-split.
  * Learned preprocessing (imputation, scaling, one-hot taxon) is fitted inside each training fold only.
  * Hyper-parameters are tuned with cross-validation grouped by 'spatial_block_id' inside TRAIN.
  * Validation chooses model + feature set + decision threshold; TEST is scored once for the selected
    model, the depth-only reference and the dummy baseline (no tuning against test).
  * Scores are relative suitability for presence/background labels, not occurrence probabilities.
Run: python src/modeling/13_train_and_evaluate_models.py [--input PATH] [--out DIR]
"""
from __future__ import annotations
import argparse, hashlib, json, platform, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score, roc_curve, brier_score_loss)
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
try:
    from xgboost import XGBClassifier
except Exception:  # optional
    XGBClassifier = None

SEED = 20261026
TARGET, TAXON, SPLIT, BLOCK = "presence_background_label", "target_taxon_key", "split", "spatial_block_id"
CORE = ["bio_oracle__thetao_mean__depthsurf", "bio_oracle__so_mean__depthsurf", "bio_oracle__o2_mean__depthsurf",
        "bio_oracle__chl_mean__depthsurf", "bio_oracle__ph_mean__depthsurf", "bio_oracle__bathymetry_mean__benthic"]
ENG = ["eng_water_depth_m", "eng_log1p_water_depth", "eng_temperature_salinity_interaction"]
OPT = ["bio_oracle__no3_mean__depthsurf", "bio_oracle__po4_mean__depthsurf", "bio_oracle__slope__benthic",
       "bio_oracle__mlotst_mean__depthsurf"]
FEATURE_SETS = {"core_six": CORE, "core_plus_engineered": CORE + ENG, "domain_expanded": CORE + ENG + OPT}
DEPTH_ONLY = ["eng_water_depth_m", "eng_log1p_water_depth"]


def preprocessor(num, scaled, use_taxon=True):
    steps = [SimpleImputer(strategy="median", keep_empty_features=True)] + ([StandardScaler()] if scaled else [])
    tf = [("num", Pipeline([(f"s{i}", s) for i, s in enumerate(steps)]), num)]
    if use_taxon:
        tf.append(("taxon", OneHotEncoder(handle_unknown="ignore"), [TAXON]))
    return ColumnTransformer(tf)


def model_zoo():
    """name -> (estimator, param_grid, scaled?)"""
    zoo = {
        "Dummy baseline": (DummyClassifier(strategy="prior"), {}, False),
        "Logistic Regression": (LogisticRegression(max_iter=3000, random_state=SEED), {"clf__C": [0.1, 1.0, 10.0]}, True),
        "Random Forest": (RandomForestClassifier(n_estimators=300, random_state=SEED, n_jobs=-1),
                          {"clf__max_depth": [6, 12, None], "clf__min_samples_leaf": [1, 5]}, False),
        "Gradient Boosting": (GradientBoostingClassifier(n_estimators=200, random_state=SEED),
                              {"clf__learning_rate": [0.05, 0.1], "clf__max_depth": [2, 3]}, False),
        "SVM (RBF)": (SVC(kernel="rbf", random_state=SEED), {"clf__C": [0.5, 1.0, 4.0], "clf__gamma": ["scale"]}, True),
    }
    if XGBClassifier is not None:
        zoo["XGBoost"] = (XGBClassifier(n_estimators=300, eval_metric="logloss", random_state=SEED, n_jobs=2, verbosity=0),
                          {"clf__max_depth": [2, 4], "clf__learning_rate": [0.05, 0.1]}, False)
    return zoo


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


def main():
    ap = argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[2]
    ap.add_argument("--input", default=str(root / "data/interim/model_preparation/ml_candidates.parquet"))
    ap.add_argument("--out", default=str(root / "outputs/model_evaluation"))
    a = ap.parse_args()
    warnings.filterwarnings("ignore")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    src = Path(a.input)
    df = pd.read_parquet(src)
    need = [TARGET, TAXON, SPLIT, BLOCK] + sorted(set(sum(FEATURE_SETS.values(), [])))
    miss = [c for c in need if c not in df.columns]
    if miss:
        sys.exit(f"Input is missing required columns: {miss}")
    parts = {k: df[df[SPLIT] == k].reset_index(drop=True) for k in ("train", "validation", "test")}
    assert all(len(v) for v in parts.values()), "empty partition"
    assert not (set(parts["train"][BLOCK]) & set(parts["test"][BLOCK])), "spatial block leakage train/test"
    assert not (set(parts["train"][BLOCK]) & set(parts["validation"][BLOCK])), "spatial block leakage train/validation"
    tr, va, te = parts["train"], parts["validation"], parts["test"]
    ytr, yva, yte = (p[TARGET].astype(int).to_numpy() for p in (tr, va, te))
    cv = GroupKFold(n_splits=5)
    rows, fitted = [], {}
    for fs, cols in FEATURE_SETS.items():
        for name, (est, grid, scaled) in model_zoo().items():
            pipe = Pipeline([("prep", preprocessor(cols, scaled)), ("clf", clone(est))])
            if grid:
                gs = GridSearchCV(pipe, grid, cv=cv, scoring="average_precision", n_jobs=1, refit=True)
                gs.fit(tr[cols + [TAXON]], ytr, groups=tr[BLOCK])
                best, cvscore, params = gs.best_estimator_, gs.best_score_, gs.best_params_
            else:
                best = pipe.fit(tr[cols + [TAXON]], ytr); cvscore, params = np.nan, {}
            sv = score(best, va[cols + [TAXON]]); thr = best_threshold(yva, sv)
            m = metrics(yva, sv, thr)
            m.update(model=name, feature_set=fs, cv_pr_auc_train_blocks=cvscore, best_params=json.dumps(params, default=str))
            rows.append(m); fitted[(name, fs)] = (best, cols, thr)
            print(f"{name:20s} {fs:22s} val ROC-AUC={m['roc_auc']:.3f} PR-AUC={m['pr_auc']:.3f} F1={m['f1']:.3f}", flush=True)
    val = pd.DataFrame(rows)
    val.to_csv(out / "validation_metrics.csv", index=False)
    # model selection on validation only (exclude the dummy baseline)
    cand = val[val.model != "Dummy baseline"].sort_values(["pr_auc", "roc_auc"], ascending=False)
    sel = cand.iloc[0]; sel_key = (sel.model, sel.feature_set)
    best, cols, thr = fitted[sel_key]
    # depth-only reference (logistic regression, no taxon) tuned on train blocks, threshold from validation
    dp = Pipeline([("prep", preprocessor(DEPTH_ONLY, True, use_taxon=False)), ("clf", LogisticRegression(max_iter=3000))])
    dp.fit(tr[DEPTH_ONLY], ytr); dthr = best_threshold(yva, score(dp, va[DEPTH_ONLY]))
    dummy, _, dthr0 = fitted[("Dummy baseline", "core_six")]
    # ---- TEST: scored once ----
    ste = score(best, te[cols + [TAXON]])
    test_rows = []
    for label, s, t in [(f"{sel.model} [{sel.feature_set}] (selected)", ste, thr),
                        ("Depth-only reference (logistic regression)", score(dp, te[DEPTH_ONLY]), dthr),
                        ("Dummy baseline", score(dummy, te[CORE + [TAXON]]), dthr0)]:
        m = metrics(yte, s, t); m["model"] = label; m["brier"] = brier_score_loss(yte, np.clip(s, 0, 1)) if label.startswith(("Dummy", "Depth")) or hasattr(best, "predict_proba") else np.nan
        test_rows.append(m)
    test = pd.DataFrame(test_rows); test.to_csv(out / "test_metrics.csv", index=False)
    # spatial-block bootstrap of the test PR-AUC/ROC-AUC (uncertainty)
    rng = np.random.default_rng(SEED); blocks = te[BLOCK].unique(); boots = []
    for _ in range(500):
        pick = rng.choice(blocks, len(blocks)); idx = np.concatenate([np.flatnonzero(te[BLOCK].to_numpy() == b) for b in pick])
        if len(set(yte[idx])) == 2: boots.append((roc_auc_score(yte[idx], ste[idx]), average_precision_score(yte[idx], ste[idx])))
    b = np.array(boots); ci = {"roc_auc_ci95": np.percentile(b[:, 0], [2.5, 97.5]).tolist(), "pr_auc_ci95": np.percentile(b[:, 1], [2.5, 97.5]).tolist(), "bootstrap_n": len(b)}
    # permutation importance on validation (selected model)
    pi = permutation_importance(best, va[cols + [TAXON]], yva, scoring="average_precision", n_repeats=20, random_state=SEED, n_jobs=1)
    imp = pd.DataFrame({"feature": cols + [TAXON], "importance_mean": pi.importances_mean, "importance_std": pi.importances_std}).sort_values("importance_mean", ascending=False)
    imp.to_csv(out / "permutation_importance_validation.csv", index=False)
    pd.DataFrame({"sample_id": te.get("sample_id", pd.Series(range(len(te)))), "label": yte, "score": ste, "split": "test"}).to_csv(out / "test_predictions.csv", index=False)
    # figures
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6), dpi=170)
    for lab, s in [("Selected model", ste), ("Depth-only reference", score(dp, te[DEPTH_ONLY]))]:
        f, t_, _ = roc_curve(yte, s); ax[0].plot(f, t_, label=lab)
        p, r, _ = precision_recall_curve(yte, s); ax[1].plot(r, p, label=lab)
    ax[0].plot([0, 1], [0, 1], "k:", lw=.8); ax[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC (test)"); ax[1].set(xlabel="Recall", ylabel="Precision", title="Precision–Recall (test)"); ax[0].legend(fontsize=7)
    plt.tight_layout(); plt.savefig(out / "test_roc_pr.png"); plt.close()
    cm = confusion_matrix(yte, (ste >= thr).astype(int), labels=[0, 1])
    fig, ax = plt.subplots(figsize=(3.4, 3), dpi=170); ax.imshow(cm, cmap="Blues")
    for (i, j), v in np.ndenumerate(cm): ax.text(j, i, int(v), ha="center", va="center")
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["background", "presence"], yticklabels=["background", "presence"], xlabel="Predicted", ylabel="Actual", title="Confusion matrix (test)")
    plt.tight_layout(); plt.savefig(out / "test_confusion_matrix.png"); plt.close()
    top = imp.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6, 3.4), dpi=170); ax.barh(top.feature.str.replace("bio_oracle__", "").str.replace("__", " "), top.importance_mean, xerr=top.importance_std)
    ax.set(xlabel="Drop in PR-AUC when permuted (validation)", title="Permutation importance"); plt.tight_layout(); plt.savefig(out / "permutation_importance.png"); plt.close()
    meta = dict(script=Path(__file__).name, seed=SEED, input=str(src.name), input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                rows={k: len(v) for k, v in parts.items()}, selected=dict(model=sel.model, feature_set=sel.feature_set, threshold=float(thr), best_params=sel.best_params),
                test_uncertainty=ci, versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, pandas=pd.__version__, numpy=np.__version__),
                note="Scores are relative suitability for presence/background labels, not occurrence probabilities. Test partition scored once.")
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2, default=str))
    print("\nSelected on validation:", sel_key); print(test[["model", "roc_auc", "pr_auc", "precision", "recall", "f1"]].to_string(index=False)); print(ci)


if __name__ == "__main__":
    main()
