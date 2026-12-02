"""MedCPT embedding features (cosine of review criteria vs record, within-review ranks)."""
from pathlib import Path

import numpy as np

EMB = Path(__file__).resolve().parents[2] / "data" / "processed" / "emb"


def load_emb():
    P, E = [], []
    for f in sorted(EMB.glob("shard_*.npz")):
        z = np.load(f, allow_pickle=False)
        P += z["pmids"].tolist()
        E.append(z["emb"].astype(np.float32))
    E = np.concatenate(E)
    E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
    return {p: i for i, p in enumerate(P)}, E


def _rank01(x):
    return x.argsort().argsort() / max(1, len(x) - 1)


def emb_feats(df, pidx, E):
    q = np.load(EMB / "queries.npz")
    qi = {r: i for i, r in enumerate(q["ids"].tolist())}
    n = lambda a: a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)
    qt, qa = n(q["title"]), n(q["abs"])
    D = E[[pidx[p] for p in df["pmid"]]]
    ct = (D * qt[[qi[r] for r in df["review_id"]]]).sum(1)
    ca = (D * qa[[qi[r] for r in df["review_id"]]]).sum(1)
    F = np.zeros((len(df), 6), np.float32)
    rv = df["review_id"].values
    for rid in np.unique(rv):
        m = np.flatnonzero(rv == rid)
        F[m, 0], F[m, 1] = ct[m], ca[m]
        F[m, 2], F[m, 3] = _rank01(ct[m]), _rank01(ca[m])
        F[m, 4] = (ct[m] - ct[m].mean()) / (ct[m].std() + 1e-6)
        F[m, 5] = (ca[m] - ca[m].mean()) / (ca[m].std() + 1e-6)
    return F
