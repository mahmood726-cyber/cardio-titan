"""Pre-registration U report: frozen both-low rule (A<25 AND B<25 -> exclude) on the fresh pools. Usage: python scripts/41_fresh_report.py <scratchpad_dir_with_u_A_and_u_B>
Maps batches back to (review, pmid) by replaying scripts/22's deterministic shuffle/chunking; verifies against the input files. Writes outputs/u_report.json."""
import io, json, math, sys
from pathlib import Path
import pandas as pd
from scipy.stats import beta
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(sys.argv[1]); THR = 25
P = pd.read_parquet(ROOT / "data/processed/pools_u.parquet")
sv = pd.read_csv(ROOT / "outputs/u_search_survey.csv").set_index("review_id")
rows, k = [], 0
for rid, g in P.groupby("review_id"):
    g = g.sample(frac=1, random_state=0)
    for c0 in range(0, len(g), 40):
        ch = g.iloc[c0:c0 + 40]
        A = json.loads((S / "u_A" / f"out_{k:02d}.json").read_text(encoding="utf-8")); B = json.loads((S / "u_B" / f"out_{k:02d}.json").read_text(encoding="utf-8"))
        inp = [json.loads(l)["pmid"] for l in (S / "u_A" / f"in_{k:02d}.jsonl").read_text(encoding="utf-8").splitlines()[1:]]
        assert inp == [str(x) for x in ch.pmid], f"batch {k} mapping mismatch"
        assert set(A) == set(inp) and set(B) == set(inp), f"batch {k} score keys mismatch"
        for x in ch.itertuples():
            rows.append(dict(rid=rid, pmid=str(x.pmid), label=int(x.label), A=A[str(x.pmid)][0], B=B[str(x.pmid)][0]))
        k += 1
d = pd.DataFrame(rows); d["excl"] = (d.A < THR) & (d.B < THR); d["kept"] = ~d.excl
inc = d[d.label == 1]; lost = inc[inc.excl]
n_inc = len(inc); n_lost = len(lost)
ub = beta.ppf(0.95, n_lost + 1, n_inc - n_lost) if n_lost < n_inc else 1.0          # one-sided 95% Clopper-Pearson upper bound on miss rate
out = dict(batches=k, records=len(d), includes=n_inc, includes_lost=n_lost, recall=round(1 - n_lost / n_inc, 4), recall_lower95=round(1 - ub, 4),
           lost_records=lost[["rid", "pmid", "A", "B"]].to_dict("records"),
           A_only_recall=round(1 - ((inc.A < THR).sum()) / n_inc, 4), B_only_recall=round(1 - ((inc.B < THR).sum()) / n_inc, 4))
per, tot = [], dict(H=0, inc_read=0.0, noninc_read=0.0)
for rid, g in d.groupby("rid"):
    s = sv.loc[rid]; H = int(s.hits); pos = g[g.label == 1]; neg = g[g.label == 0]
    q = neg.kept.mean() if len(neg) else float("nan")
    pos_ret = int(s.n_retrieved); neg_pop = max(0, H - pos_ret)
    inc_read = int(pos.kept.sum()); noninc = q * neg_pop
    per.append(dict(rid=rid, hits=H, includes=len(pos), lost=int(len(pos) - inc_read), neg_pass_rate=round(q, 3), pool_share=round(g.kept.mean(), 3),
                    real_share=round((inc_read + noninc) / H, 3), real_noninclude_share=round(noninc / H, 3), reads=round(inc_read + noninc)))
    tot["H"] += H; tot["inc_read"] += inc_read; tot["noninc_read"] += noninc
out["pool_share"] = round(d.kept.mean(), 4); out["pool_noninclude_read_share"] = round(((d.label == 0) & d.kept).mean(), 4)
out["real_search_pooled"] = dict(hits=tot["H"], reads=round(tot["inc_read"] + tot["noninc_read"]), share=round((tot["inc_read"] + tot["noninc_read"]) / tot["H"], 4),
                                 noninclude_share=round(tot["noninc_read"] / tot["H"], 4), reads_per_include=round((tot["inc_read"] + tot["noninc_read"]) / max(1, tot["inc_read"]), 1))
out["per_review"] = per
(ROOT / "outputs/u_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "per_review"}, indent=1)); print(pd.DataFrame(per).to_string(index=False))
