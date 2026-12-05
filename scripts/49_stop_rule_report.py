"""Pre-registration AA report: human reads in descending A+B order and stops after K consecutive non-includes (primary K=75, secondary K=100) on the new pools.
Usage: python scripts/49_stop_rule_report.py <scratchpad_dir_with_u2_A_and_u2_B> [--tag u2]. Replays scripts/48's shuffle; negatives weighted to real-search scale as in scripts/47. Writes outputs/aa_report.json."""
import io, json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(sys.argv[1]); tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "u2"
P = pd.read_parquet(ROOT / f"data/processed/pools_{tag}.parquet"); sv = pd.read_csv(ROOT / f"outputs/{tag}_search_survey.csv").set_index("review_id")
rows, k = [], 0
for rid, g in P.groupby("review_id"):
    g = g.sample(frac=1, random_state=0)
    for c0 in range(0, len(g), 40):
        ch = g.iloc[c0:c0 + 40]
        A = json.loads((S / f"{tag}_A" / f"out_{k:02d}.json").read_text(encoding="utf-8")); B = json.loads((S / f"{tag}_B" / f"out_{k:02d}.json").read_text(encoding="utf-8"))
        inp = [json.loads(l)["pmid"] for l in (S / f"{tag}_A" / f"in_{k:02d}.jsonl").read_text(encoding="utf-8").splitlines()[1:]]
        assert inp == [str(x) for x in ch.pmid], f"batch {k} mapping mismatch"
        assert set(A) == set(inp) and set(B) == set(inp), f"batch {k} score keys mismatch"
        for x in ch.itertuples(): rows.append(dict(rid=rid, pmid=str(x.pmid), label=int(x.label), A=A[str(x.pmid)][0], B=B[str(x.pmid)][0]))
        k += 1
d = pd.DataFrame(rows); d["s"] = d.A + d.B
rng = np.random.default_rng(0); H = int(sv.hits.sum()); parts = []
for rid, g in d.groupby("rid"):
    s = sv.loc[rid]; w = max(0, int(s.hits) - int(s.n_retrieved)) / max(1, int((g.label == 0).sum()))
    parts.append(g.assign(w=np.where(g.label == 1, 1.0, w), j=rng.random(len(g))))
R = pd.concat(parts)
def run(K):
    out = {}
    for rid, g in R.groupby("rid"):
        g = g.sort_values(["s", "j"], ascending=[False, True]); run_w = reads = 0.0; f = 0; last_inc_reads = 0.0
        for lab, w in zip(g.label.to_numpy(), g.w.to_numpy()):
            reads += w if lab == 0 else 1
            if lab == 1: f += 1; run_w = 0.0; last_inc_reads = reads
            else:
                run_w += w
                if run_w >= K: break
        out[rid] = dict(found=f, includes=int(g.label.sum()), reads=round(reads, 1), hits=int(sv.loc[rid].hits), reads_after_last_include=round(reads - last_inc_reads, 1))
    return out
res = dict(records=len(d), includes=int(d.label.sum()), hits=H, A_B_batches=k)
for K in (75, 100):
    pr = run(K); F = sum(v["found"] for v in pr.values()); N = sum(v["includes"] for v in pr.values()); Rd = sum(v["reads"] for v in pr.values())
    rids = list(pr); b = np.random.default_rng(1); rec, shr = [], []
    for _ in range(2000):
        pick = b.choice(len(rids), len(rids)); rec.append(sum(pr[rids[i]]["found"] for i in pick) / sum(pr[rids[i]]["includes"] for i in pick))
        shr.append(sum(pr[rids[i]]["reads"] for i in pick) / sum(pr[rids[i]]["hits"] for i in pick))
    res[f"K{K}"] = dict(recall=round(F / N, 4), includes_lost=N - F, share_of_hits=round(Rd / H, 4), reads_per_include=round(Rd / max(1, F), 1),
                        bootstrap_recall_p5=round(float(np.percentile(rec, 5)), 4), bootstrap_share_p5_p95=[round(float(np.percentile(shr, 5)), 4), round(float(np.percentile(shr, 95)), 4)], per_review=pr)
res["bar1_recall_ge_0.98_K75"] = bool(res["K75"]["recall"] >= 0.98); res["bar2_share_le_0.10_K75"] = bool(res["K75"]["share_of_hits"] <= 0.10)
(ROOT / "outputs/aa_report.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps({k2: v for k2, v in res.items() if not k2.startswith("K")}, indent=1))
for K in (75, 100):
    print(f"K={K}:", {a: b for a, b in res[f"K{K}"].items() if a != "per_review"})
    for rid, v in res[f"K{K}"]["per_review"].items(): print("  ", rid, v)
