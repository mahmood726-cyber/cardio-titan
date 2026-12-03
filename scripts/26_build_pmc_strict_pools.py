"""Pools for NEW, never-screened PMC meta-analyses whose positives come from 'characteristics of included studies' tables (screener-independent).
Positives need NOT be in the stored RCT universe: they are fetched from PubMed and kept only if PubMed-tagged as a trial. A review qualifies if >= MIN_POS such positives and
>= 60% of its table-cited PMIDs are trials (RCT meta-analysis, not observational/diagnostic). Pool = positives (cap) + random sample of a broad MeSH-OR+RCT-filter search (cap total).
Usage: python scripts/26_build_pmc_strict_pools.py --n-reviews 30 --cap 150 --seed 0 --out pools_pmcstrict.parquet"""
import argparse, glob, io, json, os, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from collections import Counter  # noqa: E402
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.corpus import PUB_NOISE  # noqa: E402
from cardiotitan.pmc import extract_strict  # noqa: E402
from cardiotitan.realistic import build_query  # noqa: E402

TRIAL = {"Randomized Controlled Trial", "Controlled Clinical Trial", "Clinical Trial", "Pragmatic Clinical Trial", "Equivalence Trial"}
NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum",
               "Retraction of Publication", "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}
MIN_POS, POS_CAP = 5, 40


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-reviews", type=int, default=30)
    ap.add_argument("--cap", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--exclude-dirs", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*", default=None, help="restrict to these review ids")
    a = ap.parse_args()
    used = set()
    for d in a.exclude_dirs:
        for f in glob.glob(str(Path(d) / "key_DO_NOT_READ.csv")):
            used |= set(pd.read_csv(f).rid)
    meta = {}
    for fn in ("pmc_reviews.json", "pmc_reviews_wide.json", "pmc_reviews_topics.json"):
        for r in json.loads((ROOT / "data/processed" / fn).read_text(encoding="utf-8")):
            meta.setdefault(r["review_id"], r)
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    cand = []
    for rid, r in sorted(meta.items()):
        xp = ROOT / "data/raw/pmc" / f"{rid}.xml"
        if rid in used or not xp.exists() or (a.only and rid not in a.only):
            continue
        st = extract_strict(xp.read_text(encoding="utf-8"))["pmids"]
        if len(st) >= MIN_POS:
            cand.append((rid, r, st))
    print(f"new candidate reviews with >= {MIN_POS} table-cited PMIDs: {len(cand)}", flush=True)
    allp = sorted({p for _, _, st in cand for p in st})
    recs = pubmed.fetch_records(allp, cache)
    ok = []
    for rid, r, st in cand:
        trials = [p for p in st if p in recs and (set(recs[p]["ptypes"]) & TRIAL) and not (set(recs[p]["ptypes"]) & NOT_PRIMARY)]
        if len(trials) >= MIN_POS and len(trials) / len(st) >= 0.6:
            ok.append((rid, r, st, trials))
    print(f"qualifying RCT meta-analyses (>= {MIN_POS} PubMed-tagged trials and >= 60% of cited PMIDs are trials): {len(ok)}", flush=True)
    rng = np.random.default_rng(a.seed)
    order = rng.permutation(len(ok))[: a.n_reviews]
    rows, texts, info = [], {}, []
    for ix in order:
        rid, r, st, trials = ok[ix]
        pos = trials[:POS_CAP] if len(trials) <= POS_CAP else list(rng.choice(trials, POS_CAP, replace=False))
        mesh = list(r["review_mesh"])
        if len([m for m in mesh if m.lower() not in PUB_NOISE]) < 2:
            cnt = Counter(m for p in trials for m in recs[p]["mesh"] if m.lower() not in PUB_NOISE)
            mesh += [m for m, _ in cnt.most_common(6) if m not in mesh]
        q = build_query(mesh, 2100)
        if q is None:
            print(rid, "no topical MeSH -> skipped"); continue
        yrs = [int(recs[p]["year"]) for p in trials if str(recs[p]["year"]).isdigit()]
        ry = max(yrs) if yrs else 2026
        v = pubmed.cached_search(q, cache, maxdate=str(ry + 1), cap=9999)
        known = set(st)                                   # never sample the review's own cited trials as negatives
        ids = [p for p in v["ids"] if p not in known]
        k = max(0, a.cap - len(pos))
        if len(ids) > k:
            ids = list(rng.choice(ids, size=k, replace=False))
        got = pubmed.fetch_records(ids, cache)
        n_in = 0
        for p in pos + ids:
            x = recs.get(p) or got.get(p)
            if x is None or (set(x["ptypes"]) & NOT_PRIMARY and p not in pos):
                continue
            rows.append(dict(review_id=rid, pmid=p, title=x["title"], abstract=x["abstract"], year=x["year"], label=int(p in pos),
                             mesh=json.dumps(x["mesh"]), ptypes=json.dumps(x["ptypes"])))
            n_in += 1
        texts[rid] = dict(title=r["review_title"], abstract=r["review_abstract"], mesh=r["review_mesh"])
        info.append(dict(review_id=rid, hits=v["count"], pool=n_in, pos=len(pos), cited=len(st)))
        print(f"{rid}: hits={v['count']} pool={n_in} pos={len(pos)}/{len(st)} cited | {r['review_title'][:60]}", flush=True)
    df = pd.DataFrame(rows)
    assert df.label.sum() > 0
    df.to_parquet(ROOT / "data/processed" / a.out, index=False)
    (ROOT / "data/processed" / (a.out + ".texts.json")).write_text(json.dumps(texts), encoding="utf-8")
    print(f"DONE reviews={df.review_id.nunique()} records={len(df)} includes={int(df.label.sum())} negatives={int((df.label == 0).sum())}")


if __name__ == "__main__":
    main()
