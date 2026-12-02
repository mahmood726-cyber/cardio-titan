"""Threshold chosen on EARLIER runs, evaluated on LATER runs (reviewer A scores only; positives = PMC table-verified; negatives = all pool negatives).
dev  = sealed realistic pools + fresh A;  test = new table-verified PMC pools + authors' real searches.
Reports recall/specificity per threshold on dev and test, the threshold that first reaches the target recall on dev, and the test result + workload at the real search sizes for a human-time budget.
Usage: python scripts/32_threshold_transfer.py <scratchpad_dir> [--target 0.99] [--budget-min 120]"""
import argparse, glob, io, json, math, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
AUDIT = 0.002


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)


def load(base, d):
    base = Path(base) / d
    key = pd.read_csv(base / "key_DO_NOT_READ.csv", dtype={"pmid": str}); by = {r: set(g.pmid) for r, g in key.groupby("rid")}; rows = []
    for f in sorted(glob.glob(str(base / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8"))
        pm = {r["pmid"] for r in json.load(open(base / f"in_{i}.json", encoding="utf-8"))["records"]}
        rid = [r for r, s in by.items() if pm <= s][0]
        rows += [dict(run=d, rid=rid, pmid=k, s=float(v[0])) for k, v in o.items()]
    df = pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"])
    return df[(df.label == 0) | df.rid.str.startswith("PMC")]          # drop Cochrane author-year positives (label-error prone)


def stats(df, t):
    y, s = df.label.values, df.s.values
    n = int(y.sum()); m = int(((s < t) & (y == 1)).sum()); neg = df[df.label == 0]
    return n, m, 1 - m / n, float((neg.s < t).mean())


def main(base, target, budget):
    dev = pd.concat([load(base, "pool_sealed"), load(base, "fresh_A")], ignore_index=True)
    test = pd.concat([load(base, "pmc_strict"), load(base, "real_search")], ignore_index=True)
    ths = (5, 10, 15, 20, 25, 30, 35, 40, 50, 60)
    print(f"dev: {dev.rid.nunique()} reviews, {int(dev.label.sum())} includes | test: {test.rid.nunique()} reviews, {int(test.label.sum())} includes (PMC table-verified positives only)")
    print("threshold | DEV recall (missed) spec | TEST recall (missed) spec")
    chosen = None
    for t in ths:
        dn, dm, dr, ds = stats(dev, t); tn, tm, tr, ts = stats(test, t)
        print(f"   <{t:2d}    | {dr:.4f} ({dm:2d}/{dn}) {ds:.3f} | {tr:.4f} ({tm:2d}/{tn}) {ts:.3f}")
        if dr >= target:
            chosen = t                                   # highest threshold (least human work) that still reaches the target on DEV
    if chosen is None:
        print(f"no threshold reaches {target:.0%} recall on dev"); return
    tn, tm, tr, ts = stats(test, chosen)
    print(f"\nChosen on DEV (highest threshold with dev recall >= {target:.0%}): score < {chosen}")
    print(f"TEST (never used for the choice): recall {tr:.4f} (CI {wilson(tn - tm, tn)}), missed {tm}/{tn}, specificity {ts:.4f}")
    rs = test[test.run == "real_search"]; S = pd.read_csv(ROOT / "outputs/real_search_survey.csv").set_index("review_id")
    print(f"\nReal-search workload at threshold < {chosen} (budget {budget} min):")
    fit20 = fit30 = 0; allm = []
    for rid, g in rs.groupby("rid"):
        y, s = g.label.values, g.s.values; spec = float((s[y == 0] < chosen).mean()); rec = 1 - ((s < chosen) & (y == 1)).sum() / max(1, y.sum())
        hits = int(S.loc[rid, "hits"]); npos = int(round(float(S.loc[rid, "search_recall"]) * float(S.loc[rid, "n_pos"])))
        reads = rec * npos + (1 - spec) * max(0, hits - npos) + AUDIT * hits; m20, m30 = reads * 20 / 60, reads * 30 / 60
        fit20 += m20 <= budget; fit30 += m30 <= budget; allm.append(m20)
        print(f"   {rid}: hits {hits:5d} spec {spec:.3f} | ~{reads:4.0f} reads = {m20:4.0f} min @20s, {m30:4.0f} min @30s")
    print(f"  fit within {budget} min: {fit20}/{len(allm)} at 20 s, {fit30}/{len(allm)} at 30 s | median {np.median(allm):.0f} min @20 s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("--target", type=float, default=0.99); ap.add_argument("--budget-min", type=float, default=120)
    a = ap.parse_args(); main(a.base, a.target, a.budget_min)
