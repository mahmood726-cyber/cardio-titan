"""Tests for threshold fitting / dispositions. Written before implementation."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.operating import fit_thresholds, disposition, review_report  # noqa: E402


def synth(n_rev=20, n=400, sep=4.0, seed=0, prev=0.05):
    rng = np.random.default_rng(seed)
    s, y, r = [], [], []
    for k in range(n_rev):
        lab = (rng.random(n) < prev).astype(int)
        logit = rng.normal(0, 1, n) + sep * (lab - 0.5)
        s.append(1 / (1 + np.exp(-logit))); y.append(lab); r += [f"R{k}"] * n
    return np.concatenate(s), np.concatenate(y), np.array(r)


def test_thresholds_reach_target_recall_on_validation():
    s, y, r = synth()
    tl, th = fit_thresholds(s, y, target_recall=0.995, min_auto_include_precision=0.8)
    d = disposition(s, tl, th)
    kept = d != "exclude"
    assert y[kept].sum() / y.sum() >= 0.995
    assert tl <= th


def test_uninformative_model_fails_closed_to_human():
    rng = np.random.default_rng(1)
    s = rng.random(5000); y = (rng.random(5000) < 0.05).astype(int)
    tl, th = fit_thresholds(s, y, target_recall=0.995, min_auto_include_precision=0.8)
    d = disposition(s, tl, th)
    # nothing can be safely auto-excluded at 99.5% recall with a random score
    assert (d == "exclude").mean() < 0.02
    assert (d == "include").sum() == 0 or y[d == "include"].mean() >= 0.8


def test_no_positives_in_validation_raises():
    s = np.random.default_rng(2).random(100)
    try:
        fit_thresholds(s, np.zeros(100, int))
    except ValueError:
        return
    raise AssertionError("must refuse to fit with zero positives")


def test_report_counts_are_consistent_and_audit_counts_as_human():
    s, y, r = synth(n_rev=5)
    tl, th = fit_thresholds(s, y)
    rep = review_report(s, y, r, tl, th, audit_rate=0.002, seed=3)
    for x in rep:
        assert x["n_auto_exclude"] + x["n_auto_include"] + x["n_to_human"] == x["n_records"]
        assert x["n_audit_sample"] >= 1
        assert x["n_missed"] <= x["n_included"]
        assert x["n_auto_include_tp"] <= x["n_auto_include"]


def test_budget_threshold_picks_lowest_threshold_that_fits_budget():
    from cardiotitan.operating import choose_budget_threshold
    scores = np.array([3] * 50 + [12] * 20 + [22] * 15 + [40] * 10 + [90] * 5)          # 100 records
    grid = (5, 10, 15, 20, 25, 30, 35)
    # records passing each grid threshold: >=5: 50, >=10: 50, >=15: 30, >=20: 30, >=25: 15, >=30: 15, >=35: 15 (scores 3/12/22/40/90 x 50/20/15/10/5)
    assert choose_budget_threshold(scores, budget_reads=50, grid=grid) == (5, 50)      # lowest threshold already fits
    assert choose_budget_threshold(scores, budget_reads=49, grid=grid) == (15, 30)     # must skip 5 and 10 (50 > 49)
    assert choose_budget_threshold(scores, budget_reads=30, grid=grid) == (15, 30)
    assert choose_budget_threshold(scores, budget_reads=20, grid=grid) == (25, 15)
    assert choose_budget_threshold(scores, budget_reads=100, grid=grid)[0] == 5


def test_budget_threshold_fails_closed_when_nothing_fits_or_floor_not_allowed():
    from cardiotitan.operating import choose_budget_threshold
    scores = np.array([95] * 40 + [5] * 60)
    assert choose_budget_threshold(scores, budget_reads=10, grid=(5, 10, 15, 20)) is None      # 40 records >= every grid threshold
    try:
        choose_budget_threshold(np.array([]), budget_reads=10)
    except ValueError:
        return
    raise AssertionError("empty search must raise")
