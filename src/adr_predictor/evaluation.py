"""Paired evaluation. Only aggregate curves and aggregate decision counts leave the fit."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.svm import LinearSVC

SEED = 1337


def split(groups, design, seed):
    indices = np.arange(len(groups))
    if design == "grouped":
        return next(
            GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed).split(
                indices, groups=groups
            )
        )
    if design == "random":
        return train_test_split(indices, test_size=0.2, random_state=seed)
    raise ValueError(design)


def metrics(y, score, threshold):
    ap = average_precision_score(y, score)
    return dict(
        prevalence=y.mean(),
        roc=roc_auc_score(y, score),
        ap=ap,
        gain=ap - y.mean(),
        f1=None if threshold is None else f1_score(y, score >= threshold),
    )


def curves(y, score):
    fpr, tpr, _ = roc_curve(y, score)
    precision, recall, _ = precision_recall_curve(y, score)
    return {
        "roc": np.column_stack([fpr, tpr]).round(6).tolist(),
        "pr": np.column_stack([recall, precision]).round(6).tolist(),
    }


def evaluate(cohort, repeats=20):
    x, labels = cohort.x, cohort.y
    # GroupShuffleSplit sorts unique labels before sampling. Keep the review's
    # decimal list notation so the same seeds hold out the same profiles.
    groups = np.array(
        [str(x.indices[a:b].tolist()) for a, b in zip(x.indptr, x.indptr[1:])]
    )
    details = dict(profiles=len(set(groups)), coefficients={}, curves={}, decisions={})
    rows = []
    for design in ("random", "grouped"):
        for seed in range(SEED, SEED + repeats):
            train, test = split(groups, design, seed)
            shared = int(np.isin(groups[test], groups[train]).sum())
            if design == "grouped" and shared:
                raise ValueError("Profile overlap in grouped split")
            reference = design == "random" and seed == SEED
            train_x, test_x = x[train], x[test]
            for term, column in labels.items():
                y = column.to_numpy()
                truth = y[test]
                if len(set(truth)) < 2 or len(set(y[train])) < 2:
                    raise ValueError(f"Single class for {term}, {design} seed {seed}")
                lr = LogisticRegression(
                    class_weight="balanced",
                    solver="liblinear",
                    max_iter=2000,
                    random_state=SEED,
                ).fit(train_x, y[train])
                svc = LinearSVC(class_weight="balanced", random_state=SEED).fit(
                    train_x, y[train]
                )
                lr_scores = lr.predict_proba(test_x)[:, 1]
                predictions = {
                    "LogisticRegression": (lr_scores, 0.5),
                    "LinearSVC": (svc.decision_function(test_x), 0),
                    "TargetCount": (np.diff(test_x.indptr), None),
                    "AlwaysPositive": (np.ones(len(test)), 0.5),
                }
                for model, (score, threshold) in predictions.items():
                    rows.append(
                        dict(
                            design=design,
                            seed=seed,
                            n_train=len(train),
                            n_test=len(test),
                            shared=shared,
                            term=term,
                            model=model,
                            **metrics(truth, score, threshold),
                        )
                    )
                    if reference:
                        details["curves"].setdefault(term, {})[model] = curves(
                            truth, score
                        )
                if reference:
                    coef = lr.coef_[0]
                    order = np.argsort(coef, kind="stable")
                    selected = list(order[coef[order] < 0][:8]) + list(
                        order[coef[order] > 0][-8:][::-1]
                    )
                    details["coefficients"][term] = [
                        [cohort.features[i], round(float(coef[i]), 6)] for i in selected
                    ]
                    predicted = lr_scores >= 0.5
                    details["decisions"][term] = [
                        [
                            int(((predicted == flag) & (truth == label)).sum())
                            for label in (1, 0)
                        ]
                        for flag in (True, False)
                    ]
    return pd.DataFrame(rows), details


def summarize(rows):
    return rows.groupby(
        ["design", "seed", "model", "n_train", "n_test", "shared"], as_index=False
    )[["prevalence", "roc", "ap", "gain", "f1"]].mean()
