"""Run locally from a source checkout. The demo never updates the research deck."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from adr_predictor.cohort import fixture, load
from adr_predictor.evaluation import SEED, evaluate, summarize


ROOT = Path(__file__).resolve().parents[1]


def verify(reference):
    old = pd.read_csv(ROOT / "reports/original/results_baselines.csv")
    new = reference.set_index(["term", "model"]).sort_index()
    old = old.set_index(["adr_term", "model"]).sort_index()
    if len(old) != 20 or len(new) != 40:
        raise ValueError("Incomplete reference results")
    np.testing.assert_allclose(
        new.loc[
            old.index, ["roc", "ap", "f1", "prevalence", "n_train", "n_test"]
        ].values,
        old[["roc_auc", "pr_auc", "f1", "prevalence_test", "n_train", "n_test"]].values,
        rtol=0,
        atol=1e-8,
        err_msg="Original holdout did not reproduce",
    )
    if not (
        new.xs("AlwaysPositive", level="model").f1
        > new.loc[old.index].f1.groupby(level=0).max()
    ).all():
        raise ValueError("Review threshold conclusion before updating the deck")


def records(frame):
    return json.loads(frame.to_json(orient="records", double_precision=9))


def run(mode):
    demo = mode == "demo"
    cohort = fixture() if demo else load(ROOT)
    print(
        "Synthetic demo" if demo else "Historical inputs verified",
        cohort.counts,
        flush=True,
    )
    rows, details = evaluate(cohort, repeats=2 if demo else 20)
    macro = summarize(rows)
    summary = macro.groupby(["design", "model"])[["roc", "ap", "gain", "f1"]].mean()
    print(summary.round(5).to_string(na_rep="n/a"))
    reference = rows[(rows.design == "random") & (rows.seed == SEED)]
    if not demo:
        verify(reference)
        payload = dict(
            version=2,
            counts=cohort.counts,
            reference=records(reference),
            splits=records(macro),
            **details,
        )
        data = json.dumps(
            payload, allow_nan=False, sort_keys=True, separators=(",", ":")
        )
        bundle = "window.ADR_DATA = " + data + ";\n"
        if mode == "check":
            if (ROOT / "showcase/data.js").read_text(encoding="utf8") != bundle:
                raise ValueError("Stale deck data")
    out = ROOT / ("data/demo" if demo else "reports/extended")
    tables = {
        "outcomes.csv": rows,
        "splits.csv": macro,
        "summary.csv": summary.reset_index(),
    }
    for name, frame in tables.items():
        csv = frame.to_csv(index=False, float_format="%.10f", lineterminator="\n")
        if mode == "check":
            if (out / name).read_text() != csv:
                raise ValueError(f"Stale {name}")
        else:
            out.mkdir(parents=True, exist_ok=True)
            (out / name).write_text(csv, encoding="utf8", newline="\n")
    if mode == "full":
        (ROOT / "showcase/data.js").write_text(bundle, encoding="utf8", newline="\n")

    print("Verified outputs" if mode == "check" else "Wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo", "full", "check"])
    run(parser.parse_args().mode)
