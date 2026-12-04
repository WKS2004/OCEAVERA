"""Build data.js for the OCEAVERA UI from the REAL model outputs (stage 13).

Usage:  python make_real_data.py --outputs <path to outputs/model_evaluation> [--out data.js]

Reads run_metadata.json, validation_metrics.csv, test_metrics.csv,
permutation_importance_validation.csv and suitability_predictions.csv.

Schema (window.OCEAVERA_DATA), same as make_mock_data.py, with documented differences:
  run:      {mock: false, species, region, dataset_version, generated}
            dataset_version = first 8 characters of the ml_candidates SHA-256.
  grid:     {lon0, lat0, step, cols, rows}   cell (r, c) is at lon0+c*step, lat0+r*step (r=0 is south)
  coast:    [[[lon, lat], ...], ...]         from sri_lanka_outline.json
  models:   [{id, name, selected, metrics:{spatial:{roc_auc, pr_auc, f1, precision, recall}},
              importance:{feature: value} | null,
              scores:[rows*cols numbers 0..1, row-major, null = not modelled],
              counts:[rows*cols ints]   (OPTIONAL, selected model only: out-of-sample rows per cell)}]
  Differences from the mock schema:
   - metrics has only "spatial" (validation on held-out spatial blocks); there is no random split.
   - importance values are RAW permutation importance on the validation partition
     (mean drop in PR-AUC), top 8 features with a positive mean, not normalised.
   - only the selected model has scores; other models have all-null scores.
  Optional run fields: oos_rows (out-of-sample rows in the file), oos_rows_in_grid (those inside
   the fixed map window), oos_cells (grid cells with at least one row). Rows outside the window
   (the OBIS area is larger than the Sri Lanka map window) are not drawn.
  Optional top-level field (extension, UI ignores it if absent):
   test_rows: [{name, metrics:{roc_auc, pr_auc, f1, precision, recall}}]
     test-partition rows from test_metrics.csv (the selected model, scored once, and the
     depth-only reference). Labelled as test in the UI.
Scores are RELATIVE SUITABILITY, never occurrence probability. Label 0 is a sampled
background, not an absence. A cell score is the mean relative_suitability over all
out-of-sample (validation + test) rows, of both labels, whose cell centre falls in that cell.
"""
import argparse, csv, json, math, os

LON0, LAT0, STEP, COLS, ROWS = 78.8, 5.2, 0.1, 38, 52
K = ["roc_auc", "pr_auc", "f1", "precision", "recall"]
FEATURE_SET = "domain_expanded"
HERE = os.path.dirname(os.path.abspath(__file__))


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outputs", required=True, help="directory outputs/model_evaluation")
    ap.add_argument("--out", default=os.path.join(HERE, "data.js"))
    a = ap.parse_args()
    P = lambda n: os.path.join(a.outputs, n)

    meta = json.load(open(P("run_metadata.json"), encoding="utf-8"))
    sel_name = meta["selected"]["model"]
    sel_fs = meta["selected"]["feature_set"]
    assert sel_fs == FEATURE_SET, f"selected feature set is {sel_fs}, script expects {FEATURE_SET}"
    coast = json.load(open(os.path.join(HERE, "sri_lanka_outline.json"), encoding="utf-8"))

    # models at the selected feature set (validation, spatial hold-out blocks)
    order = ["Dummy baseline", "Logistic Regression", "Random Forest", "Gradient Boosting", "SVM (RBF)"]
    labels = {"SVM (RBF)": "SVM"}
    ids = {"Dummy baseline": "dummy", "Logistic Regression": "logreg", "Random Forest": "rf",
           "Gradient Boosting": "gb", "SVM (RBF)": "svm"}
    val = {r["model"]: r for r in read(P("validation_metrics.csv")) if r["feature_set"] == sel_fs}
    n = ROWS * COLS

    # aggregate out-of-sample predictions to the grid
    sums, cnt, total = [0.0] * n, [0] * n, 0
    for r in read(P("suitability_predictions.csv")):
        total += 1
        c = math.floor((float(r["raster_cell_center_longitude"]) - LON0) / STEP)
        rr = math.floor((float(r["raster_cell_center_latitude"]) - LAT0) / STEP)
        if 0 <= c < COLS and 0 <= rr < ROWS:
            sums[rr * COLS + c] += float(r["relative_suitability"])
            cnt[rr * COLS + c] += 1
    scores = [round(s / k, 3) if k else None for s, k in zip(sums, cnt)]

    imp = sorted(((r["feature"], float(r["importance_mean"])) for r in read(P("permutation_importance_validation.csv"))),
                 key=lambda t: -t[1])
    imp = {k: round(v, 4) for k, v in imp if v > 0}
    imp = dict(list(imp.items())[:8])

    models = []
    for m in order:
        is_sel = m == sel_name
        models.append(dict(
            id=ids[m], name=labels.get(m, m), selected=is_sel,
            metrics={"spatial": {k: round(float(val[m][k]), 4) for k in K}},
            importance=imp if is_sel else None,
            scores=scores if is_sel else [None] * n,
            **({"counts": cnt} if is_sel else {})))

    test_rows = []
    for r in read(P("test_metrics.csv")):
        if r["model"].startswith(sel_name) or r["model"].startswith("Depth-only"):
            nm = ("Selected model, test partition (scored once)" if r["model"].startswith(sel_name)
                  else "Depth-only reference, test partition")
            test_rows.append(dict(name=nm, metrics={k: round(float(r[k]), 4) for k in K}))

    data = dict(
        run=dict(mock=False, species="All taxa pooled (relative suitability model)",
                 region="Sri Lanka waters (OBIS Area 230)",
                 dataset_version=meta["input_sha256"][:8], generated="2026-12-04",
                 oos_rows=total, oos_rows_in_grid=sum(cnt), oos_cells=sum(c > 0 for c in cnt)),
        grid=dict(lon0=LON0, lat0=LAT0, step=STEP, cols=COLS, rows=ROWS),
        coast=coast, models=models, test_rows=test_rows)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("window.OCEAVERA_DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print(f"wrote {a.out}: {sum(c > 0 for c in cnt)} modelled cells, {sum(cnt)} rows")


if __name__ == "__main__":
    main()
