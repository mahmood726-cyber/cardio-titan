"""Assemble data/processed/corpus.parquet from reviews + the stored PubMed universe (offline).
Split priority sealed > valid > train for any PMID appearing in several splits (leakage guard).
Usage: python scripts/06_build_corpus.py [--cap 1500]
"""
import argparse, io, json, sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.corpus import build_index, label_review  # noqa: E402
from cardiotitan.split import split_of  # noqa: E402

PRIO = {"sealed": 0, "valid": 1, "train": 2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=1500)
    ap.add_argument("--dev", action="store_true", help="partial-cache DEVELOPMENT run -> data/processed/dev (never evidence)")
    a = ap.parse_args()
    cache = pubmed.Cache(ROOT / "data/raw/pubmed_cache.sqlite")
    if a.dev:
        recd = {}
        for pm_, js in cache.db.execute("select pmid, js from rec"):
            r_ = json.loads(js)
            if {"Randomized Controlled Trial", "Controlled Clinical Trial"} & set(r_["ptypes"]):
                recd[pm_] = r_
        print("DEV partial universe:", len(recd), flush=True)
    else:
        ids = json.loads((ROOT / "data/processed/pubmed_universe_ids.json").read_text(encoding="utf-8"))
        recd = cache.get_many(ids)
        assert len(recd) >= 0.98 * len(ids), f"universe incomplete: {len(recd)}/{len(ids)}"
    records = list(recd.values())
    idx = build_index(records)
    revs = {r["review_id"]: r for r in json.loads((ROOT / "data/processed/reviews_raw.json").read_text(encoding="utf-8"))}
    keep = json.loads((ROOT / "data/processed/cardio_whitelist.json").read_text(encoding="utf-8"))
    rows, rstats, texts = [], [], {}
    for rid in keep:
        rev = revs[rid]
        out = label_review(rev, idx, records, cap=a.cap, seed=0)
        sp = split_of(rid)
        texts[rid] = dict(title=rev["review_title"], abstract=rev["review_abstract"], mesh=rev["review_mesh"])
        n_st = len(rev["studies"])
        rstats.append(dict(review_id=rid, split=sp, n_studies=n_st, n_pos=len(out["positives"]), n_neg=len(out["negatives"]),
                           resolved_frac=len(out["positives"]) / max(1, n_st), terms=out["terms"], **{"st_" + k: v for k, v in out["stats"].items()}))
        byid = {r["pmid"]: r for r in records}
        for lab, plist in ((1, out["positives"]), (0, [r["pmid"] for r in out["negatives"]])):
            for p in plist:
                r = byid[p]
                rows.append(dict(review_id=rid, split=sp, pmid=p, nct_id=(r["nct"][0] if r["nct"] else None), doi=r["doi"] or None,
                                 title=r["title"], abstract=r["abstract"], year=r["year"], label=lab,
                                 neg_source=None if lab else "topical_universe", ptypes=json.dumps(r["ptypes"]), mesh=json.dumps(r["mesh"])))
    df = pd.DataFrame(rows)
    assert len(df) > 0 and df["label"].sum() > 0, "empty corpus: blocker"
    # leakage guard: a PMID may live in only one split (sealed > valid > train)
    df["prio"] = df["split"].map(PRIO)
    best = df.groupby("pmid")["prio"].min()
    df = df[df["prio"] == df["pmid"].map(best)].drop(columns="prio")
    # within-split duplicates across reviews are fine (different review criteria); within a review dedupe
    df = df.drop_duplicates(["review_id", "pmid"])
    out = ROOT / "data/processed" / ("dev" if a.dev else "")
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / "corpus.parquet", index=False)
    (out / "review_ids.json").write_text(json.dumps(sorted(set(df["review_id"]))), encoding="utf-8")
    (out / "reviews_text.json").write_text(json.dumps(texts), encoding="utf-8")
    rs = pd.DataFrame(rstats)
    rs.to_csv(out / "review_stats.csv", index=False)
    print(df.groupby("split").agg(reviews=("review_id", "nunique"), rows=("pmid", "size"), pos=("label", "sum")))
    print("resolve rate (positives / listed studies):", round(rs["n_pos"].sum() / rs["n_studies"].sum(), 3))
    print("reviews with <3 resolved positives:", int((rs["n_pos"] < 3).sum()), "of", len(rs))
    print("abstract present:", round((df["abstract"].fillna("").str.len() > 0).mean(), 3))


if __name__ == "__main__":
    main()
