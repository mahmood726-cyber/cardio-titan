"""Strict re-labelling of Cochrane (author-year resolver) positives + re-scoring of existing screener outputs. No new LLM calls.
Rule (screener-independent): keep a Cochrane positive only if its resolver match score >= STRICT (exact year + first-author + RCT type + >=1 shared topical MeSH).
Positives failing the rule are DROPPED from evaluation (never relabelled negative). Usage: python scripts/25_strict_cochrane_labels.py <scratchpad_dir>"""
import glob, io, json, math, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.corpus import build_index, label_review  # noqa: E402

STRICT = 7.5
NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum",
               "Retraction of Publication", "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)


def load(base, d):
    key = pd.read_csv(Path(base) / d / "key_DO_NOT_READ.csv", dtype={"pmid": str}); by = {r: set(g.pmid) for r, g in key.groupby("rid")}; rows = []
    for f in sorted(glob.glob(str(Path(base) / d / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8"))
        pm = {r["pmid"] for r in json.load(open(Path(base) / d / f"in_{i}.json", encoding="utf-8"))["records"]}
        rid = [r for r, s in by.items() if pm <= s][0]
        rows += [dict(rid=rid, pmid=k, s=float(v[0])) for k, v in o.items()]
    return pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"])


def main(base):
    A_sealed = load(base, "pool_sealed").rename(columns={"s": "sA"}); A_sealed["run"] = "sealed"
    fA = load(base, "fresh_A").rename(columns={"s": "sA"}); fB = load(base, "fresh_B").rename(columns={"s": "sB"})
    fresh = fA.merge(fB, on=["rid", "pmid", "label"]); fresh["run"] = "fresh"
    allx = pd.concat([A_sealed, fresh], ignore_index=True)
    coch = sorted(r for r in allx.rid.unique() if r.startswith("CD"))
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    ids = json.loads((ROOT / "data/processed/pubmed_universe_ids.json").read_text(encoding="utf-8"))
    recs = [r for r in cache.get_many(ids).values() if not (set(r["ptypes"]) & NOT_PRIMARY)]
    byid = {r["pmid"]: r for r in recs}; idx = build_index(recs)
    raw = {r["review_id"]: r for r in json.loads((ROOT / "data/processed/reviews_raw.json").read_text(encoding="utf-8"))}
    keep_pairs, detail = set(), []
    for rid in coch:
        out = label_review(raw[rid], idx, recs, cap=10, seed=0)
        for p, sc in out["scores"].items():
            detail.append((rid, p, sc))
            if sc >= STRICT:
                keep_pairs.add((rid, p))
    D = pd.DataFrame(detail, columns=["rid", "pmid", "score"])
    print("Cochrane reviews in screened sets:", coch)
    pos = allx[(allx.label == 1) & allx.rid.isin(coch)].merge(D, on=["rid", "pmid"], how="left")
    print(f"Cochrane positives in the screened pools: {len(pos)} | with a recomputed match score: {int(pos.score.notna().sum())} | strict (score >= {STRICT}): {int((pos.score >= STRICT).sum())}")
    for rid, g in pos.groupby("rid"):
        print(f"   {rid}: positives {len(g)}, strict {int((g.score >= STRICT).sum())}  (score quantiles: {np.round(g.score.quantile([0, .25, .5, .75, 1]).values, 1).tolist()})")
    bad = pos[(pos.score.isna()) | (pos.score < STRICT)]
    print("sample of DROPPED positives (title):")
    for r in bad.head(8).itertuples():
        print("   ", r.rid, "| score", r.score, "|", (byid.get(r.pmid, {}).get("title") or "?")[:90])
    mask = np.array([(r.label == 0) or (not r.rid.startswith("CD")) or ((r.rid, r.pmid) in keep_pairs) for r in allx.itertuples()])
    cl = allx[mask]
    print(f"\nRE-SCORED with strict Cochrane labels (dropped {int((~mask).sum())} unverified Cochrane positives; PMC labels unchanged):")
    for run in ("sealed", "fresh"):
        g = cl[cl.run == run]; y = g.label.values; n = int(y.sum())
        for col in (["sA"] if run == "sealed" else ["sA", "sB"]):
            m = int(((g[col] < 25) & (y == 1)).sum()); neg = g[g.label == 0]
            print(f"  {run:6} reviewer {col[1]}: includes {n} missed {m} recall {1 - m / n:.4f} CI {wilson(n - m, n)} | specificity {(neg[col] < 25).mean():.4f}")
        if run == "fresh":
            m = int((((g.sA < 25) & (g.sB < 25)) & (y == 1)).sum())
            print(f"  fresh  union A-or-B : includes {n} missed {m} recall {1 - m / n:.4f} CI {wilson(n - m, n)}")
    pool = cl[(cl.label == 0) | (cl.label == 1)]; y = pool.label.values; n = int(y.sum()); m = int(((pool.sA < 25) & (y == 1)).sum())
    print(f"  POOLED sealed+fresh, reviewer A, all strict-verified positives ({pool.rid.nunique()} reviews): includes {n} missed {m} recall {1 - m / n:.4f} CI {wilson(n - m, n)}")
    (ROOT / "outputs/strict_cochrane_report.json").write_text(json.dumps(dict(strict=STRICT, cochrane_reviews=coch, positives=len(pos),
        strict_positives=int((pos.score >= STRICT).sum()), pooled_includes=n, pooled_missed=m, pooled_recall=1 - m / n, pooled_ci95=wilson(n - m, n))), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
