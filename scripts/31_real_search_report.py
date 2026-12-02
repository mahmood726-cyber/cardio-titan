"""Pre-registered analysis E (docs/llm_real_search_preregistration.md): reviewer A on samples of each review's REAL PubMed search. Projects human reads/minutes at each review's actual search size.
Usage: python scripts/31_real_search_report.py <scratchpad_dir>   -> outputs/real_search_report.json"""
import glob, io, json, math, re, sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
THR, AUDIT = 25, 0.002


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 4), round(c + h, 4)


def main(base):
    d = Path(base) / "real_search"
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str}); by = {r: set(g.pmid) for r, g in key.groupby("rid")}; rows, flags = [], []
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8")); inp = json.load(open(d / f"in_{i}.json", encoding="utf-8"))
        pm = {r["pmid"]: r["title"] for r in inp["records"]}; assert set(o) == set(pm), f"batch {i} key mismatch"
        rid = [r for r, s in by.items() if set(pm) <= s][0]
        if len(o) >= 10 and Counter((v[0], str(v[1]).strip().lower()) for v in o.values()).most_common(1)[0][1] / len(o) > 0.6:
            flags.append(i)
        rows += [dict(rid=rid, pmid=k, s=float(v[0]), why=v[1], title=pm[k]) for k, v in o.items()]
    assert not flags, f"bulk-labelled batches: {flags}"
    P = pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"])
    S = pd.read_csv(ROOT / "outputs/real_search_survey.csv").set_index("review_id")
    y, s = P.label.values, P.s.values
    pos, neg = int((y == 1).sum()), int((y == 0).sum()); missed = int(((s < THR) & (y == 1)).sum()); fp = int(((s >= THR) & (y == 0)).sum())
    print(f"REAL-SEARCH pools (pre-reg E): {P.rid.nunique()} reviews, {len(P)} records ({pos} includes, {neg} negatives sampled from the authors' real result sets)")
    print(f"  recall on retrieved includes {1 - missed / pos:.4f} (CI {wilson(pos - missed, pos)}) missed {missed}/{pos} | specificity {1 - fp / neg:.4f} (CI {wilson(neg - fp, neg)})")
    out = dict(records=len(P), includes=pos, negatives=neg, missed=missed, recall=1 - missed / pos, recall_ci95=wilson(pos - missed, pos), specificity=1 - fp / neg, spec_ci95=wilson(neg - fp, neg), per_review=[])
    print("  per review: hits | sample neg | spec | recall | projected human reads for the ACTUAL search -> minutes @20s / @30s / @60s")
    for rid, g in P.groupby("rid"):
        gy, gs = g.label.values, g.s.values; n_neg = int((gy == 0).sum()); npos = int(gy.sum())
        spec = float((gs[gy == 0] < THR).mean()); rec = 1 - ((gs < THR) & (gy == 1)).sum() / npos
        hits = int(S.loc[rid, "hits"]); n_pos_in_hits = int(round(float(S.loc[rid, "search_recall"]) * float(S.loc[rid, "n_pos"])))
        reads = rec * n_pos_in_hits + (1 - spec) * max(0, hits - n_pos_in_hits) + AUDIT * hits
        r = dict(review_id=rid, hits=hits, n_pos=npos, missed=int(((gs < THR) & (gy == 1)).sum()), spec=spec, recall=rec, human_reads=reads,
                 minutes_20s=reads * 20 / 60, minutes_30s=reads * 30 / 60, minutes_60s=reads * 60 / 60)
        out["per_review"].append(r)
        print(f"   {rid}: hits {hits:5d} | neg {n_neg:3d} | spec {spec:.3f} | recall {rec:.2f} ({r['missed']}/{npos} missed) | ~{reads:5.0f} reads -> {r['minutes_20s']:4.0f} / {r['minutes_30s']:4.0f} / {r['minutes_60s']:4.0f} min")
    tot = sum(r["human_reads"] for r in out["per_review"]); out["median_minutes_20s"] = float(np.median([r["minutes_20s"] for r in out["per_review"]]))
    out["reviews_within_1h_at_20s"] = int(sum(r["minutes_20s"] <= 60 for r in out["per_review"])); out["reviews_within_1h_at_30s"] = int(sum(r["minutes_30s"] <= 60 for r in out["per_review"]))
    print(f"  searches fitting one hour: {out['reviews_within_1h_at_20s']}/{len(out['per_review'])} at 20 s/record, {out['reviews_within_1h_at_30s']}/{len(out['per_review'])} at 30 s/record | median {out['median_minutes_20s']:.0f} min @20 s")
    print("  misses:")
    for r in P[(P.label == 1) & (P.s < THR)].itertuples():
        print(f"    [{r.rid}] score {int(r.s)} '{r.why}' | {r.title[:85]}")
    (ROOT / "outputs/real_search_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
