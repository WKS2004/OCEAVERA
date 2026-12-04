"""Unit tests for OCEAVERA Script 13 (model evaluation) using synthetic data only."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

SCRIPT = Path(__file__).resolve().parents[1] / "src/modeling/13_train_and_evaluate_models.py"
if not SCRIPT.exists():
    SCRIPT = Path(__file__).with_name("13_train_and_evaluate_models.py")
spec = importlib.util.spec_from_file_location("oceavera_model_step13", SCRIPT)
assert spec is not None and spec.loader is not None
step13 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = step13
spec.loader.exec_module(step13)

PREDICTORS = step13.CORE + step13.ENG + step13.OPT
FULL_ZOO = step13.model_zoo


def synthetic_candidates(n_blocks: int = 24) -> pd.DataFrame:
    """Two labels per spatial block, four taxa, all 13 predictors and a split assigned by block.

    Validation and test have different sizes (16/3/5 blocks by default) so a mix-up is detectable.
    """
    rng = np.random.default_rng(7)
    n_train, n_val = n_blocks * 2 // 3, n_blocks // 8
    records = []
    for block in range(n_blocks):
        split = "train" if block < n_train else "validation" if block < n_train + n_val else "test"
        for label in (1, 0):
            d = {
                "sample_id": f"{label}-{block}",
                "target_taxon_key": f"AphiaID:{100 + block % 4}",
                "grid_cell_id": block * 2 + label,
                "spatial_block_id": f"B{block:03d}",
                "split": split,
                "analysis_period": "2010-2019",
                "presence_background_label": label,
            }
            for i, name in enumerate(PREDICTORS):
                d[name] = float(i + label * 1.5 + rng.normal(0, 1))
            records.append(d)
    return pd.DataFrame(records)


def reduced_zoo():
    full = FULL_ZOO()
    return {k: full[k] for k in (step13.DUMMY, "Logistic Regression")}


def quiet():
    stack = contextlib.ExitStack()
    stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
    stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
    return stack


class LoadPartitionTests(unittest.TestCase):
    def test_load_partitions_returns_three_parts(self):
        df = synthetic_candidates()
        parts = step13.load_partitions(df)
        self.assertEqual(set(parts), {"train", "validation", "test"})
        self.assertEqual(sum(len(v) for v in parts.values()), len(df))
        self.assertEqual([len(parts[k]) for k in ("train", "validation", "test")], [32, 6, 10])

    def test_load_partitions_rejects_block_leakage(self):
        df = synthetic_candidates()
        test_row = df.index[df.split == "test"][0]
        df.loc[test_row, "spatial_block_id"] = df.loc[df.split == "train", "spatial_block_id"].iloc[0]
        with self.assertRaises(ValueError):
            step13.load_partitions(df)

    def test_load_partitions_rejects_cell_leakage(self):
        df = synthetic_candidates()
        test_row = df.index[df.split == "test"][0]
        df.loc[test_row, "grid_cell_id"] = df.loc[df.split == "train", "grid_cell_id"].iloc[0]
        with self.assertRaisesRegex(ValueError, "grid cell"):
            step13.load_partitions(df)

    def test_load_partitions_rejects_validation_test_overlap(self):
        # Shares an id only between validation and test, never with train.
        for col in ("spatial_block_id", "grid_cell_id"):
            df = synthetic_candidates()
            test_row = df.index[df.split == "test"][0]
            df.loc[test_row, col] = df.loc[df.split == "validation", col].iloc[0]
            self.assertTrue(set(df.loc[df.split == "train", col]).isdisjoint(df.loc[df.split != "train", col]))
            with self.assertRaisesRegex(ValueError, "validation/test", msg=col):
                step13.load_partitions(df)

    def test_load_partitions_rejects_single_class_partition(self):
        for part in ("validation", "test"):
            df = synthetic_candidates()
            df.loc[df.split == part, "presence_background_label"] = 1
            with self.assertRaisesRegex(ValueError, "single class", msg=part):
                step13.load_partitions(df)

    def test_load_partitions_normalises_mixed_taxon_types(self):
        df = synthetic_candidates()
        df["target_taxon_key"] = df["target_taxon_key"].astype(object)
        df.loc[0, "target_taxon_key"] = 101
        df.loc[1, "target_taxon_key"] = None
        df.loc[df.index[df.split == "test"][0], "target_taxon_key"] = np.nan
        parts = step13.load_partitions(df)
        taxa = pd.concat(parts.values())["target_taxon_key"]
        self.assertTrue(all(isinstance(v, str) for v in taxa))
        self.assertIn(step13.MISSING_TAXON, set(parts["train"]["target_taxon_key"]))
        self.assertIn(step13.MISSING_TAXON, set(parts["test"]["target_taxon_key"]))
        cols = step13.CORE + [step13.TAXON]
        pipe = Pipeline([("prep", step13.preprocessor(step13.CORE, True)), ("clf", LogisticRegression())])
        pipe.fit(parts["train"][cols], step13.labels(parts["train"]))
        self.assertTrue(np.isfinite(step13.score(pipe, parts["test"][cols])).all())

    def test_load_partitions_rejects_missing_columns(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            step13.load_partitions(synthetic_candidates().drop(columns=["grid_cell_id"]))

    def test_load_partitions_rejects_empty_partition(self):
        df = synthetic_candidates()
        df.loc[df.split == "validation", "split"] = "train"
        with self.assertRaisesRegex(ValueError, "Empty"):
            step13.load_partitions(df)


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "input.bin"
        self.path.write_bytes(b"synthetic payload")

    def tearDown(self):
        self.tmp.cleanup()

    def test_fingerprint_mismatch_strict_exits(self):
        with self.assertRaises(SystemExit):
            step13.check_fingerprint(self.path, strict=True, expected="0" * 64)

    def test_fingerprint_mismatch_warns_and_returns_digest(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            digest = step13.check_fingerprint(self.path, strict=False, expected="0" * 64)
        self.assertEqual(len(digest), 64)
        self.assertIn("mismatch", err.getvalue())

    def test_fingerprint_without_expected_returns_digest(self):
        first = step13.check_fingerprint(self.path, strict=True)
        self.assertEqual(step13.check_fingerprint(self.path, strict=True, expected=first.upper()), first)


class SelectionTests(unittest.TestCase):
    def test_select_model_excludes_dummy(self):
        val = pd.DataFrame({"model": [step13.DUMMY, "Logistic Regression", "Random Forest"],
                            "feature_set": ["core_six", "core_six", "domain_expanded"],
                            "pr_auc": [0.99, 0.70, 0.70], "roc_auc": [0.5, 0.80, 0.75]})
        self.assertEqual(step13.select_model(val), ("Logistic Regression", "core_six"))

    def test_zoo_has_no_xgboost(self):
        self.assertEqual(set(step13.model_zoo()), {step13.DUMMY, "Logistic Regression", "Random Forest",
                                                   "Gradient Boosting", "SVM (RBF)"})


class EdgeCaseTests(unittest.TestCase):
    def setUp(self):
        self.parts = step13.load_partitions(synthetic_candidates())

    def fit(self, cols, train):
        pipe = Pipeline([("prep", step13.preprocessor(cols, True)), ("clf", LogisticRegression())])
        return pipe.fit(train[cols + [step13.TAXON]], step13.labels(train))

    def test_unseen_taxon_scores_without_error(self):
        pipe = self.fit(step13.CORE, self.parts["train"])
        va = self.parts["validation"].copy()
        va[step13.TAXON] = "AphiaID:999999"
        s = step13.score(pipe, va[step13.CORE + [step13.TAXON]])
        self.assertEqual(len(s), len(va))
        self.assertTrue(np.isfinite(s).all())

    def test_all_null_feature_column_is_tolerated(self):
        tr = self.parts["train"].copy()
        tr["bio_oracle__no3_mean__depthsurf"] = np.nan
        cols = step13.FEATURE_SETS["domain_expanded"]
        pipe = self.fit(cols, tr)
        s = step13.score(pipe, self.parts["validation"][cols + [step13.TAXON]])
        self.assertTrue(np.isfinite(s).all())

    def test_best_threshold_constant_scores(self):
        y, s = np.array([0, 1, 0, 1]), np.full(4, .5)
        self.assertEqual(step13.best_threshold(y, s), .5)
        m = step13.metrics(y, s, .5)
        self.assertTrue(all(np.isfinite(v) for v in m.values()))

    def test_metrics_confusion_counts_sum(self):
        y = np.array([0, 0, 1, 1, 1, 0])
        m = step13.metrics(y, np.array([.1, .6, .7, .4, .9, .2]), .5)
        self.assertEqual(m["tn"] + m["fp"] + m["fn"] + m["tp"], m["n"])
        self.assertEqual(m["n"], len(y))

    def test_run_comparison_thresholds_come_from_validation(self):
        va, te = self.parts["validation"], self.parts["test"]
        self.assertNotEqual(len(va), len(te))
        with quiet():
            val, fitted = step13.run_comparison(self.parts, {"core_six": step13.CORE}, reduced_zoo())
        self.assertEqual(len(val), 2)
        self.assertTrue((val.n == len(va)).all())
        self.assertEqual(set(fitted), {(step13.DUMMY, "core_six"), ("Logistic Regression", "core_six")})
        yva = step13.labels(va)
        for (name, fs), (pipe, cols, thr) in fitted.items():
            expected = step13.best_threshold(yva, step13.score(pipe, va[cols + [step13.TAXON]]))
            self.assertEqual(thr, expected, name)
            row = val[(val.model == name) & (val.feature_set == fs)].iloc[0]
            self.assertEqual(row.threshold, expected)
        self.assertTrue((val.nan_cv_fits == 0).all())

    def test_nan_cv_fits_are_counted(self):
        # An invalid C makes every fold of that candidate fail, so its 5 fold scores are NaN.
        est = LogisticRegression(max_iter=200)
        zoo = {"Logistic Regression": (est, {"clf__C": [-1.0, 1.0]}, True)}
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            val, _ = step13.run_comparison(self.parts, {"core_six": step13.CORE}, zoo)
        self.assertEqual(int(val.nan_cv_fits.iloc[0]), 5)
        self.assertIn("NaN cross-validation", out.getvalue())

    def test_bootstrap_all_single_class_returns_nan(self):
        y = np.array([1, 1, 0, 0])
        ci = step13.bootstrap_uncertainty(y, np.array([.9, .8, .2, .1]), np.array(["a", "a", "b", "b"]), n=0)
        self.assertEqual(ci["bootstrap_n"], 0)
        self.assertTrue(np.isnan(ci["roc_auc_ci95"]).all() and np.isnan(ci["pr_auc_ci95"]).all())
        one_block = step13.bootstrap_uncertainty(np.array([1, 1]), np.array([.9, .8]), np.array(["a", "a"]), n=20)
        self.assertEqual(one_block["bootstrap_n"], 0)


class SmokeRunTests(unittest.TestCase):
    def test_smoke_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "candidates.parquet", Path(tmp) / "out"
            synthetic_candidates().to_parquet(src, index=False)
            with mock.patch.object(step13, "model_zoo", reduced_zoo), quiet():
                step13.main(["--input", str(src), "--out", str(out)])
            for name in ("validation_metrics.csv", "test_metrics.csv", "run_metadata.json"):
                self.assertTrue((out / name).exists(), name)
            self.assertEqual(len(pd.read_csv(out / "test_metrics.csv")), 3)
            self.assertEqual(len(pd.read_csv(out / "validation_metrics.csv")), 2 * len(step13.FEATURE_SETS))
            meta = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["input_sha256"], step13.check_fingerprint(src, strict=False))
            self.assertEqual(meta["rows"], {"train": 32, "validation": 6, "test": 10})
            self.assertIn("relative suitability", meta["note"])

    def test_strict_main_exits_on_fingerprint_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "candidates.parquet"
            synthetic_candidates().to_parquet(src, index=False)
            with self.assertRaises(SystemExit):
                step13.main(["--input", str(src), "--out", str(Path(tmp) / "out"), "--strict",
                             "--expected-sha256", "0" * 64])
            self.assertFalse((Path(tmp) / "out").exists())


if __name__ == "__main__":
    unittest.main()
