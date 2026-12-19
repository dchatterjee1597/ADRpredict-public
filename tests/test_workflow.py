import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.run import verify
from adr_predictor.cohort import assemble, check_file, fixture, match_names
from adr_predictor.evaluation import evaluate, metrics, split, summarize


ROOT = Path(__file__).resolve().parents[1]


class Integration(unittest.TestCase):
    def test_missing_and_changed_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "drug_names.tsv"
            file.write_text("a\tfoo\nb\tbar\n")
            with self.assertRaises(FileNotFoundError):
                check_file(Path(folder) / "missing", "bad")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                check_file(file, "bad")

    def test_ambiguities_and_missing_names(self):
        names = pd.DataFrame(dict(key=["a", "b"], name=["A-X", "Z"]))
        targets = pd.DataFrame(
            dict(DRUG_NAME=["a x", "A X"], STRUCT_ID=["1", "2"], TARGET_NAME=["Z", "Z"])
        )
        result = match_names(["a", "b", "c"], names, targets)
        self.assertEqual(result.candidates.tolist(), [2, 0, 0])
        self.assertEqual(result.drug.tolist(), ["", "", ""])
        self.assertEqual(
            result.status.tolist(), ["ambiguous", "unmatched", "unmatched"]
        )

    def test_alignment_and_term_filter(self):
        names = pd.DataFrame(dict(key=["a", "b", "c"], name=["X", "Y", "Y"]))
        events = pd.DataFrame(
            dict(
                key=["c", "a", "b", "b"],
                level=["PT", "LLT", "PT", "PT"],
                code=["1", "1", "2", "2"],
            )
        )
        targets = pd.DataFrame(
            dict(
                DRUG_NAME=["Y", "X", "X"],
                STRUCT_ID=["2", "1", "1"],
                TARGET_NAME=["Gamma", "Beta", "Beta"],
            )
        )
        cohort = assemble(names, events, targets, {"1": "A", "2": "B"})
        self.assertEqual(cohort.y.index.tolist(), ["1", "2"])
        self.assertEqual(cohort.x.toarray().tolist(), [[1, 0], [0, 1]])
        self.assertEqual(cohort.features, ["beta", "gamma"])
        self.assertEqual(cohort.y.values.tolist(), [[0, 0], [1, 1]])
        self.assertEqual(cohort.counts["merged"], 1)


class Evaluation(unittest.TestCase):
    def test_constant(self):
        result = metrics(np.array([0, 1, 1, 1]), np.ones(4), 0.5)
        self.assertEqual(result["roc"], 0.5)
        self.assertEqual(result["gain"], 0)
        self.assertAlmostEqual(result["f1"], 6 / 7)

    def test_group_isolation(self):
        groups = np.repeat(np.arange(12), 3)
        for seed in range(1337, 1357):
            train, test = split(groups, "grouped", seed)
            self.assertTrue(set(groups[train]).isdisjoint(groups[test]))

    def test_demo(self):
        frame, info = evaluate(fixture(), repeats=2)
        self.assertEqual(len(frame), 32)
        self.assertEqual(len(summarize(frame)), 16)
        self.assertEqual(info["profiles"], 32)
        self.assertEqual(frame[frame.design == "grouped"].shared.max(), 0)


class ResearchSnapshot(unittest.TestCase):
    def test_reference_integrity(self):
        csv = ROOT / "reports/original/results_baselines.csv"
        self.assertEqual(
            hashlib.sha256(csv.read_text().encode()).hexdigest(),
            "5d5bc29e8310b8adfe4af43692604041ef89d47a10fa78431f5752a985a0afb9",
        )

    def test_public_inventory(self):
        import subprocess

        expected = set((ROOT / "PUBLIC_FILES.txt").read_text().splitlines())
        if (ROOT / ".git").exists():
            files = subprocess.check_output(
                ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                cwd=ROOT,
                text=True,
            ).splitlines()
            self.assertEqual(expected, set(files))
        for path in expected:
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertFalse(path.startswith(("data/", "build/")))
            self.assertFalse(path.endswith((".tsv", ".npz", ".parquet")))
            if path.endswith((".csv", ".md", ".js", ".html")):
                import re

                self.assertIsNone(
                    re.search(
                        r"CID[0-9]{8,}|C[0-9]{7}\b",
                        (ROOT / path).read_text(encoding="utf8"),
                    ),
                    path,
                )

    def test_data_bundle(self):
        folder = ROOT / "reports/extended"
        raw = (ROOT / "showcase/data.js").read_text(encoding="utf8")
        bundle = json.loads(
            raw.removeprefix("window.ADR_DATA = ").strip().removesuffix(";")
        )
        rows = pd.read_csv(folder / "outcomes.csv")
        self.assertEqual(len(rows), 1600)
        self.assertFalse(rows.duplicated(["design", "seed", "model", "term"]).any())
        self.assertEqual(set(rows.seed), set(range(1337, 1357)))
        np.testing.assert_allclose(rows.ap - rows.prevalence, rows.gain, atol=2e-10)
        self.assertEqual(rows[rows.design == "grouped"].shared.max(), 0)
        macro = pd.read_csv(folder / "splits.csv")
        pd.testing.assert_frame_equal(summarize(rows), macro, atol=2e-10, rtol=0)
        summary = (
            macro.groupby(["design", "model"])[["roc", "ap", "gain", "f1"]]
            .mean()
            .reset_index()
        )
        pd.testing.assert_frame_equal(
            summary, pd.read_csv(folder / "summary.csv"), atol=2e-10, rtol=0
        )
        ref = rows[(rows.design == "random") & (rows.seed == 1337)]
        verify(ref)
        for tab, key in [(macro, "splits"), (ref, "reference")]:
            pd.testing.assert_frame_equal(
                tab.reset_index(drop=True),
                pd.DataFrame(bundle[key])[tab.columns],
                atol=1e-8,
                rtol=0,
            )
        self.assertEqual(bundle["profiles"], 795)
        self.assertEqual(bundle["counts"]["drugs"], 895)
        self.assertEqual(
            set(bundle),
            {
                "counts",
                "coefficients",
                "curves",
                "decisions",
                "profiles",
                "splits",
                "reference",
                "version",
            },
        )
        for r in ref[ref.model == "LogisticRegression"].itertuples():
            matrix = np.array(bundle["decisions"][r.term])
            self.assertEqual(matrix.shape, (2, 2))
            self.assertEqual(matrix.sum(), r.n_test)
            self.assertAlmostEqual(matrix[:, 0].sum() / r.n_test, r.prevalence)
            tp, fp, fn, _ = matrix.flatten()
            self.assertAlmostEqual(2 * tp / (2 * tp + fp + fn), r.f1)
        for r in ref.itertuples():
            curves = bundle["curves"][r.term][r.model]
            roc = np.array(curves["roc"])
            pr = np.array(curves["pr"])
            area = np.sum(np.diff(roc[:, 0]) * (roc[:-1, 1] + roc[1:, 1]) / 2)
            self.assertAlmostEqual(area, r.roc, delta=2e-6)
            self.assertAlmostEqual(-np.diff(pr[:, 0]) @ pr[:-1, 1], r.ap, delta=2e-6)
