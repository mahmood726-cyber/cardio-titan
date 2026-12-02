"""Realistic search-like pools for selected reviews: broad MeSH-OR + RCT-filter PubMed search (date <= review year), capped, with the
review's verified positives guaranteed present. Labels: verified positives = 1, everything else = 0 (unlabeled eligible trials count as
negatives => specificity is a lower bound). Usage: python scripts/20_build_realistic_pools.py --split train --n-reviews 4 --cap 500 --out pools_dev.parquet"""
import argparse, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from collections import Counter  # noqa: E402
from cardiotitan.corpus import PUB_NOISE  # noqa: E402
from cardiotitan.realistic import build_query  # noqa: E402

NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum",
               "Retraction of Publication", "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="train")
    ap.add_argument("--n-reviews", type=int, default=4)
    ap.add_argument("--all-reviews", action="store_true")
    ap.add_argument("--min-pos", type=int, default=8)
    ap.add_argument("--cap", type=int, default=500)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--review-ids", nargs="*", default=None)
    a = ap.parse_args()
    corpus = pd.read_parquet(ROOT / "data/processed/corpus.parquet")
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    d = corpus if a.split == "any" else corpus[corpus.split == a.split]
    npos = d[d.label == 1].groupby("review_id").size()
    cand = d[d.review_id.isin(npos[npos >= a.min_pos].index)].drop_duplicates("review_id")[["review_id", "split_key"]]
    if not a.all_reviews:
        cand = cand.drop_duplicates("split_key")
    cand = cand.sample(frac=1, random_state=a.seed)
    chosen = a.review_ids or cand["review_id"].tolist()[: (10 ** 6 if a.all_reviews else a.n_reviews)]
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    rng = np.random.default_rng(a.seed)
    rows, info = [], []
    for rid in chosen:
        t = texts[rid]
        pos = d[(d.review_id == rid) & (d.label == 1)]
        pos_ids = list(pos.pmid)
        ry = int(max(int(y) for y in pos.year if str(y).isdigit()) if len(pos) else 2026)
        mesh = list(t["mesh"])
        if len([m for m in mesh if m.lower() not in PUB_NOISE]) < 2:   # no/poor MeSH on the review record: borrow the topic from its trials
            cnt = Counter(m for j in pos.mesh for m in json.loads(j) if m.lower() not in PUB_NOISE)
            mesh += [m for m, _ in cnt.most_common(6) if m not in mesh]
        q = build_query(mesh, ry)
        if q is None:
            print(f"{rid}: no topical MeSH -> skipped"); continue
        v = pubmed.cached_search(q, cache, maxdate=str(ry + 1), cap=9999)
        ids = [p for p in v["ids"] if p not in set(pos_ids)]
        n_total = len(ids) + len(pos_ids)
        if len(ids) > a.cap - len(pos_ids):
            ids = list(rng.choice(ids, size=a.cap - len(pos_ids), replace=False))
        recs = pubmed.fetch_records(ids + pos_ids, cache)
        n_in_search = len(set(v["ids"]) & set(pos_ids))
        for p in ids + pos_ids:
            r = recs.get(p)
            if r is None or (set(r["ptypes"]) & NOT_PRIMARY):
                continue
            rows.append(dict(review_id=rid, pmid=p, title=r["title"], abstract=r["abstract"], year=r["year"], label=int(p in set(pos_ids)),
                             mesh=json.dumps(r["mesh"]), ptypes=json.dumps(r["ptypes"])))
        info.append(dict(review_id=rid, n_hits=v["count"], n_pool=sum(1 for x in rows if x["review_id"] == rid), n_pos=len(pos_ids),
                         pos_in_search=n_in_search, query=q))
        print(f"{rid}: hits={v['count']} pool={info[-1]['n_pool']} pos={len(pos_ids)} (retrieved by the search itself: {n_in_search}) | {t['title'][:60]}", flush=True)
    df = pd.DataFrame(rows)
    assert len(df) > 0 and df.label.sum() > 0, "no pools built"
    df.to_parquet(ROOT / "data/processed" / a.out, index=False)
    (ROOT / "data/processed" / (a.out + ".info.json")).write_text(json.dumps(info), encoding="utf-8")
    print(df.groupby("review_id").agg(n=("pmid", "size"), pos=("label", "sum")).to_string())


if __name__ == "__main__":
    main()
