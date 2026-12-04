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
                "raster_cell_center_latitude": 10.0 + block * 0.5 + label * 0.1,
                "raster_cell_center_longitude": 80.0 + block * 0.5 - label * 0.1,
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

    def test_cv_std_column_present(self):
        with quiet():
            val, _ = step13.run_comparison(self.parts, {"core_six": step13.CORE}, reduced_zoo())
        self.assertIn("cv_pr_auc_std", val.columns)
        rows = val.set_index("model")
        self.assertTrue(np.isnan(rows.loc[step13.DUMMY, "cv_pr_auc_std"]))
        lr = rows.loc["Logistic Regression", "cv_pr_auc_std"]
        self.assertTrue(np.isfinite(lr) and lr >= 0)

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


class BootstrapTests(unittest.TestCase):
    def test_block_bootstrap_skips_single_class(self):
        # Block "P" holds every presence row, so any resample without it is single-class and skipped.
        blocks = np.array(["P"] * 4 + [f"N{i}" for i in range(8) for _ in range(2)])
        y = np.array([1] * 4 + [0] * 16)
        rng = np.random.default_rng(1)
        s_a, s_b = rng.random(len(y)), rng.random(len(y))
        out = step13.block_bootstrap(y, s_a, s_b, blocks, n=200)
        self.assertGreater(out["bootstrap_n"], 0)
        self.assertLess(out["bootstrap_n"], 200)
        for key in ("roc_auc_ci95", "pr_auc_ci95", "pr_auc_diff_vs_ref_ci95"):
            self.assertTrue(np.isfinite(out[key]).all(), key)
            self.assertLessEqual(out[key][0], out[key][1], key)

    def test_bootstrap_diff_zero_for_identical_scores(self):
        df = synthetic_candidates()
        y = df.presence_background_label.to_numpy()
        s = np.random.default_rng(3).random(len(df))
        out = step13.block_bootstrap(y, s, s.copy(), df.spatial_block_id.to_numpy(), n=100)
        self.assertEqual(out["pr_auc_diff_vs_ref_ci95"], [0.0, 0.0])
        self.assertEqual(out["bootstrap_n"], 100)

    def test_block_bootstrap_omits_diff_without_reference(self):
        df = synthetic_candidates()
        y, s = df.presence_background_label.to_numpy(), np.random.default_rng(4).random(len(df))
        out = step13.block_bootstrap(y, s, None, df.spatial_block_id.to_numpy(), n=50)
        self.assertNotIn("pr_auc_diff_vs_ref_ci95", out)
        self.assertEqual(out, step13.bootstrap_uncertainty(y, s, df.spatial_block_id.to_numpy(), n=50))

    def test_block_bootstrap_none_kept_returns_nan(self):
        out = step13.block_bootstrap(np.array([1, 1]), np.array([.9, .8]), np.array([.1, .2]), np.array(["a", "a"]), n=20)
        self.assertEqual(out["bootstrap_n"], 0)
        self.assertTrue(np.isnan(out["pr_auc_diff_vs_ref_ci95"]).all())


