"""Score blinded multi-review LLM screening: specificity at recall>=target (pooled + per review), AUC, includes lost at fixed thresholds.
Usage: python scripts/16_eval_llm_dev.py <dir> [--thr 30]"""
import argparse, glob, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def spec_at_recall(s, y, target):
    """Highest threshold t such that recall(s>=t) >= target; specificity = share of negatives with s<t."""
    pos = np.sort(s[y == 1])
    allowed_miss = int(np.floor((1 - target) * len(pos)))
    t = pos[allowed_miss] if allowed_miss < len(pos) else pos[-1]   # exclude s < t  -> misses = #pos below t <= allowed_miss
    miss = int((pos < t).sum())
    neg = s[y == 0]
    return float((neg < t).mean()), float(t), miss


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--thr", type=float, default=30)
    a = ap.parse_args()
    d = Path(a.dir)
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    sc = {}
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        sc.update({str(k): float(v[0] if isinstance(v, list) else v) for k, v in json.load(open(f, encoding="utf-8")).items()})
    k = key[key.pmid.isin(sc)].copy()
    k["s"] = k.pmid.map(sc)
    print(f"scored {len(k)}/{len(key)} records; includes={int(k.label.sum())}; reviews={k.review.nunique()}")
    s, y = k["s"].values, k["label"].values
    print("pooled AUC:", round(roc_auc_score(y, s), 4))
    for t in (1.0, 0.99, 0.95):
        sp, thr, miss = spec_at_recall(s, y, t)
        print(f"  pooled specificity at recall>={t}: {sp:.3f} (score threshold {thr:.0f}, includes missed {miss}/{int(y.sum())})")
    lost = int(((s < a.thr) & (y == 1)).sum())
    print(f"fixed threshold {a.thr:.0f}: includes lost {lost}/{int(y.sum())} (recall {1 - lost / y.sum():.3f}); negatives excluded {(s[y == 0] < a.thr).mean():.3f}")
    print("per review (spec at recall>=0.99 | at fixed thr: recall, neg excluded):")
    for r, g in k.groupby("review"):
        gs, gy = g["s"].values, g["label"].values
        sp, thr, miss = spec_at_recall(gs, gy, 0.99)
        lo = int(((gs < a.thr) & (gy == 1)).sum())
        print(f"  {r}: n={len(g)} inc={int(gy.sum())} AUC={roc_auc_score(gy, gs):.3f} spec@99={sp:.3f} | thr{a.thr:.0f}: lost {lo}, neg_excl={(gs[gy == 0] < a.thr).mean():.3f}")


if __name__ == "__main__":
    main()
