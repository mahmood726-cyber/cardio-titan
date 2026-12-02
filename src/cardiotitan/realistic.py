"""Realistic, search-like candidate pools + a free lexical prefilter for the cascade."""
import json

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .corpus import PUB_NOISE

RCT_FILTER = '("randomized controlled trial"[pt] OR "controlled clinical trial"[pt] OR randomized[tiab] OR randomised[tiab] OR placebo[tiab])'


def build_query(review_mesh, max_year, max_terms=3):
    """Broad search a reviewer might run: OR of the review's first topical MeSH terms AND an RCT filter, date <= review year."""
    terms = []
    for m in review_mesh:
        if m.lower() in PUB_NOISE or m in terms:
            continue
        terms.append(m)
        if len(terms) >= max_terms:
            break
    if not terms:
        return None
    return "(" + " OR ".join(f'"{t}"[MeSH Terms]' for t in terms) + ") AND " + RCT_FILTER


def lexical_scores(criteria_text, review_mesh, docs):
    """Cheap relevance score per doc: tf-idf cosine to the criteria text + MeSH overlap bonus. docs: dicts with title, abstract, mesh(json)."""
    texts = [(d["title"] or "") + " " + (d.get("abstract") or "") for d in docs]
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2), min_df=1).fit(texts + [criteria_text])
    D, Q = vec.transform(texts), vec.transform([criteria_text])
    cos = (D @ Q.T).toarray().ravel()
    qm = {m.lower() for m in review_mesh} - PUB_NOISE
    bonus = np.array([len(qm & {m.lower() for m in json.loads(d["mesh"])}) if isinstance(d["mesh"], str) else 0 for d in docs], float)
    return cos + 0.05 * bonus


def keep_mask(scores, keep_frac):
    n = len(scores)
    k = max(1, int(np.ceil(keep_frac * n)))
    idx = np.argsort(-scores, kind="mergesort")[:k]
    m = np.zeros(n, bool)
    m[idx] = True
    return m
