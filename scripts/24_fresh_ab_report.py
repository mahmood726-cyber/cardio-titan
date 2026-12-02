"""Pre-registered analysis C (docs/llm_fresh_ab_preregistration.md): reviewers A (v1) and B (v3, recall-oriented) on 20 fresh reviews; union rule = exclude only if BOTH exclude.
Usage: python scripts/24_fresh_ab_report.py <scratchpad_dir_containing_fresh_A_and_fresh_B>   -> outputs/fresh_ab_report.json"""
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
        return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def load(d):
    d = Path(d); rows, flags = [], []
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    by_rid = key.groupby("rid")["pmid"].apply(set).to_dict()
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8"))
        inp = json.load(open(d / f"in_{i}.json", encoding="utf-8")); pm = {r["pmid"] for r in inp["records"]}
        assert set(o) == pm, f"{d.name} batch {i}: key mismatch"
        owner = [r for r, s in by_rid.items() if pm <= s][0]
        if len(o) >= 10:
            top = Counter((v[0], str(v[1]).strip().lower()) for v in o.values()).most_common(1)[0][1] / len(o)
            if top > 0.6:
                flags.append((i, round(top, 2)))
        rows += [dict(rid=owner, pmid=k, s=float(v[0])) for k, v in o.items()]
    df = pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"], how="left")
    assert df.label.notna().all()
    return df, flags


def main(base):
    A, fa = load(Path(base) / "fresh_A"); B, fb = load(Path(base) / "fresh_B")
    assert not fa and not fb, f"bulk-labelled batches (pre-registered flag): A {fa} B {fb}"
    M = A.rename(columns={"s": "sA"}).merge(B.rename(columns={"s": "sB"}), on=["rid", "pmid", "label"])
    assert len(M) == len(A) == len(B), "A and B cover different records"
    y = M.label.values
    sets = {"A": M.sA.values >= THR, "B": M.sB.values >= THR, "A_or_B": (M.sA.values >= THR) | (M.sB.values >= THR)}
    pos, neg = int((y == 1).sum()), int((y == 0).sum())
    out = dict(reviews=int(M.rid.nunique()), records=len(M), includes=pos, negatives=neg, thr=THR, systems={})
    for name, passed in sets.items():
        missed = int(((~passed) & (y == 1)).sum()); fp = int((passed & (y == 0)).sum())
        rec, spec = 1 - missed / pos, 1 - fp / neg
        per = []
        for rid, g in M.assign(p=passed).groupby("rid"):
            gy, gp = g.label.values, g.p.values
            per.append(dict(review_id=rid, n_pos=int(gy.sum()), missed=int(((~gp) & (gy == 1)).sum()), spec=float(1 - (gp & (gy == 0)).sum() / max(1, (gy == 0).sum()))))
        reads = 1000 * (PREV * rec + (1 - PREV) * (1 - spec) + AUDIT)
        out["systems"][name] = dict(missed=missed, recall=rec, recall_ci95=wilson(pos - missed, pos), specificity=spec, spec_ci95=wilson(neg - fp, neg),
                                    macro_recall=float(np.mean([1 - r["missed"] / r["n_pos"] for r in per])),
                                    reviews_recall_ge_95=int(sum(1 - r["missed"] / r["n_pos"] >= 0.95 for r in per)),
                                    human_reads_per_1000=reads, minutes_20s=reads * 20 / 60, minutes_30s=reads * 30 / 60, minutes_60s=reads * 60 / 60, per_review=per,
                                    success_99_and_1h=bool(rec >= 0.99 and reads * 20 / 3600 <= 1.0))
    agree = float(((sets["A"]) == (sets["B"])).mean())
    out["agreement_AB"] = agree
    out["includes_missed_by"] = dict(A_only=int(((~sets["A"]) & sets["B"] & (y == 1)).sum()), B_only=int((sets["A"] & (~sets["B"]) & (y == 1)).sum()),
                                     both=int(((~sets["A"]) & (~sets["B"]) & (y == 1)).sum()))
    (ROOT / "outputs/fresh_ab_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"FRESH A/B (pre-registered C): {out['reviews']} reviews, {len(M)} records, {pos} includes, {neg} negatives, exclude if score < {THR}; quality flags: none")
    for name in ("A", "B", "A_or_B"):
        s = out["systems"][name]
        print(f"[{name:6}] recall {s['recall']:.4f} (CI {s['recall_ci95'][0]:.3f}-{s['recall_ci95'][1]:.3f}) missed {s['missed']}/{pos} | spec {s['specificity']:.4f} (CI {s['spec_ci95'][0]:.3f}-{s['spec_ci95'][1]:.3f}) "
              f"| reviews recall>=95%: {s['reviews_recall_ge_95']}/{out['reviews']} | human reads/1000 ~{s['human_reads_per_1000']:.0f} = {s['minutes_20s']:.0f} min @20s, {s['minutes_30s']:.0f} @30s, {s['minutes_60s']:.0f} @60s")
    print(f"A/B pass-decision agreement {agree:.3f}; includes missed: A only {out['includes_missed_by']['A_only']}, B only {out['includes_missed_by']['B_only']}, both {out['includes_missed_by']['both']}")
    print("PRE-REGISTERED SUCCESS (union recall >= 99% AND <= 60 min @20 s):", out["systems"]["A_or_B"]["success_99_and_1h"])
    print("union per-review misses:", [(r["review_id"], r["missed"]) for r in out["systems"]["A_or_B"]["per_review"] if r["missed"]])


if __name__ == "__main__":
    main(sys.argv[1])
