"""Three-way routing (auto-exclude / auto-include / human) and its threshold fitting.

Thresholds are fit ONLY on validation reviews. Fail-closed: if the score cannot safely
separate, records go to humans instead of being auto-excluded.
"""
import math

import numpy as np


def disposition(scores, t_low, t_high):
    s = np.asarray(scores, float)
    d = np.full(s.shape, "human", dtype=object)
    d[s < t_low] = "exclude"
    d[s >= t_high] = "include"
    return d


def fit_thresholds(scores, labels, target_recall=0.995, min_auto_include_precision=0.8):
    """t_low: largest threshold such that records with score < t_low contain at most
    (1-target_recall) of the positives. t_high: smallest threshold >= t_low with
    auto-include precision >= min_auto_include_precision (else +inf => nothing auto-included)."""
    s = np.asarray(scores, float)
    y = np.asarray(labels, int)
    if s.shape != y.shape or s.size == 0:
        raise ValueError("scores/labels mismatch or empty")
    npos = int(y.sum())
    if npos == 0:
        raise ValueError("no positives: cannot fit a recall-controlled threshold")
    order = np.argsort(s, kind="mergesort")
    ss, yy = s[order], y[order]
    allowed_miss = int(math.floor((1.0 - target_recall) * npos))
    cum_pos = np.cumsum(yy)  # positives among first i+1 records
    # exclude the first k records (all with score < t_low); need positives in them <= allowed_miss.
    # choose largest k such that cum_pos[k-1] <= allowed_miss and boundary is not inside a tie
    k = int(np.searchsorted(cum_pos, allowed_miss, side="right"))  # first index where cum_pos > allowed_miss
    # all records [0,k) have cum_pos<=allowed_miss ; back off to a tie-free boundary
    while k > 0 and k < ss.size and ss[k - 1] == ss[k]:
        k -= 1
    t_low = float(ss[k]) if k < ss.size else float("inf")
    if k == 0:
        t_low = float(ss[0]) if ss.size else 0.0
        t_low = min(t_low, float(np.nextafter(ss[0], -np.inf)))  # exclude nothing
    # auto-include threshold: scan candidate cut points from the top
    t_high = float("inf")
    uniq = np.unique(ss[ss >= t_low])[::-1]
    best = None
    tp = fp = 0
    for u in uniq:
        m = ss == u
        tp += int(yy[m].sum()); fp += int(m.sum() - yy[m].sum())
        if tp + fp >= 1 and tp / (tp + fp) >= min_auto_include_precision:
            best = float(u)
    if best is not None:
        t_high = best
    return float(t_low), float(max(t_high, t_low))


def review_report(scores, labels, review_ids, t_low, t_high, audit_rate=0.002, seed=0):
    s = np.asarray(scores, float); y = np.asarray(labels, int); r = np.asarray(review_ids)
    rng = np.random.default_rng(seed)
    out = []
    for rid in sorted(set(r.tolist())):
        m = r == rid
        d = disposition(s[m], t_low, t_high)
        yy = y[m]
        n = int(m.sum())
        n_ex, n_in, n_hu = int((d == "exclude").sum()), int((d == "include").sum()), int((d == "human").sum())
        n_aud = max(1, int(math.ceil(audit_rate * n)))
        ex_idx = np.flatnonzero(d == "exclude")
        n_aud = min(n_aud, max(1, ex_idx.size)) if ex_idx.size else 1
        out.append(dict(
            review_id=rid, n_records=n, n_included=int(yy.sum()),
            n_missed=int(yy[d == "exclude"].sum()),
            n_auto_exclude=n_ex, n_auto_include=n_in, n_auto_include_tp=int(yy[d == "include"].sum()),
            n_to_human=n_hu, n_audit_sample=n_aud,
        ))
    return out


def choose_budget_threshold(scores, budget_reads, grid=(5, 10, 15, 20, 25, 30, 35)):
    """Budgeted screening: given the screener's scores for EVERY record of a search (no labels needed), return (threshold, n_passed) for the LOWEST grid
    threshold (= highest recall) whose pass count fits the human reading budget (records). Returns None if even the highest grid threshold does not fit."""
    s = np.asarray(scores, float)
    if s.size == 0:
        raise ValueError("empty search")
    for t in sorted(grid):
        n = int((s >= t).sum())
        if n <= budget_reads:
            return t, n
    return None
