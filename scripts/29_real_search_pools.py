"""Run each PMC review's OWN printed PubMed strategy (extracted by cardiotitan.searchstr) and measure: hits, and the share of its table-verified positives the real search retrieves.
Builds realistic pools from the REAL results for qualifying reviews (hits 100-20,000 and search recall >= 0.6). Usage: python scripts/29_real_search_pools.py [--cap 150] [--max-reviews 12] --out pools_real.parquet"""
import argparse, glob, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.pmc import extract_strict  # noqa: E402
from cardiotitan.searchstr import extract_pubmed_query  # noqa: E402

TRIAL = {"Randomized Controlled Trial", "Controlled Clinical Trial", "Clinical Trial", "Pragmatic Clinical Trial", "Equivalence Trial"}
NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum", "Retraction of Publication",
               "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}


RCT_FILTER = ("(randomized controlled trial[pt] OR controlled clinical trial[pt] OR randomized[tiab] OR placebo[tiab] OR drug therapy[sh] OR randomly[tiab] "
              "OR trial[tiab] OR groups[tiab]) NOT (animals[mh] NOT humans[mh])")      # Cochrane Handbook ch. 4, sensitivity-maximising (2008 revision)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-year", type=int, default=None, help="positives and search restricted to publication year >= this (pre-registration J: 2016)")
    ap.add_argument("--rct-filter", action="store_true", help="AND the Cochrane sensitivity-maximising RCT filter onto each review's own strategy")
    ap.add_argument("--only", nargs="*", default=None, help="restrict to these review ids")
    ap.add_argument("--cap", type=int, default=150)
    ap.add_argument("--max-reviews", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--survey-only", action="store_true")
    ap.add_argument("--exclude-dirs", nargs="*", default=[])
    ap.add_argument("--out", default="pools_real.parquet")
    a = ap.parse_args()
    used = set()
    for d in a.exclude_dirs:
        for f in glob.glob(str(Path(d) / "key_DO_NOT_READ.csv")):
            used |= set(pd.read_csv(f).rid)
    meta = {}
    for fn in ("pmc_reviews.json", "pmc_reviews_wide.json", "pmc_reviews_topics.json", "pmc_reviews_topics2.json"):
        for r in json.loads((ROOT / "data/processed" / fn).read_text(encoding="utf-8")):
            meta.setdefault(r["review_id"], r)
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    rng = np.random.default_rng(a.seed)
    surv, pools, texts = [], [], {}
    for rid, r in sorted(meta.items()):
        xp = ROOT / "data/raw/pmc" / f"{rid}.xml"
        if not xp.exists():
            continue
        xml = xp.read_text(encoding="utf-8")
        q = extract_pubmed_query(xml)
        pos_all = extract_strict(xml)["pmids"]
        if q is None or len(pos_all) < 5:
            continue
        recs = pubmed.fetch_records(pos_all, cache)
        pos = [p for p in pos_all if p in recs and (set(recs[p]["ptypes"]) & TRIAL) and not (set(recs[p]["ptypes"]) & NOT_PRIMARY)
               and (a.min_year is None or (str(recs[p]["year"]).isdigit() and int(recs[p]["year"]) >= a.min_year))]
        if len(pos) < 5:
            continue
        if a.only and rid not in a.only:
            continue
        yrs = [int(recs[p]["year"]) for p in pos if str(recs[p]["year"]).isdigit()]
        try:
            v = pubmed.cached_search(f"({q}) AND ({RCT_FILTER})" if a.rct_filter else q, cache, mindate=(f"{a.min_year}/01/01" if a.min_year else None),
                                     maxdate=str((max(yrs) if yrs else 2026) + 1), cap=9999)
        except pubmed.PubMedError as e:
            surv.append(dict(review_id=rid, status=f"search error {str(e)[:40]}")); continue
        hits = set(v["ids"]); rec_ = len(hits & set(pos)) / len(pos)
        surv.append(dict(review_id=rid, hits=v["count"], n_pos=len(pos), search_recall=round(rec_, 2), screened_before=rid in used))
    S = pd.DataFrame(surv)
    if "screened_before" in S:
        S["screened_before"] = S["screened_before"].fillna(False).astype(bool)
    print(f"reviews with an extractable strategy and >=5 table-verified trials: {len(S)}")
    ok = S[(S.get('hits', 0) >= 100) & (S.get('hits', 0) <= 20000) & (S.get('search_recall', 0) >= 0.6)] if "hits" in S else S.iloc[0:0]
    print(f"usable (100 <= hits <= 20,000 and search recall >= 0.6): {len(ok)} | of them never screened before: {int((~ok.screened_before).sum()) if len(ok) else 0}")
    print(S.sort_values("hits").to_string(index=False)[:2500])
    if a.survey_only or not len(ok):
        return
    pick = ok[~ok.screened_before].head(a.max_reviews)
    rows = []
    for rid in pick.review_id:
        r = meta[rid]; xml = (ROOT / "data/raw/pmc" / f"{rid}.xml").read_text(encoding="utf-8")
        q = extract_pubmed_query(xml); pos_all = extract_strict(xml)["pmids"]; recs = pubmed.fetch_records(pos_all, cache)
        pos = [p for p in pos_all if p in recs and (set(recs[p]["ptypes"]) & TRIAL) and not (set(recs[p]["ptypes"]) & NOT_PRIMARY)
               and (a.min_year is None or (str(recs[p]["year"]).isdigit() and int(recs[p]["year"]) >= a.min_year))]
        yrs = [int(recs[p]["year"]) for p in pos if str(recs[p]["year"]).isdigit()]
        v = pubmed.cached_search(f"({q}) AND ({RCT_FILTER})" if a.rct_filter else q, cache, mindate=(f"{a.min_year}/01/01" if a.min_year else None),
                                 maxdate=str((max(yrs) if yrs else 2026) + 1), cap=9999)
        hits = [h for h in v["ids"] if h not in set(pos_all)]
        retrieved_pos = [p for p in pos if p in set(v["ids"])][:40]
        k = max(0, a.cap - len(retrieved_pos))
        samp = list(rng.choice(hits, size=min(k, len(hits)), replace=False)) if hits else []
        got = pubmed.fetch_records([str(x) for x in samp], cache)
        for p in retrieved_pos + [str(x) for x in samp]:
            x = recs.get(p) or got.get(p)
            if x is None or (set(x["ptypes"]) & NOT_PRIMARY and p not in retrieved_pos):
                continue
            rows.append(dict(review_id=rid, pmid=p, title=x["title"], abstract=x["abstract"], year=x["year"], label=int(p in retrieved_pos),
                             mesh=json.dumps(x["mesh"]), ptypes=json.dumps(x["ptypes"])))
        texts[rid] = dict(title=r["review_title"], abstract=r["review_abstract"], mesh=r["review_mesh"])
    df = pd.DataFrame(rows)
    df.to_parquet(ROOT / "data/processed" / a.out, index=False)
    (ROOT / "data/processed" / (a.out + ".texts.json")).write_text(json.dumps(texts), encoding="utf-8")
    S.to_csv(ROOT / "outputs/real_search_survey.csv", index=False)
    print(f"DONE pools: reviews={df.review_id.nunique()} records={len(df)} includes={int(df.label.sum())} negatives={int((df.label == 0).sum())}")


if __name__ == "__main__":
    main()
