"""Blinded LLM batches from realistic pools (criteria = review title + methods-side abstract; v1 prompt).
Usage: python scripts/22_make_pool_batches.py --pools pools_dev.parquet --out <dir> [--batch 40]"""
import argparse, io, json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.criteria import build_criteria  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pools", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--only", nargs="*", default=None, help="restrict to these review ids")
    ap.add_argument("--texts", default="reviews_text.json", help="reviews text json under data/processed")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    P = pd.read_parquet(ROOT / "data/processed" / a.pools)
    if a.only:
        P = P[P.review_id.isin(a.only)]
    T = json.loads((ROOT / "data/processed" / a.texts).read_text(encoding="utf-8"))
    k, keyrows = 0, []
    for ri, (rid, g) in enumerate(P.groupby("review_id"), 1):
        g = g.sample(frac=1, random_state=a.seed)                 # shuffle so batches mix positives and negatives
        crit = build_criteria(T[rid])
        for c0 in range(0, len(g), a.batch):
            ch = g.iloc[c0:c0 + a.batch]
            recs = [dict(pmid=x.pmid, title=x.title, abstract=(x.abstract or "")[:2500]) for x in ch.itertuples()]
            (out / f"in_{k:02d}.json").write_text(json.dumps(dict(criteria=crit, records=recs)), encoding="utf-8")
            k += 1
        keyrows += [dict(pmid=x.pmid, review=f"R{ri:02d}", rid=rid, label=int(x.label)) for x in g.itertuples()]
    pd.DataFrame(keyrows).to_csv(out / "key_DO_NOT_READ.csv", index=False)
    print(f"reviews={P.review_id.nunique()} batches={k} records={len(P)} includes={int(P.label.sum())}")


if __name__ == "__main__":
    main()
