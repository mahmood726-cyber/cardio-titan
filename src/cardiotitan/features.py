"""Criteria-conditioned pair features for (review, record). Unsupervised text statistics only
(TF-IDF vocabulary fit on unlabeled universe text, never on labels)."""
import json
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .resolve import GENERIC_MESH

NOISE = GENERIC_MESH | {"bias", "randomized controlled trials as topic", "systematic reviews as topic"}
FEATS = ["cos_title", "cos_abs", "cos_title_r", "cos_abs_r", "cos_title_z", "mesh_overlap", "mesh_jacc", "mesh_overlap_r",
         "is_rct", "has_abs", "abs_len", "year_gap", "n_mesh", "cos_title_title"]


def doc_text(df):
    return (df["title"].fillna("") + " . " + df["abstract"].fillna("")).tolist()


def fit_tfidf(texts, max_features=200000):
    return TfidfVectorizer(lowercase=True, stop_words="english", ngram_range=(1, 2), min_df=3, max_features=max_features,
                           sublinear_tf=True, dtype=np.float32).fit(texts)


def _mesh(js):
    return {m.lower() for m in json.loads(js)} - NOISE


def _rank01(x):
    order = x.argsort().argsort()
    return order / max(1, len(x) - 1)


def pair_features(df, reviews_text, vec):
    """df: rows for ONE OR MORE reviews; returns DataFrame-like ndarray in FEATS order (row-aligned)."""
    X = np.zeros((len(df), len(FEATS)), dtype=np.float32)
    D = vec.transform(doc_text(df))
    Dt = vec.transform(df["title"].fillna("").tolist())
    revs = df["review_id"].values
    for rid in np.unique(revs):
        m = np.flatnonzero(revs == rid)
        rt = reviews_text[rid]
        qt = vec.transform([rt["title"]])
        qa = vec.transform([rt["title"] + " . " + rt["abstract"]])
        cos_t = (D[m] @ qt.T).toarray().ravel()
        cos_a = (D[m] @ qa.T).toarray().ravel()
        cos_tt = (Dt[m] @ qt.T).toarray().ravel()
        qm = {x.lower() for x in rt["mesh"]} - NOISE
        dm = [_mesh(j) for j in df["mesh"].values[m]]
        ov = np.array([len(qm & d) for d in dm], float)
        jc = np.array([len(qm & d) / max(1, len(qm | d)) for d in dm], float)
        X[m, 0], X[m, 1] = cos_t, cos_a
        X[m, 2], X[m, 3] = _rank01(cos_t), _rank01(cos_a)
        X[m, 4] = (cos_t - cos_t.mean()) / (cos_t.std() + 1e-6)
        X[m, 5], X[m, 6], X[m, 7] = ov, jc, _rank01(ov + 1e-3 * cos_t)
        X[m, 13] = cos_tt
    pt = [json.loads(j) for j in df["ptypes"].values]
    X[:, 8] = [1.0 if any(p in ("Randomized Controlled Trial",) for p in x) else 0.0 for x in pt]
    X[:, 9] = (df["abstract"].fillna("").str.len().values > 0).astype(np.float32)
    X[:, 10] = np.log1p(df["abstract"].fillna("").str.len().values)
    yr = np.array([int(y) if str(y).isdigit() else 0 for y in df["year"].values], float)
    ry = np.array([2026] * len(df), float)
    X[:, 11] = ry - yr
    X[:, 12] = [len(json.loads(j)) for j in df["mesh"].values]
    return X
