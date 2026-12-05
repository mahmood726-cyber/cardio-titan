"""Pre-registration U pipeline, step by step (data/processed/u_reviews.json from scripts/34 --exclude-other-mined).
  python scripts/40_fresh_pools.py criteria --dir DIR   writes DIR/q_XX.json {criteria} per review + key files (review id order) for the blind AI searcher
  python scripts/40_fresh_pools.py build --dir DIR [--cap 100] [--seed 0]   reads DIR/queries.json {rid: query}; runs query AND Cochrane RCT filter, 2016+ window; builds pools
Pool per review: retrieved table-verified, PubMed-tagged trials (positives, cap 40) + random sample of other hits (cap total); records real hit count."""
import argparse, io, json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.criteria import build_criteria  # noqa: E402
TRIAL = {"Randomized Controlled Trial", "Controlled Clinical Trial", "Clinical Trial", "Pragmatic Clinical Trial", "Equivalence Trial"}
NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum", "Retraction of Publication",
               "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}
RCT_FILTER = ("(randomized controlled trial[pt] OR controlled clinical trial[pt] OR randomized[tiab] OR placebo[tiab] OR drug therapy[sh] OR randomly[tiab] "
              "OR trial[tiab] OR groups[tiab]) NOT (animals[mh] NOT humans[mh])")


def load(name="u_reviews.json"):
    return json.loads((ROOT / "data/processed" / name).read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["criteria", "build"]); ap.add_argument("--dir", required=True)
    ap.add_argument("--cap", type=int, default=100); ap.add_argument("--reviews", default="u_reviews.json"); ap.add_argument("--tag", default="u", help="output tag: pools_<tag>.parquet, <tag>_search_survey.csv (pre-registration AA uses u2)"); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); D = Path(a.dir); D.mkdir(parents=True, exist_ok=True)
    revs = load(a.reviews)
    if a.mode == "criteria":
        order = []
        for i, r in enumerate(revs):
            t = dict(title=r["review_title"], abstract=r["review_abstract"])
            (D / f"q_{i:02d}.json").write_text(json.dumps(dict(criteria=build_criteria(t))), encoding="utf-8")
            order.append(r["review_id"])
        (D / "order_DO_NOT_READ.json").write_text(json.dumps(order), encoding="utf-8")
        print("wrote", len(order), "criteria files")
        return
    Q = json.loads((D / "queries.json").read_text(encoding="utf-8"))
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    rng = np.random.default_rng(a.seed); rows, surv, texts = [], [], {}
    for r in revs:
        rid = r["review_id"]; q = Q.get(rid)
        if not q:
            surv.append(dict(review_id=rid, status="no query")); continue
        pos_all = r["pmids"]; recs = pubmed.fetch_records(pos_all, cache)
        pos = [p for p in pos_all if p in recs and (set(recs[p]["ptypes"]) & TRIAL) and not (set(recs[p]["ptypes"]) & NOT_PRIMARY)
               and str(recs[p]["year"]).isdigit() and int(recs[p]["year"]) >= 2016]
        yrs = [int(recs[p]["year"]) for p in pos]
        try:
            v = pubmed.cached_search(f"({q}) AND ({RCT_FILTER})", cache, mindate="2016/01/01", maxdate=str((max(yrs) if yrs else 2026) + 1), cap=20000)
        except pubmed.PubMedError as e:
            surv.append(dict(review_id=rid, status=f"search error {str(e)[:60]}")); continue
        if v["count"] > 20000:
            surv.append(dict(review_id=rid, status="search failure >20000 hits", hits=v["count"])); continue
        ids = set(v["ids"]); retrieved = [p for p in pos if p in ids][:40]
        others = [h for h in v["ids"] if h not in set(pos_all)]
        samp = [str(x) for x in rng.choice(others, size=min(max(0, a.cap - len(retrieved)), len(others)), replace=False)] if others else []
        got = pubmed.fetch_records(samp, cache)
        n_neg = 0
        for p in retrieved + samp:
            x = recs.get(p) or got.get(p)
            if x is None or (p not in retrieved and set(x["ptypes"]) & NOT_PRIMARY):
                continue
            rows.append(dict(review_id=rid, pmid=p, title=x["title"], abstract=x["abstract"], year=x["year"], label=int(p in retrieved),
                             mesh=json.dumps(x["mesh"]), ptypes=json.dumps(x["ptypes"])))
        surv.append(dict(review_id=rid, status="ok", hits=v["count"], n_pos=len(pos), n_retrieved=len(retrieved), search_recall=round(len(retrieved) / len(pos), 3) if pos else None,
                         n_sampled=len(samp), n_others=len(others)))
        texts[rid] = dict(title=r["review_title"], abstract=r["review_abstract"], mesh=r["review_mesh"])
    df = pd.DataFrame(rows); df.to_parquet(ROOT / f"data/processed/pools_{a.tag}.parquet", index=False)
    (ROOT / f"data/processed/pools_{a.tag}.parquet.texts.json").write_text(json.dumps(texts), encoding="utf-8")
    pd.DataFrame(surv).to_csv(ROOT / f"outputs/{a.tag}_search_survey.csv", index=False)
    print(pd.DataFrame(surv).to_string(index=False)); print(f"pools: reviews={df.review_id.nunique()} records={len(df)} includes={int(df.label.sum())}")


if __name__ == "__main__":
    main()
