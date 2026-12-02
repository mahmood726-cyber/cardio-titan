"""Pre-registered scoring (docs/llm_sealed_realistic_preregistration.md) of the sealed realistic-pool Claude-screener run.
Usage: python scripts/23_sealed_realistic_report.py <pool_sealed_dir>   -> outputs/sealed_realistic_report.json"""
import glob, io, json, math, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
THR, PREV, AUDIT = 25, 0.02, 0.002


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def main(d):
    d = Path(d)
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    sc = {}
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        sc.update({k: float(v[0]) for k, v in json.load(open(f, encoding="utf-8")).items()})
    key["s"] = key.pmid.map(sc)
    assert key.s.notna().all(), f"{int(key.s.isna().sum())} unscored records"
    y, s = key.label.values, key.s.values
    pos, neg = int((y == 1).sum()), int((y == 0).sum())
    missed = int(((s < THR) & (y == 1)).sum())
    excl = int(((s < THR) & (y == 0)).sum())
    rec_ci, spec_ci = wilson(pos - missed, pos), wilson(excl, neg)
    per = []
    for rid, g in key.groupby("rid"):
        gy, gs = g.label.values, g.s.values
        per.append(dict(review_id=rid, n=len(g), n_pos=int(gy.sum()), missed=int(((gs < THR) & (gy == 1)).sum()),
                        spec=float((gs[gy == 0] < THR).mean()) if (gy == 0).any() else float("nan")))
    spec_pooled, rec_pooled = excl / neg, 1 - missed / pos
    per_rec = float(PREV * rec_pooled + (1 - PREV) * (1 - spec_pooled) + AUDIT)
    # per-review spread of projected human reads for a 1,000-record search
    spread = [1000 * (PREV * (1 - r["missed"] / max(1, r["n_pos"])) + (1 - PREV) * (1 - r["spec"]) + AUDIT) for r in per if r["spec"] == r["spec"]]
    rep = dict(records=len(key), includes=pos, negatives=neg, thr=THR, includes_missed=missed, recall_pooled=rec_pooled, recall_ci95=rec_ci,
               recall_macro=float(np.mean([1 - r["missed"] / r["n_pos"] for r in per])), spec_pooled=spec_pooled, spec_ci95=spec_ci,
               spec_macro=float(np.nanmean([r["spec"] for r in per])), reviews=len(per),
               reviews_recall_ge_95=int(sum(1 - r["missed"] / r["n_pos"] >= 0.95 for r in per)),
               human_reads_per_1000=1000 * per_rec, minutes_20s=1000 * per_rec * 20 / 60, minutes_30s=1000 * per_rec * 30 / 60, minutes_60s=1000 * per_rec * 60 / 60,
               per_review_human_reads_per_1000=dict(median=float(np.median(spread)), p25=float(np.percentile(spread, 25)), p75=float(np.percentile(spread, 75)),
                                                    max=float(np.max(spread))),
               per_review=per,
               success_one_hour=bool(rec_pooled >= 0.97 and 1000 * per_rec * 20 / 3600 <= 1.0), success_99_recall=bool(rec_pooled >= 0.99))
    (ROOT / "outputs/sealed_realistic_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(f"SEALED realistic pools: {len(per)} reviews, {len(key)} records ({pos} includes, {neg} negatives), threshold < {THR}")
    print(f"recall pooled {rec_pooled:.4f} (95% CI {rec_ci[0]:.3f}-{rec_ci[1]:.3f}); missed {missed}/{pos}; macro {rep['recall_macro']:.4f}; reviews with recall>=0.95: {rep['reviews_recall_ge_95']}/{len(per)}")
    print(f"specificity pooled {spec_pooled:.4f} (95% CI {spec_ci[0]:.3f}-{spec_ci[1]:.3f}); macro {rep['spec_macro']:.4f}")
    print(f"1,000-record search (2% includes): human reads ~{rep['human_reads_per_1000']:.0f} records = {rep['minutes_20s']:.0f} min @20s, {rep['minutes_30s']:.0f} min @30s, {rep['minutes_60s']:.0f} min @60s")
    print(f"  per-review spread of human reads per 1,000: median {rep['per_review_human_reads_per_1000']['median']:.0f}, IQR {rep['per_review_human_reads_per_1000']['p25']:.0f}-{rep['per_review_human_reads_per_1000']['p75']:.0f}, max {rep['per_review_human_reads_per_1000']['max']:.0f}")
    print(f"ONE-HOUR GOAL met (recall>=97% and <=60 min @20s): {rep['success_one_hour']} | 99%-RECALL goal met: {rep['success_99_recall']}")
    print("per review: id n_pos missed spec")
    for r in sorted(per, key=lambda r: r["spec"]):
        print(f"  {r['review_id']:<15} pos={r['n_pos']:>2} missed={r['missed']} spec={r['spec']:.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
