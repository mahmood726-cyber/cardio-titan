"""Pre-registered scoring of the sealed Claude-screener run (docs/llm_sealed_preregistration.md).
Primary = faithful run (out_*.json); disclosed comparison = original truncated batches 14-23 (trunc_out_*.json).
Writes outputs/sealed_llm_report.json. Usage: python scripts/17_sealed_llm_report.py <llm_sealed_dir>"""
import glob, io, json, shutil, sys, tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
AUDIT = 0.002


def load_scores(d, patterns):
    sc = {}
    for pat in patterns:
        for f in sorted(glob.glob(str(Path(d) / pat))):
            for k, v in json.load(open(f, encoding="utf-8")).items():
                sc[str(k)] = float(v[0] if isinstance(v, list) else v)
    return sc


def evaluate(key, sc, thr, full_n):
    k = key[key.pmid.isin(sc)].copy()
    k["s"] = k.pmid.map(sc)
    out = dict(thr=thr, n_scored=len(k), n_expected=len(key), reviews=[])
    tot_h = tot_n = 0.0
    for rid, g in k.groupby("rid"):
        y, s = g.label.values, g.s.values
        pos, neg = int(y.sum()), int((y == 0).sum())
        missed = int(((s < thr) & (y == 1)).sum())
        spec = float((s[y == 0] < thr).mean()) if neg else float("nan")
        n_full = full_n[rid]                       # real pool size: positives + all topical negatives
        neg_full = max(0, n_full - pos)
        human = (pos - missed) + (0 if neg == 0 else (1 - spec) * neg_full) + np.ceil(AUDIT * n_full)
        out["reviews"].append(dict(review_id=rid, n_pos=pos, n_neg_sampled=neg, missed=missed, spec=spec, n_full_pool=int(n_full),
                                   projected_human_share=float(human / n_full)))
        tot_h += human; tot_n += n_full
    y, s = k.label.values, k.s.values
    out["pooled_recall"] = float(1 - ((s < thr) & (y == 1)).sum() / y.sum())
    out["pooled_specificity"] = float((s[y == 0] < thr).mean())
    out["macro_recall"] = float(np.mean([1 - r["missed"] / r["n_pos"] for r in out["reviews"]]))
    out["includes_missed"] = int(((s < thr) & (y == 1)).sum()); out["includes"] = int(y.sum())
    out["projected_human_share_pooled"] = float(tot_h / tot_n)
    out["reviews_with_recall_ge_095"] = int(sum(1 for r in out["reviews"] if 1 - r["missed"] / r["n_pos"] >= 0.95))
    return out


def main(d):
    key = pd.read_csv(Path(d) / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    corpus = pd.read_parquet(ROOT / "data/processed/corpus.parquet", columns=["review_id", "pmid"])
    full_n = corpus.groupby("review_id").size().to_dict()
    faithful = load_scores(d, ["out_*.json"])
    trunc = dict(faithful)
    trunc.update(load_scores(d, ["trunc_out_*.json"]))   # replace batches 14-23 with the original truncated outputs
    res = {}
    for name, sc in (("faithful_primary", faithful), ("truncated_disclosed", trunc)):
        res[name] = {f"thr{t}": evaluate(key, sc, t, full_n) for t in (25, 30)}
    res["note"] = ("proxy negatives include unlabeled positives => specificity is a lower bound; human share is PROJECTED from per-review "
                   "specificity at the real pool size, not measured; no auto-include zone (all records >= thr go to a human)")
    (ROOT / "outputs/sealed_llm_report.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for name in ("faithful_primary", "truncated_disclosed"):
        for t in (25, 30):
            r = res[name][f"thr{t}"]
            print(f"[{name}] thr<{t}: scored {r['n_scored']}/{r['n_expected']} | recall pooled {r['pooled_recall']:.4f} macro {r['macro_recall']:.4f} "
                  f"(missed {r['includes_missed']}/{r['includes']}) | specificity {r['pooled_specificity']:.3f} | projected human share {r['projected_human_share_pooled']:.3f} "
                  f"| reviews recall>=0.95: {r['reviews_with_recall_ge_095']}/24")
    print("per review (faithful, thr<25): review_id n_pos missed spec proj_human")
    for r in sorted(res["faithful_primary"]["thr25"]["reviews"], key=lambda x: x["spec"]):
        print(f"  {r['review_id']:<14} pos={r['n_pos']:>2} missed={r['missed']} spec={r['spec']:.2f} human~{r['projected_human_share']:.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
