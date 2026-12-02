"""Blinded acceptance tests - written BEFORE any model. RED until the goal is truly met.

They read ONLY the artifacts produced by scripts/run_sealed_eval.py:
  outputs/frozen.json        (model hash + threshold, frozen before sealed eval)
  outputs/sealed_report.json (per-review results on SEALED reviews)
Thresholds are the user's goal and must not be edited to make tests pass.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.split import split_of  # noqa: E402

# ---- goal constants (user: 99% machine-screened / <=1% human, recall-safe) ----
MIN_POOLED_RECALL = 0.99
MIN_MACRO_RECALL = 0.99
MIN_FRAC_REVIEWS_RECALL_95 = 0.95
# User instruction 2026-12-01: "I will accept 97 percent" => human share <= 3% (was 1%). Recall bar stays 0.99.
MAX_HUMAN_FRACTION = 0.03  # stretch goal 0.01 is still reported
MIN_SEALED_REVIEWS = 30
MIN_SEALED_INCLUDES = 500
MIN_GOLD_REVIEWS = 5


def _load():
    f, r = ROOT / "outputs" / "frozen.json", ROOT / "outputs" / "sealed_report.json"
    assert f.exists() and r.exists(), "BLOCKER: no frozen model / sealed report yet"
    return json.loads(f.read_text()), json.loads(r.read_text())


def test_report_is_for_the_frozen_model_and_sealed_once():
    fz, rep = _load()
    assert rep["model_sha256"] == fz["model_sha256"]
    assert rep["threshold"] == fz["threshold"]
    assert rep["sealed_eval_count_for_this_version"] == 1
    # Amendment 2026-12-02: only 4 validation reviews (26 positives) exist, too few to fit a 99%-recall threshold, so thresholds are
    # fit on cross-fitted out-of-fold scores of ALL non-sealed reviews. Sealed reviews are never used for fitting.
    assert rep["threshold_fit_on"] in ("valid", "train+valid_oof")


def test_sealed_reviews_are_exactly_the_preregistered_ones():
    """Amendment 2026-12-02: reviews sharing trials are clustered and the pre-registered hash is applied to the cluster key
    (`split_key` in the corpus), so the check uses split_key, not the raw review id."""
    import pandas as pd
    _, rep = _load()
    corpus = pd.read_parquet(ROOT / "data" / "processed" / "corpus.parquet")
    key = dict(zip(corpus["review_id"], corpus["split_key"]))
    ids = [x["review_id"] for x in rep["reviews"] if not x.get("gold")]
    assert ids and all(split_of(key[i]) == "sealed" for i in ids)
    assert len(set(ids)) == len(ids)
    expected = sorted(i for i, k in key.items() if split_of(k) == "sealed")
    assert sorted(ids) == expected, "report omits/adds sealed reviews (cherry-picking guard)"


def test_enough_evidence():
    _, rep = _load()
    assert len(rep["reviews"]) >= MIN_SEALED_REVIEWS
    assert sum(x["n_included"] for x in rep["reviews"]) >= MIN_SEALED_INCLUDES
    assert sum(1 for x in rep["reviews"] if x.get("gold")) >= MIN_GOLD_REVIEWS


def test_recall_goal():
    _, rep = _load()
    rs = rep["reviews"]
    tp = sum(x["n_included"] - x["n_missed"] for x in rs)
    n = sum(x["n_included"] for x in rs)
    assert tp / n >= MIN_POOLED_RECALL, f"pooled recall {tp/n:.4f}"
    macro = sum((x["n_included"] - x["n_missed"]) / x["n_included"] for x in rs) / len(rs)
    assert macro >= MIN_MACRO_RECALL, f"macro recall {macro:.4f}"
    ok95 = sum(1 for x in rs if (x["n_included"] - x["n_missed"]) / x["n_included"] >= 0.95)
    assert ok95 / len(rs) >= MIN_FRAC_REVIEWS_RECALL_95


def test_human_fraction_goal_includes_audit_sample():
    _, rep = _load()
    rs = rep["reviews"]
    tot = sum(x["n_records"] for x in rs)
    human = sum(x["n_to_human"] + x["n_audit_sample"] for x in rs)
    assert human / tot <= MAX_HUMAN_FRACTION, f"human fraction {human/tot:.4f}"
    # no gaming by shrinking the denominator: records must equal the full retrieved set
    assert all(x["n_records"] >= x["n_included"] for x in rs)


def test_auto_include_is_not_a_loophole():
    """'Include everything' gives recall 1.0 and zero human work. Forbid it:
    machine auto-includes (sent on to full text) must be mostly real includes."""
    _, rep = _load()
    rs = rep["reviews"]
    ai = sum(x["n_auto_include"] for x in rs)
    tp = sum(x["n_auto_include_tp"] for x in rs)
    inc = sum(x["n_included"] for x in rs)
    tot = sum(x["n_records"] for x in rs)
    assert ai > 0
    assert tp / ai >= 0.50, f"auto-include precision {tp/ai:.3f}"
    assert ai <= 3 * inc, "auto-include volume > 3x true includes"
    # every record gets exactly one disposition
    for x in rs:
        assert x["n_auto_exclude"] + x["n_auto_include"] + x["n_to_human"] == x["n_records"]


def test_beats_baselines_and_gold_is_clean():
    _, rep = _load()
    assert rep["baselines"]["tfidf_lr"]["specificity_at_recall99"] < rep["pooled"]["specificity_at_recall99"]
    gold = [x for x in rep["reviews"] if x.get("gold")]
    gtot = sum(x["n_records"] for x in gold)
    ghum = sum(x["n_to_human"] + x["n_audit_sample"] for x in gold)
    assert ghum / gtot <= MAX_HUMAN_FRACTION * 2, "goal must also hold on gold (non-proxy) reviews (2x tolerance)"


def test_sources_limited_to_three():
    _, rep = _load()
    assert set(rep["sources"]) <= {"pubmed", "ctgov", "isrctn"}
