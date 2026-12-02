"""Blinding + leakage guards. Written before data existed.
Data-dependent tests FAIL (not skip) until data/processed/corpus.parquet exists:
a missing corpus is a blocker, not a pass.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.split import bucket, split_of  # noqa: E402

CORPUS = ROOT / "data" / "processed" / "corpus.parquet"


def test_split_is_pinned_known_values():
    # Pins the pre-registered rule: any change to SALT/cuts changes these.
    assert bucket("CD000028_pub4") == bucket("CD000028_pub4")
    got = {r: split_of(r) for r in ["CD000028_pub4", "CD000143_pub2", "CD000219_pub5"]}
    assert set(got.values()) <= {"sealed", "valid", "train"}
    assert (bucket("CD000028_pub4"), bucket("CD000143_pub2"), bucket("CD000219_pub5")) == PINNED


def test_split_proportions_roughly_25_10_65():
    ids = [f"CD{n:06d}_pub{p}" for n in range(1, 4001) for p in (1,)]
    c = {"sealed": 0, "valid": 0, "train": 0}
    for i in ids:
        c[split_of(i)] += 1
    n = len(ids)
    assert abs(c["sealed"] / n - 0.25) < 0.03
    assert abs(c["valid"] / n - 0.10) < 0.03


def test_bad_review_id_fails_closed():
    for bad in ("", "  ", None, 5):
        with pytest.raises(ValueError):
            bucket(bad)


def _corpus():
    assert CORPUS.exists(), "BLOCKER: corpus not built yet (data/processed/corpus.parquet)"
    import pandas as pd
    return pd.read_parquet(CORPUS)


def test_corpus_split_column_matches_rule():
    df = _corpus()
    bad = df[df["split_key"].map(split_of) != df["split"]]
    assert len(bad) == 0, f"{len(bad)} rows violate pre-registered split"


def test_no_identifier_leak_train_vs_sealed():
    df = _corpus()
    for col in ("pmid", "nct_id", "doi"):
        if col not in df:
            continue
        tr = set(df.loc[df.split == "train", col].dropna().astype(str))
        se = set(df.loc[df.split == "sealed", col].dropna().astype(str))
        tr.discard(""); se.discard("")
        # a trial legitimately included in two reviews would sit in two splits -> must be dropped from train
        assert not (tr & se), f"{col} leak train/sealed: {len(tr & se)}"


def test_no_label_is_fabricated():
    df = _corpus()
    assert (df["title"].fillna("").str.len() > 10).all(), "records with empty/stub titles"
    assert not df["title"].str.match(r"^(Topic-related study \d+|[A-Z][a-z]+ \d{4})$").any(), "stub/placeholder titles"
    assert df["label"].isin([0, 1]).all()
    assert df["pmid"].notna().all() or df["nct_id"].notna().any()
    assert (df["abstract"].fillna("").str.len() > 0).mean() > 0.85, "too many abstract-less records"


PINNED = (53, 81, 10)  # pinned 2026-12-01 (v1.1: base-CD hashing, before any model/result); never edit


def test_review_versions_share_a_split():
    for base in ("CD006742", "CD000028", "CD013781", "CD011192"):
        assert split_of(base + "_pub2") == split_of(base + "_pub3") == split_of(base + "_pub4") == split_of(base)
