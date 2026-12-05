"""Oracle bound on human reading for the fresh pools: order records by reviewer scores, find the share of REAL-search hits a human must read to reach a recall target if the stopping point were known (best case). Usage: python scripts/47_oracle_bound.py <scratchpad_with_u_scores.csv>"""
import io, sys, numpy as np, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
d = pd.read_csv(Path(sys.argv[1]) / "u_scores.csv", dtype={"pmid": str}); sv = pd.read_csv(ROOT / "outputs/u_search_survey.csv").set_index("review_id")
d["s"] = d.A + d.B
rng = np.random.default_rng(0)
H = int(sv.hits.sum()); rows = []
for rid, g in d.groupby("rid"):
    s = sv.loc[rid]; neg = g[g.label == 0]; w = max(0, int(s.hits) - int(s.n_retrieved)) / max(1, len(neg))
    g = g.assign(w=np.where(g.label == 1, 1.0, w), j=rng.random(len(g))).sort_values(["s", "j"], ascending=[False, True]).reset_index(drop=True)
    rows.append(g)
R = pd.concat(rows)
print("hits", H, "includes", int(R.label.sum()))
def per_review_oracle(drop_total):
    """Allow `drop_total` includes to be missed overall; choose the misses that save most reads."""
    pos = []; base = 0.0
    for rid, g in R.groupby("rid"):
        cum = g.w.cumsum().to_numpy(); idx = np.flatnonzero(g.label.to_numpy() == 1)
        reads_at = cum[idx]                                  # reads needed to reach k-th include (in rank order)
        base += reads_at[-1] if len(idx) else 0
        # saving from dropping the last j includes = reads_at[-1]-reads_at[-1-j]
        for j in range(1, min(drop_total, len(idx) - 1) + 1):
            pos.append((rid, j, reads_at[-j] - (reads_at[-j - 1] if len(idx) > j else 0)))
    # greedy marginal savings
    pos = sorted(pos, key=lambda x: -x[2])[:drop_total]
    return (base - sum(p[2] for p in pos)) / H
for drops in [0, 3, 8, 16]:
    print(f"oracle per-review stop, allow {drops} missed of {int(R.label.sum())} (recall {1-drops/R.label.sum():.3f}): reads = {per_review_oracle(drops):.3f} of hits")
print("static global threshold on A+B (no oracle):")
for t in [20, 30, 40, 50, 60, 80, 100, 120, 140]:
    k = R[R.s >= t]; print(f"  A+B>={t}: recall {k.label.sum()/R.label.sum():.3f}  share {k.w.sum()/H:.3f}")

# ---- exploratory: human reads in A+B order and stops after K consecutive non-include reads (negatives weighted to real-search scale) ----
def run_stop(K, order_col="s"):
    tot_reads = 0.0; found = 0
    for rid, g in R.groupby("rid"):
        g = g.sort_values([order_col, "j"], ascending=[False, True]); run = 0.0; reads = 0.0; f = 0
        for lab, w in zip(g.label.to_numpy(), g.w.to_numpy()):
            reads += w if lab == 0 else 1
            if lab == 1: f += 1; run = 0.0
            else:
                run += w
                if run >= K: break
        tot_reads += reads; found += f
    return found / R.label.sum(), tot_reads / H
print("stop after K consecutive real-scale non-include reads (read in A+B order):")
for K in [25, 50, 75, 100, 150, 200, 300, 500]:
    r, sh = run_stop(K); print(f"  K={K}: recall {r:.3f} share of hits read {sh:.3f}")

# ---- per-review breakdown and bootstrap over reviews for K in (50, 75, 100) ----
def per_review(K):
    out = {}
    for rid, g in R.groupby("rid"):
        g = g.sort_values(["s", "j"], ascending=[False, True]); run = reads = 0.0; f = 0
        for lab, w in zip(g.label.to_numpy(), g.w.to_numpy()):
            reads += w if lab == 0 else 1
            if lab == 1: f += 1; run = 0.0
            else:
                run += w
                if run >= K: break
        out[rid] = (f, int(g.label.sum()), reads, int(sv.loc[rid].hits))
    return out
for K in (75, 100):
    pr = per_review(K); print(f"K={K} per review (found/includes, share of hits read):")
    for rid, (f, n, rd, h) in pr.items(): print(f"  {rid}: {f}/{n}  share {rd/h:.3f}  hits {h}")
    rids = list(pr); b = np.random.default_rng(1); rec, shr = [], []
    for _ in range(2000):
        pick = b.choice(len(rids), len(rids)); F = sum(pr[rids[i]][0] for i in pick); N = sum(pr[rids[i]][1] for i in pick)
        rec.append(F / N); shr.append(sum(pr[rids[i]][2] for i in pick) / sum(pr[rids[i]][3] for i in pick))
    print(f"  bootstrap over reviews: recall 5th pct {np.percentile(rec,5):.3f} median {np.median(rec):.3f}; share 5-95% {np.percentile(shr,5):.3f}-{np.percentile(shr,95):.3f}")