def deep_candidates() -> pd.DataFrame:
    """Synthetic candidates with alternating shallow/deep/NaN-depth backgrounds and some deep presences."""
    df = synthetic_candidates()
    bg = df.index[df.presence_background_label == 0]
    df.loc[bg, "eng_water_depth_m"] = np.tile([50.0, 800.0, np.nan, 150.0], len(bg) // 4 + 1)[:len(bg)]
    pres = df.index[df.presence_background_label == 1]
    df.loc[pres[::3], "eng_water_depth_m"] = 1500.0
    df.loc[pres[1::3], "eng_water_depth_m"] = np.nan
    return df


class NearshoreSensitivityTests(unittest.TestCase):
    def test_nearshore_drops_only_deep_backgrounds(self):
        parts = step13.load_partitions(deep_candidates())
        reduced = step13.nearshore_partitions(parts)
        for k in step13.PARTITIONS:
            before, after = parts[k], reduced[k]
            self.assertEqual(int((after.presence_background_label == 1).sum()),
                             int((before.presence_background_label == 1).sum()), k)
            kept_bg = after[after.presence_background_label == 0]
            self.assertTrue((kept_bg.eng_water_depth_m <= 200).all(), k)
            self.assertLess(len(kept_bg), int((before.presence_background_label == 0).sum()), k)
        with quiet():
            res = step13.nearshore_sensitivity(parts, "Logistic Regression", "core_six", reduced_zoo())
        self.assertEqual(list(res["row"]), ["selected model", "depth-only reference"])
        self.assertTrue((res.n == len(reduced["test"])).all())
        self.assertTrue((res.kept_test_presence == int((parts["test"].presence_background_label == 1).sum())).all())
        self.assertTrue((res.kept_train_background == int((reduced["train"].presence_background_label == 0).sum())).all())
        self.assertTrue((res.background_nan_depth == "dropped").all())

    def test_nearshore_single_class_guard(self):
        df = synthetic_candidates()
        df.loc[(df.split == "test") & (df.presence_background_label == 0), "eng_water_depth_m"] = 1000.0
        parts = step13.load_partitions(df)
        with self.assertRaisesRegex(ValueError, "single class"):
            step13.nearshore_sensitivity(parts, "Logistic Regression", "core_six", reduced_zoo())


class ErrorBreakdownTests(unittest.TestCase):
    def test_error_breakdown_flags_unseen(self):
        parts = step13.load_partitions(synthetic_candidates())
        te = parts["test"].copy()
        te.loc[te.index[:4], "target_taxon_key"] = "AphiaID:999999"
        te.loc[te.index[4:], "analysis_period"] = "2020-2026"
        y = step13.labels(te)
        s = np.linspace(0, 1, len(te))
        seen = set(parts["train"]["target_taxon_key"])
        out = step13.error_breakdown(te, y, s, .5, seen)
        self.assertEqual(list(out.columns), ["group", "value", "n", "n_presence", "precision", "recall", "f1", "roc_auc"])
        flags = out[out.group == "taxon_seen_in_train"].set_index("value")
        self.assertEqual(set(flags.index), {True, False})
        self.assertEqual(int(flags.loc[False, "n"]), 4)
        self.assertEqual(int(flags.loc[True, "n"]), len(te) - 4)
        periods = out[out.group == "analysis_period"]
        self.assertEqual(set(periods.value), {"2010-2019", "2020-2026"})
        self.assertEqual(int(periods.n.sum()), len(te))

    def test_error_breakdown_single_class_group_has_nan_auc(self):
        parts = step13.load_partitions(synthetic_candidates())
        te = parts["test"].copy()
        te.loc[te.presence_background_label == 1, "target_taxon_key"] = "AphiaID:999999"
        out = step13.error_breakdown(te, step13.labels(te), np.linspace(0, 1, len(te)), .5,
                                     set(parts["train"]["target_taxon_key"]))
        flags = out[out.group == "taxon_seen_in_train"].set_index("value")
        self.assertTrue(np.isnan(flags.loc[False, "roc_auc"]) and np.isnan(flags.loc[True, "roc_auc"]))


class SuitabilityTests(unittest.TestCase):
    def _fit(self, zoo_name="Logistic Regression"):
        parts = step13.load_partitions(synthetic_candidates())
        est, grid, scaled = FULL_ZOO()[zoo_name]
        cols = step13.CORE
        pipe, _ = step13.fit_candidate(est, {}, scaled, cols, parts["train"])[:2]
        return parts, pipe, cols

    def test_suitability_table_is_out_of_sample(self):
        parts, pipe, cols = self._fit()
        te = parts["test"]
        ste = step13.score(pipe, te[cols + [step13.TAXON]])
        table, transform = step13.suitability_table(pipe, cols, parts["validation"], te, ste)
        self.assertEqual(list(table.columns), step13.SUITABILITY_COLUMNS)
        self.assertTrue(set(table["split"]) <= {"validation", "test"})
        self.assertNotIn("train", set(table["split"]))
        self.assertEqual(len(table), len(parts["validation"]) + len(parts["test"]))
        self.assertTrue(table["relative_suitability"].between(0, 1).all())
        self.assertEqual(transform, "probability_output")
        np.testing.assert_allclose(table[table.split == "test"]["relative_suitability"], ste)

    def test_suitability_rank_transform_used_for_svm(self):
        raw = np.array([-2.0, 0.5, 3.0, -0.1, 0.5])
        rel, transform = step13.to_relative_suitability(raw, has_proba=False)
        self.assertEqual(transform, "rank")
        self.assertTrue(((rel > 0) & (rel <= 1)).all())
        order = np.argsort(raw)
        self.assertTrue((np.diff(rel[order]) >= 0).all())
        parts, pipe, cols = self._fit("SVM (RBF)")
        self.assertFalse(hasattr(pipe, "predict_proba"))
        te = parts["test"]
        table, transform = step13.suitability_table(pipe, cols, parts["validation"], te,
                                                    step13.score(pipe, te[cols + [step13.TAXON]]))
        self.assertEqual(transform, "rank")
        self.assertTrue(table["relative_suitability"].between(0, 1).all())

    def test_suitability_metadata_documents_rank_scope(self):
        full = FULL_ZOO()
        for keep, scope in (("Logistic Regression", "not applicable (probability output)"),
                            ("SVM (RBF)", "pooled validation+test")):
            zoo = lambda keep=keep: {k: full[k] for k in (step13.DUMMY, keep)}
            with tempfile.TemporaryDirectory() as tmp:
                src, out = Path(tmp) / "c.parquet", Path(tmp) / "out"
                synthetic_candidates().to_parquet(src, index=False)
                with mock.patch.object(step13, "model_zoo", zoo), quiet():
                    step13.main(["--input", str(src), "--out", str(out)])
                m = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))["suitability_output"]
                self.assertEqual(m["rank_scope"], scope)
                self.assertIn("not a calibrated probability", m["note"])
                self.assertIn("pooled over the validation and test rows", m["note"])

    def test_suitability_map_written(self):
        parts, pipe, cols = self._fit()
        te = parts["test"]
        table, _ = step13.suitability_table(pipe, cols, parts["validation"], te,
                                            step13.score(pipe, te[cols + [step13.TAXON]]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "suitability_map.png"
            step13.plot_suitability_map(table, path)
            self.assertGreater(path.stat().st_size, 1000)


class SmokeRunTests(unittest.TestCase):
    def test_smoke_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "candidates.parquet", Path(tmp) / "out"
            deep_candidates().to_parquet(src, index=False)
            with mock.patch.object(step13, "model_zoo", reduced_zoo), quiet():
                step13.main(["--input", str(src), "--out", str(out)])
            for name in ("validation_metrics.csv", "test_metrics.csv", "run_metadata.json",
                         "sensitivity_nearshore_metrics.csv", "test_errors_by_group.csv",
                         "suitability_predictions.csv", "suitability_map.png"):
                self.assertTrue((out / name).exists(), name)
            self.assertEqual(len(pd.read_csv(out / "test_metrics.csv")), 3)
            self.assertEqual(len(pd.read_csv(out / "validation_metrics.csv")), 2 * len(step13.FEATURE_SETS))
            meta = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["input_sha256"], step13.check_fingerprint(src, strict=False))
            self.assertEqual(meta["rows"], {"train": 32, "validation": 6, "test": 10})
            self.assertIn("relative suitability", meta["note"])
            self.assertIn("cv_pr_auc_std", pd.read_csv(out / "validation_metrics.csv").columns)
            unc = meta["test_uncertainty"]
            for key in ("roc_auc_ci95", "pr_auc_ci95", "pr_auc_diff_vs_ref_ci95", "bootstrap_n"):
                self.assertIn(key, unc)
            self.assertGreater(unc["bootstrap_n"], 0)
            self.assertEqual(meta["nearshore_sensitivity"]["status"], "completed")
            self.assertEqual(meta["nearshore_sensitivity"]["background_nan_depth"], "dropped")
            self.assertEqual(len(pd.read_csv(out / "sensitivity_nearshore_metrics.csv")), 2)
            self.assertEqual(meta["suitability_output"]["score_transform"], "probability_output")
            self.assertEqual(meta["suitability_output"]["rows"], {"validation": 6, "test": 10})
            errors = pd.read_csv(out / "test_errors_by_group.csv")
            self.assertEqual(set(errors.group), {"analysis_period", "taxon_seen_in_train"})

    def test_smoke_run_reports_skipped_nearshore(self):
        df = synthetic_candidates()
        df.loc[(df.split == "test") & (df.presence_background_label == 0), "eng_water_depth_m"] = 1000.0
        with tempfile.TemporaryDirectory() as tmp:
            src, out = Path(tmp) / "candidates.parquet", Path(tmp) / "out"
            df.to_parquet(src, index=False)
            with mock.patch.object(step13, "model_zoo", reduced_zoo), quiet():
                step13.main(["--input", str(src), "--out", str(out)])
            meta = json.loads((out / "run_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["nearshore_sensitivity"]["status"], "skipped")
            self.assertFalse((out / "sensitivity_nearshore_metrics.csv").exists())
            self.assertTrue((out / "test_metrics.csv").exists())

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
