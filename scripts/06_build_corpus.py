"""Assemble data/processed/corpus.parquet from Cochrane (label-resolved) + PMC-mined reviews, offline against the stored
PubMed universe. Reviews sharing trials are clustered; the pre-registered split hash is applied to the CLUSTER key
(smallest member id) so a trial never spans splits. Leakage guard: a PMID lives in one split only (sealed>valid>train).
Usage: python scripts/06_build_corpus.py [--cap 1500] [--dev]
"""
import argparse, io, json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.corpus import build_index, label_review, label_review_pmids, cluster_reviews  # noqa: E402
from cardiotitan.split import split_of  # noqa: E402

PRIO = {"sealed": 0, "valid": 1, "train": 2}
MIN_POS = 5  # reviews with fewer verified positives cannot support a per-review recall estimate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=1500)
    ap.add_argument("--dev", action="store_true", help="partial-cache DEVELOPMENT run -> data/processed/dev (never evidence)")
    ap.add_argument("--pmc-files", nargs="*", default=["pmc_reviews.json"], help="PMC review json files under data/processed (union by review_id)")
    ap.add_argument("--out-name", default="", help="write to data/processed/<out-name>/ instead of data/processed/")
    a = ap.parse_args()
    proc = ROOT / "data/processed"
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    if a.dev:
        recd = {}
        for pm_, js in cache.db.execute("select pmid, js from rec"):
            r_ = json.loads(js)
            if {"Randomized Controlled Trial", "Controlled Clinical Trial"} & set(r_["ptypes"]):
                recd[pm_] = r_
        print("DEV partial universe:", len(recd), flush=True)
    else:
        ids = json.loads((proc / "pubmed_universe_ids.json").read_text(encoding="utf-8"))
        recd = cache.get_many(ids)
        assert len(recd) >= 0.98 * len(ids), f"universe incomplete: {len(recd)}/{len(ids)}"
    NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum",
                   "Retraction of Publication", "Retracted Publication", "Practice Guideline", "Guideline", "Consensus Development Conference",
                   "Biography", "Interview", "Case Reports", "Congress", "Legal Cases", "Expression of Concern"}
    n0 = len(recd)
    recd = {k: v for k, v in recd.items() if not (set(v["ptypes"]) & NOT_PRIMARY)}
    print(f"universe after dropping secondary/non-trial publication types: {len(recd)} (removed {n0 - len(recd)})", flush=True)
    records = list(recd.values())
    byid = {r["pmid"]: r for r in records}
    idx = build_index(records)

    coch = {r["review_id"]: r for r in json.loads((proc / "reviews_raw.json").read_text(encoding="utf-8"))}
    keep = json.loads((proc / "cardio_whitelist.json").read_text(encoding="utf-8"))
    pmc = {}
    for fn in a.pmc_files:
        pp = proc / fn
        if pp.exists():
            for r in json.loads(pp.read_text(encoding="utf-8")):
                pmc.setdefault(r["review_id"], r)
    print(f"cochrane whitelist={len(keep)} pmc reviews={len(pmc)}", flush=True)

    labeled, texts, rstats = {}, {}, []
    for rid in keep:
        rev = coch[rid]
        out = label_review(rev, idx, records, cap=a.cap, seed=0)
        labeled[rid] = out
        texts[rid] = dict(title=rev["review_title"], abstract=rev["review_abstract"], mesh=rev["review_mesh"])
        rstats.append(dict(review_id=rid, source="cochrane", n_listed=len(rev["studies"]), n_pos=len(out["positives"]), n_neg=len(out["negatives"])))
    for rid, rev in pmc.items():
        out = label_review_pmids(rev, records, cap=a.cap, seed=0)
        labeled[rid] = out
        texts[rid] = dict(title=rev["review_title"], abstract=rev["review_abstract"], mesh=rev["review_mesh"])
        rstats.append(dict(review_id=rid, source="pmc", n_listed=len(rev["pmids"]), n_pos=len(out["positives"]), n_neg=len(out["negatives"])))
    usable = {rid for rid, o in labeled.items() if len(o["positives"]) >= MIN_POS and o["negatives"]}
    print(f"usable reviews (>= {MIN_POS} verified positives + a topical pool): {len(usable)}", flush=True)
    key = cluster_reviews({rid: set(labeled[rid]["positives"]) for rid in usable})

    rows = []
    for rid in sorted(usable):
        out = labeled[rid]
        sk = key[rid]
        sp = split_of(sk)
        for lab, plist in ((1, out["positives"]), (0, [r["pmid"] for r in out["negatives"]])):
            for p in plist:
                r = byid[p]
                rows.append(dict(review_id=rid, split_key=sk, split=sp, pmid=p, nct_id=(r["nct"][0] if r["nct"] else None),
                                 doi=r["doi"] or None, title=r["title"], abstract=r["abstract"], year=r["year"], label=lab,
                                 neg_source=None if lab else "topical_universe", ptypes=json.dumps(r["ptypes"]), mesh=json.dumps(r["mesh"])))
    df = pd.DataFrame(rows)
    assert len(df) > 0 and df["label"].sum() > 0, "empty corpus: blocker"
    df["prio"] = df["split"].map(PRIO)
    best = df.groupby("pmid")["prio"].min()
    df = df[df["prio"] == df["pmid"].map(best)].drop(columns="prio").drop_duplicates(["review_id", "pmid"])
    # trial-level guard: sibling publications of one registered trial (same NCT, different PMID) must not span splits
    for hi, los in (("sealed", ("valid", "train")), ("valid", ("train",))):
        ncts = set(df.loc[(df.split == hi) & df.nct_id.notna(), "nct_id"])
        df = df[~((df.split.isin(los)) & df.nct_id.isin(ncts))]
    # a review whose positives were taken by a higher-priority split can no longer be evaluated: drop it
    npos = df[df.label == 1].groupby("review_id").size()
    ok = set(npos[npos >= MIN_POS].index)
    df = df[df["review_id"].isin(ok)]
    out_dir = proc / ("dev" if a.dev else a.out_name)
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "corpus.parquet", index=False)
    (out_dir / "review_ids.json").write_text(json.dumps(sorted(set(df["review_id"]))), encoding="utf-8")
    (out_dir / "reviews_text.json").write_text(json.dumps({k: v for k, v in texts.items() if k in set(df["review_id"])}), encoding="utf-8")
    rs = pd.DataFrame(rstats)
    rs["in_corpus"] = rs["review_id"].isin(set(df["review_id"]))
    rs.to_csv(out_dir / "review_stats.csv", index=False)
    print(df.groupby("split").agg(reviews=("review_id", "nunique"), clusters=("split_key", "nunique"), rows=("pmid", "size"), pos=("label", "sum")))
    for src in ("cochrane", "pmc"):
        s = rs[rs.source == src]
        print(f"{src}: reviews={len(s)} in_corpus={int(s.in_corpus.sum())} verified/listed positives={s.n_pos.sum()}/{s.n_listed.sum()}")
    print("abstract present:", round((df["abstract"].fillna("").str.len() > 0).mean(), 3))


if __name__ == "__main__":
    main()
