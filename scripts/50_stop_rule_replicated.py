"""Replicated-population estimate of the score-order stop rule. Each sampled negative is replicated w times (w = unsampled hits / sampled negatives, rounded), includes kept once; records with equal A+B are interleaved at random (many replicates per tie), then a human reads in descending A+B and stops after K consecutive non-includes.
Averages over R random draws. This removes the artifact of script 47/49, where one sampled negative of weight w >= K forms a single block of w consecutive non-includes.
Usage: python scripts/50_stop_rule_replicated.py <scratchpad_dir> --tag ab4 [--reps 200]"""
import io, json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(sys.argv[1]); tag = sys.argv[sys.argv.index("--tag") + 1]; REPS = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 200
P = pd.read_parquet(ROOT / f"data/processed/pools_{tag}.parquet"); sv = pd.read_csv(ROOT / f"outputs/{tag}_search_survey.csv").set_index("review_id")
rows, k = [], 0
for rid, g in P.groupby("review_id"):
    g = g.sample(frac=1, random_state=0)
    for c0 in range(0, len(g), 40):
        ch = g.iloc[c0:c0 + 40]
        A = json.loads((S / f"{tag}_A" / f"out_{k:02d}.json").read_text(encoding="utf-8")); B = json.loads((S / f"{tag}_B" / f"out_{k:02d}.json").read_text(encoding="utf-8"))
        inp = [json.loads(l)["pmid"] for l in (S / f"{tag}_A" / f"in_{k:02d}.jsonl").read_text(encoding="utf-8").splitlines()[1:]]
        assert inp == [str(x) for x in ch.pmid] and set(A) == set(inp) and set(B) == set(inp), f"batch {k} mismatch"
        for x in ch.itertuples(): rows.append(dict(rid=rid, label=int(x.label), s=A[str(x.pmid)][0] + B[str(x.pmid)][0]))
        k += 1
d = pd.DataFrame(rows); rng = np.random.default_rng(0)
def simulate(K):
    tot = dict(found=0, inc=0, reads=0.0, hits=0); per = {}
    for rid, g in d.groupby("rid"):
        s = sv.loc[rid]; pos = g[g.label == 1].s.to_numpy(); neg = g[g.label == 0].s.to_numpy()
        w = max(1, int(round(max(0, int(s.hits) - int(s.n_retrieved)) / max(1, len(neg)))))
        negs = np.repeat(neg, w); n_neg = len(negs); sc = np.concatenate([pos, negs]); lab = np.concatenate([np.ones(len(pos), int), np.zeros(n_neg, int)])
        f_acc = r_acc = 0.0
        for _ in range(REPS):
            order = np.lexsort((rng.random(len(sc)), -sc)); l = lab[order]
            run = 0; found = 0; reads = 0
            for v in l:
                reads += 1
                if v: found += 1; run = 0
                else:
                    run += 1
                    if run >= K: break
            f_acc += found; r_acc += reads
        f, r = f_acc / REPS, r_acc / REPS
        per[rid] = dict(found=round(f, 2), includes=len(pos), reads=round(r, 1), hits=len(sc), share=round(r / len(sc), 4))
        tot["found"] += f; tot["inc"] += len(pos); tot["reads"] += r; tot["hits"] += len(sc)
    return tot, per
KS = [int(x) for x in sys.argv[sys.argv.index("--ks") + 1].split(",")] if "--ks" in sys.argv else [75, 100]
for K in KS:
    t, per = simulate(K)
    print(f"{tag} K={K}: recall {t['found']/t['inc']:.4f} (lost {t['inc']-t['found']:.1f} of {t['inc']})  share of hits {t['reads']/t['hits']:.4f}  reads/include {t['reads']/max(1e-9,t['found']):.1f}")
    for rid, v in per.items(): print("  ", rid, v)
