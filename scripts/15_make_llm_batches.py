"""Build blinded LLM-screening batches from corpus reviews (criteria = the review's own methods/eligibility text, results stripped).
Usage: python scripts/15_make_llm_batches.py --split train --n-reviews 8 --neg 90 --out <dir> [--seed 0] [--batch 50]
Writes <out>/in_XX.json (criteria + records, review ids hidden) and <out>/key_DO_NOT_READ.csv (pmid,rid,label).
"""
import argparse, io, json, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
KEEP = re.compile(r"^(background|objectives?|aims?|purposes?|introduction|context|design|methods?|eligibility|selection criteria|"
                  r"study selection|data sources?|search methods?|criteria|population|participants?)\b", re.I)
DROP = re.compile(r"^(results?|main results?|conclusions?|authors'? conclusions?|findings|interpretation|discussion)\b", re.I)


def criteria_text(t):
    ab = t.get("abstract") or ""
    parts = re.split(r"\n+", ab)
    keep = []
    for p in parts:
        m = re.match(r"^([A-Z][A-Za-z' /&-]{2,40}):\s*(.*)$", p)
        if m:
            if DROP.match(m.group(1)):
                continue
            if KEEP.match(m.group(1)):
                keep.append(p)
        elif not any(DROP.match(x.split(":")[0]) for x in parts if ":" in x):
            keep.append(p)  # unlabeled abstract: keep (cannot separate)
    body = "\n".join(keep)[:2200]
    return f"REVIEW TITLE: {t['title']}\n{body}"


def main():
    sys.path.insert(0, str(ROOT / "src"))
    from cardiotitan.criteria import build_criteria
    from cardiotitan.pmc import extract_eligibility
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="train")
    ap.add_argument("--n-reviews", type=int, default=8)
    ap.add_argument("--neg", type=int, default=90)
    ap.add_argument("--pos-cap", type=int, default=20)
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--min-pos", type=int, default=8)
    ap.add_argument("--all-reviews", action="store_true", help="use every review in the split (sealed run); default: one per cluster")
    ap.add_argument("--fulltext", action="store_true", help="append the review's full-text eligibility section (PMC reviews only)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(ROOT / "data/processed/corpus.parquet")
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    d = df[df["split"] == a.split]
    npos = d[d.label == 1].groupby("review_id").size()
    # one review per cluster (avoid near-duplicate reviews), enough positives
    cand = d[d.review_id.isin(npos[npos >= a.min_pos].index)].drop_duplicates("review_id")[["review_id", "split_key"]]
    if not a.all_reviews:
        cand = cand.drop_duplicates("split_key")
    cand = cand.sample(frac=1, random_state=a.seed)
    chosen = cand["review_id"].tolist()[: (10**6 if a.all_reviews else a.n_reviews)]
    keyrows, k = [], 0
    for ri, rid in enumerate(chosen, 1):
        r = d[d.review_id == rid]
        pos = r[r.label == 1].sample(n=min(a.pos_cap, int((r.label == 1).sum())), random_state=a.seed)
        neg = r[r.label == 0].sample(n=min(a.neg, int((r.label == 0).sum())), random_state=a.seed)
        rows = pd.concat([pos, neg]).sample(frac=1, random_state=a.seed)
        elig = ""
        if a.fulltext:
            xp = ROOT / "data/raw/pmc" / f"{rid}.xml"
            elig = extract_eligibility(xp.read_text(encoding="utf-8")) if xp.exists() else ""
        crit = build_criteria(texts[rid], elig) if a.fulltext else criteria_text(texts[rid])
        n_elig = n_elig + (1 if elig else 0) if "n_elig" in dir() else (1 if elig else 0)
        for c0 in range(0, len(rows), a.batch):
            chunk = rows.iloc[c0:c0 + a.batch]
            recs = [dict(pmid=x.pmid, title=x.title, abstract=(x.abstract or "")[:2500]) for x in chunk.itertuples()]
            (out / f"in_{k:02d}.json").write_text(json.dumps(dict(criteria=crit, records=recs)), encoding="utf-8")
            k += 1
        keyrows += [dict(pmid=x.pmid, review=f"R{ri:02d}", rid=rid, label=int(x.label)) for x in rows.itertuples()]
    pd.DataFrame(keyrows).to_csv(out / "key_DO_NOT_READ.csv", index=False)
    print(f"reviews with full-text eligibility appended: {n_elig if a.fulltext else 0}/{len(chosen)}")
    print(f"reviews={len(chosen)} batches={k} records={len(keyrows)} includes={sum(x['label'] for x in keyrows)}")
    print("criteria example (first review):\n", criteria_text(texts[chosen[0]])[:700])


if __name__ == "__main__":
    main()
