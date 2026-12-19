"""Construct aligned sparse features and preferred-term labels from local TSVs."""

from dataclasses import dataclass
from hashlib import sha256
import re

import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import CountVectorizer


@dataclass
class Cohort:
    x: csr_matrix
    y: pd.DataFrame
    features: list[str]
    mapping: pd.DataFrame
    counts: dict


def check_file(path, expected):
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing {path.name}. See docs/data_sources.md or run demo."
        )
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(
            f"Checksum mismatch for {path.name}. Refusing to replace results."
        )


def normalize(value):
    return " ".join(re.sub(r"[^\w\s]", " ", value.lower()).split())


def match_names(keys, names, targets):
    """Keep the full candidate count. Never use target names as drug synonyms."""
    candidates = targets.assign(norm=targets.DRUG_NAME.map(normalize))
    lookup = (
        candidates[candidates.norm.ne("") & candidates.STRUCT_ID.ne("")]
        .groupby("norm")
        .STRUCT_ID.agg(set)
        .to_dict()
    )
    by_key = names.groupby("key").name.agg(set).to_dict()
    rows = []
    for key in sorted(set(keys)):
        hits = set()
        for name in by_key.get(key, ()):
            hits.update(lookup.get(normalize(name), ()))
        status = "unique" if len(hits) == 1 else "ambiguous" if hits else "unmatched"
        rows.append(
            (key, next(iter(hits)) if len(hits) == 1 else "", len(hits), status)
        )
    return pd.DataFrame(rows, columns=["key", "drug", "candidates", "status"])


def assemble(names, events, targets, terms):
    mapping = match_names(events.key, names, targets)
    drugs = mapping[mapping.status.eq("unique")].set_index("key").drug
    pt = events[events.level.eq("PT") & events.code.isin(terms)].copy()
    pt["drug"] = pt.key.map(drugs)
    pt = pt.dropna(subset=["drug"])
    labels = (
        pd.crosstab(pt.drug, pt.code)
        .reindex(index=sorted(set(drugs)), columns=list(terms), fill_value=0)
        .gt(0)
        .astype(int)
    )
    labels.columns = list(terms.values())

    tokens = (
        targets.TARGET_NAME.str.lower()
        .str.replace("[^a-z0-9]+", "_", regex=True)
        .str.strip("_")
    )
    valid = tokens.ne("") & targets.STRUCT_ID.ne("")
    documents = (
        tokens[valid]
        .groupby(targets.STRUCT_ID[valid], sort=True)
        .agg(lambda values: " ".join(sorted(set(values))))
    )
    if labels.empty or not labels.index.isin(documents.index).all():
        raise ValueError(
            "Need at least one unique match and a target for every matched drug"
        )
    vectorizer = CountVectorizer(
        binary=True, tokenizer=str.split, token_pattern=None, lowercase=False
    )
    full = csr_matrix(vectorizer.fit_transform(documents))
    x = full[documents.index.get_indexer(labels.index)]
    x.sort_indices()
    counts = dict(
        keys=len(mapping),
        matched=len(drugs),
        drugs=len(labels),
        ambiguous=int(mapping.status.eq("ambiguous").sum()),
        merged=int((drugs.value_counts() > 1).sum()),
        source_rows=len(events),
        feature_rows=full.shape[0],
        targets=x.shape[1],
        active=len(set(x.indices)),
    )
    return Cohort(
        x, labels, vectorizer.get_feature_names_out().tolist(), mapping, counts
    )


def load(root):
    import os
    from pathlib import Path

    inputs = Path(os.environ.get("ADRPREDICT_RAW", root / "data/raw"))

    manifest = pd.read_csv(root / "docs/inputs.csv").set_index("path").sha256
    paths = [
        "data/raw/sider/drug_names.tsv",
        "data/raw/sider/meddra_all_se.tsv",
        "data/raw/drugcentral/drug.target.interaction.tsv",
    ]
    for path in paths:
        check_file(inputs / path.removeprefix("data/raw/"), manifest[path])
    options = dict(dtype=str, keep_default_na=False)
    names = pd.read_table(
        inputs / paths[0].removeprefix("data/raw/"), names=["key", "name"], **options
    )
    events = pd.read_table(
        inputs / paths[1].removeprefix("data/raw/"),
        names=["key", "stereo", "source", "level", "code", "term"],
        **options,
    )
    targets = pd.read_table(
        inputs / paths[2].removeprefix("data/raw/"),
        usecols=["DRUG_NAME", "STRUCT_ID", "TARGET_NAME"],
        **options,
    )
    original = pd.read_csv(root / "reports/original/results_baselines.csv")
    # Resolve the original outcome names locally without shipping a terminology crosswalk.
    selected = original.adr_term.unique()
    matches = events.loc[
        events.level.eq("PT") & events.term.isin(selected), ["term", "code"]
    ].drop_duplicates()
    if matches.term.duplicated().any() or matches.code.nunique() != len(selected):
        raise ValueError("Expected one distinct preferred concept per outcome")
    codes = matches.set_index("term").code
    return assemble(names, events, targets, {codes[t]: t for t in selected})


def fixture():
    """Deterministic, fictional demonstration including a duplicate and a missing match."""
    names, events, targets = [], [], []
    for i in range(64):
        name = f"Compound {i}"
        names.append((str(i), name))
        for bit in range(5):
            if i & (1 << bit):
                targets.append((name, str(i), f"Target {bit}"))
        targets.append((name, str(i), "Shared"))
        events.append((str(i), "PT", "other"))
        for j in range(2):
            if bool(i & (1 << j)) != (i % (5 + j) == 0):
                events.append((str(i), "PT", str(j)))
    names += [("alias", "Compound 0"), ("missing", "Unknown")]
    events += [("alias", "PT", "1"), ("missing", "PT", "0")]
    return assemble(
        pd.DataFrame(names, columns=["key", "name"]),
        pd.DataFrame(events, columns=["key", "level", "code"]),
        pd.DataFrame(targets, columns=["DRUG_NAME", "STRUCT_ID", "TARGET_NAME"]),
        {"0": "Event A", "1": "Event B"},
    )
