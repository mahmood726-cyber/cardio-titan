"""Leave-one-gold-review-out on REAL screening pools (Cohen cardiology drug classes). Label = abstract-level include.
Text model: sparse TF-IDF (word 1-2gram) of title+abstract + criteria-cosine features, class-weighted logistic regression.
Optionally adds the synthetic-topical Cochrane corpus to training (--with-cochrane).
"""
import argparse, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.features import fit_tfidf, doc_text  # noqa: E402
from cardiotitan.operating import fit_thresholds, disposition  # noqa: E402


def frontier(s, y, target):
    tl, th = fit_thresholds(s, y, target_recall=target, min_auto_include_precision=0.8)
    d = disposition(s, tl, th)
    return dict(recall=round(float(y[d != "exclude"].sum() / y.sum()), 4), exclude=round(float((d == "exclude").mean()), 4),
                human=round(float((d == "human").mean()), 4), auto_inc=round(float((d == "include").mean()), 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-cochrane", action="store_true")
    ap.add_argument("--C", type=float, default=4.0)
    a = ap.parse_args()
    g = pd.read_parquet(ROOT / "data/processed/gold_cohen.parquet")
    extra = None
    if a.with_cochrane:
        c = pd.read_parquet(ROOT / "data/processed/corpus.parquet")
        extra = c[c["split"].isin(["train", "valid"])]
    vec = fit_tfidf(doc_text(g) + (doc_text(extra) if extra is not None else []))
    Xg = vec.transform(doc_text(g))
    y = g["label"].values.astype(int)
    rids = g["review_id"].values
    oof = np.zeros(len(g))
    Xe = vec.transform(doc_text(extra)) if extra is not None else None
    for r in np.unique(rids):
        te = rids == r
        Xtr = Xg[~te]; ytr = y[~te]
        if Xe is not None:
            Xtr = sp.vstack([Xtr, Xe]); ytr = np.concatenate([ytr, extra["label"].values.astype(int)])
        lr = LogisticRegression(C=a.C, max_iter=400, class_weight={0: 1, 1: 6}, solver="liblinear")
        lr.fit(Xtr, ytr)
        oof[te] = lr.predict_proba(Xg[te])[:, 1]
    print("variant:", "gold+cochrane" if a.with_cochrane else "gold-only LOO")
    print("pooled AUC:", round(roc_auc_score(y, oof), 4))
    for t in (0.95, 0.99):
        print(f"  pooled r>={t}:", json.dumps(frontier(oof, y, t)))
    for r in np.unique(rids):
        m = rids == r
        print(f"  {r}: AUC={roc_auc_score(y[m], oof[m]):.3f}  r99:", json.dumps(frontier(oof[m], y[m], 0.99)), " r95:", json.dumps(frontier(oof[m], y[m], 0.95)))


if __name__ == "__main__":
    main()
