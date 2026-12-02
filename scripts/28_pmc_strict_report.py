"""Pre-registered analysis D (docs/llm_pmc_strict_preregistration.md): reviewer A on 25 new table-verified PMC meta-analyses; pooled with earlier strict-verified runs.
Usage: python scripts/28_pmc_strict_report.py <scratchpad_dir>   -> outputs/pmc_strict_report.json"""
import glob, io, json, math, re, sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
THR, PREV, AUDIT = 25, 0.02, 0.002


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 4), round(c + h, 4)


def load(base, d, texts=False):
    key = pd.read_csv(Path(base) / d / "key_DO_NOT_READ.csv", dtype={"pmid": str}); by = {r: set(g.pmid) for r, g in key.groupby("rid")}
    rows, flags = [], []
    for f in sorted(glob.glob(str(Path(base) / d / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8"))
        inp = json.load(open(Path(base) / d / f"in_{i}.json", encoding="utf-8")); pm = {r["pmid"]: r["title"] for r in inp["records"]}
        assert set(o) == set(pm), f"{d} batch {i}: key mismatch"
        rid = [r for r, s in by.items() if set(pm) <= s][0]
        if len(o) >= 10:
            top = Counter((v[0], str(v[1]).strip().lower()) for v in o.values()).most_common(1)[0][1] / len(o)
            if top > 0.6:
                flags.append((i, round(top, 2)))
        rows += [dict(rid=rid, pmid=k, s=float(v[0]), why=v[1], title=pm[k]) for k, v in o.items()]
    df = pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"])
    return df, flags


def main(base):
    P, flags = load(base, "pmc_strict")
    assert not flags, f"bulk-labelled batches (pre-registered flag): {flags}"
    y, s = P.label.values, P.s.values
    pos, neg = int((y == 1).sum()), int((y == 0).sum()); missed = int(((s < THR) & (y == 1)).sum()); fp = int(((s >= THR) & (y == 0)).sum())
    rec, spec = 1 - missed / pos, 1 - fp / neg
    per = []
    for rid, g in P.groupby("rid"):
        gy, gs = g.label.values, g.s.values
        per.append(dict(review_id=rid, n_pos=int(gy.sum()), missed=int(((gs < THR) & (gy == 1)).sum()), spec=float((gs[gy == 0] < THR).mean())))
    reads = 1000 * (PREV * rec + (1 - PREV) * (1 - spec) + AUDIT)
    print(f"NEW PMC table-verified reviews (pre-reg D): {P.rid.nunique()} reviews, {len(P)} records, {pos} includes, {neg} negatives; quality flags none")
    print(f"  recall {rec:.4f} (95% CI {wilson(pos - missed, pos)}) missed {missed}/{pos}; macro {np.mean([1 - r['missed'] / r['n_pos'] for r in per]):.4f}; reviews>=95%: {sum(1 - r['missed'] / r['n_pos'] >= .95 for r in per)}/{len(per)}")
    print(f"  specificity {spec:.4f} (CI {wilson(neg - fp, neg)}) | human reads/1000 ~{reads:.0f} = {reads * 20 / 60:.0f} min @20s, {reads * 30 / 60:.0f} @30s")
    print("  misses:")
    for r in P[(P.label == 1) & (P.s < THR)].itertuples():
        print(f"    [{r.rid}] score {int(r.s)} '{r.why}' | {r.title[:90]}")
    # pooled with earlier strict-verified runs (sealed realistic + fresh A), PMC-table positives only + strict Cochrane from outputs/strict_cochrane_report.json
    prev = json.loads((ROOT / "outputs/strict_cochrane_report.json").read_text(encoding="utf-8"))
    n_all, m_all = prev["pooled_includes"] + pos, prev["pooled_missed"] + missed
    print(f"POOLED all strict-verified runs (sealed + fresh A + this run): includes {n_all}, missed {m_all}, recall {1 - m_all / n_all:.4f} CI {wilson(n_all - m_all, n_all)}")
    print(f"  => lower CI bound {wilson(n_all - m_all, n_all)[0]:.3f}: 99% recall {'IS' if wilson(n_all - m_all, n_all)[0] >= 0.99 else 'is NOT'} supported")
    out = dict(reviews=int(P.rid.nunique()), records=len(P), includes=pos, negatives=neg, missed=missed, recall=rec, recall_ci95=wilson(pos - missed, pos), specificity=spec,
               spec_ci95=wilson(neg - fp, neg), human_reads_per_1000=reads, per_review=per,
               pooled=dict(includes=n_all, missed=m_all, recall=1 - m_all / n_all, ci95=wilson(n_all - m_all, n_all)))
    (ROOT / "outputs/pmc_strict_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
