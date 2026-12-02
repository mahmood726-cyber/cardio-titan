"""Grouped-CV with MedCPT embedding features (train+valid only; sealed untouched).
Variants: A) lexical feats + MedCPT cosines/ranks (LightGBM); B) + logistic head on (q*d, d) embeddings.
Usage: python scripts/07b_embed_cv.py [--folds 5]
"""
import argparse, io, json, sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.features import fit_tfidf, pair_features, doc_text  # noqa: E402
from cardiotitan.operating import fit_thresholds, disposition  # noqa: E402
from cardiotitan.split import base_id  # noqa: E402

EMB = ROOT / "data/processed/emb"


def load_emb():
    P, E = [], []
    for f in sorted(EMB.glob("shard_*.npz")):
        z = np.load(f, allow_pickle=False)
        P += z["pmids"].tolist(); E.append(z["emb"].astype(np.float32))
    E = np.concatenate(E)
    E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
    return {p: i for i, p in enumerate(P)}, E


def rank01(x):
    return x.argsort().argsort() / max(1, len(x) - 1)


def emb_feats(df, pidx, E):
    q = np.load(EMB / "queries.npz")
    qi = {r: i for i, r in enumerate(q["ids"].tolist())}
    qt = q["title"] / (np.linalg.norm(q["title"], axis=1, keepdims=True) + 1e-9)
    qa = q["abs"] / (np.linalg.norm(q["abs"], axis=1, keepdims=True) + 1e-9)
    D = E[[pidx[p] for p in df["pmid"]]]
    Q = qt[[qi[r] for r in df["review_id"]]]
    QA = qa[[qi[r] for r in df["review_id"]]]
    ct, ca = (D * Q).sum(1), (D * QA).sum(1)
    F = np.zeros((len(df), 6), np.float32)
    for rid in df["review_id"].unique():
        m = np.flatnonzero(df["review_id"].values == rid)
        F[m, 0], F[m, 1] = ct[m], ca[m]
        F[m, 2], F[m, 3] = rank01(ct[m]), rank01(ca[m])
        F[m, 4] = (ct[m] - ct[m].mean()) / (ct[m].std() + 1e-6)
        F[m, 5] = (ca[m] - ca[m].mean()) / (ca[m].std() + 1e-6)
    return F, D, Q * D


def frontier(s, y, target):
    tl, th = fit_thresholds(s, y, target_recall=target, min_auto_include_precision=0.8)
    d = disposition(s, tl, th)
    return dict(recall=round(float(y[d != "exclude"].sum() / y.sum()), 4), frac_exclude=round(float((d == "exclude").mean()), 4),
                frac_human=round(float((d == "human").mean()), 4), frac_auto_include=round(float((d == "include").mean()), 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", type=int, default=5)
    a = ap.parse_args()
    df = pd.read_parquet(ROOT / "data/processed/corpus.parquet")
    df = df[df["split"].isin(["train", "valid"])].reset_index(drop=True)
    pidx, E = load_emb()
    df = df[df["pmid"].isin(pidx)].reset_index(drop=True)
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    vec = fit_tfidf(doc_text(df))
    Xl = pair_features(df, texts, vec)
    Fe, D, QD = emb_feats(df, pidx, E)
    y = df["label"].values.astype(int)
    groups = df["review_id"].map(base_id).values
    XA = np.hstack([Xl, Fe])
    oofA, oofB = np.zeros(len(df)), np.zeros(len(df))
    for k, (tr, te) in enumerate(GroupKFold(n_splits=a.folds).split(XA, y, groups)):
        m = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=20, scale_pos_weight=10.0,
                               subsample=0.8, colsample_bytree=0.8, subsample_freq=1, random_state=0, verbose=-1)
        m.fit(XA[tr], y[tr]); oofA[te] = m.predict_proba(XA[te])[:, 1]
        Z = np.hstack([QD, D])
        lr = LogisticRegression(C=0.5, max_iter=300, class_weight={0: 1, 1: 8})
        lr.fit(Z[tr], y[tr]); pb = lr.predict_proba(Z[te])[:, 1]
        XB = np.hstack([XA, lr.predict_proba(Z)[:, 1:2]])
        # stack: use the head's score as an extra feature (fit on train rows -> optimistic on train; evaluate on test only)
        mb = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=30, scale_pos_weight=10.0,
                                random_state=0, verbose=-1)
        mb.fit(XB[tr], y[tr]); oofB[te] = mb.predict_proba(XB[te])[:, 1]
        print(f"fold {k} done", flush=True)
    res = {}
    for name, s in (("A_lex+medcpt_cos", oofA), ("B_stack_lr_head", oofB)):
        res[name] = {"auc": round(float(roc_auc_score(y, s)), 4), "r95": frontier(s, y, 0.95), "r99": frontier(s, y, 0.99)}
        print(name, json.dumps(res[name]))
    (ROOT / "outputs/embed_cv.json").write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main()
