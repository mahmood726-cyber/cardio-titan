"""Pre-registration W report: rule W = rule U plus 'exclude if reviewer C < 25' on the band max(A,B)<60. Usage: python scripts/42_third_reviewer_report.py <scratchpad_dir> (needs u_scores.csv from script 41's table and u_C/band.csv + out_NN.json). Writes outputs/w_report.json."""
import io, json, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(sys.argv[1]); THR = 25
d = pd.read_csv(S / "u_scores.csv", dtype={"pmid": str}); d["key"] = d.rid + "|" + d.pmid
band = pd.read_csv(S / "u_C" / "band.csv", dtype={"pmid": str})
C = {}
for f in sorted((S / "u_C").glob("out_*.json")):
    C.update({k: v[0] for k, v in json.loads(f.read_text(encoding="utf-8")).items()})
assert set(C) == set(band.key), f"C keys mismatch: {len(C)} vs {len(band)}"
d["C"] = d.key.map(C)
d["exclW"] = d.excl | (d.C < THR)
inc = d[d.label == 1]; lost_new = inc[(~inc.excl) & inc.exclW]
sv = pd.read_csv(ROOT / "outputs/u_search_survey.csv").set_index("review_id")
tot = dict(H=0, inc=0.0, non=0.0)
for rid, g in d.groupby("rid"):
    s = sv.loc[rid]; H = int(s.hits); pos = g[g.label == 1]; neg = g[g.label == 0]
    q = (~neg.exclW).mean() if len(neg) else 0.0
    tot["H"] += H; tot["inc"] += int((~pos.exclW).sum()); tot["non"] += q * max(0, H - int(s.n_retrieved))
out = dict(band_records=len(band), band_includes=int(band.label.sum()), C_excluded=int((d.C < THR).sum()), C_excluded_includes=int(((d.C < THR) & (d.label == 1)).sum()),
           additional_includes_lost=len(lost_new), lost_records=lost_new[["rid", "pmid", "A", "B", "C"]].to_dict("records"),
           bar1_zero_additional_loss=bool(len(lost_new) == 0), pool_share_U=round((~d.excl).mean(), 4), pool_share_W=round((~d.exclW).mean(), 4),
           real_share_W=round((tot["inc"] + tot["non"]) / tot["H"], 4), real_noninclude_share_W=round(tot["non"] / tot["H"], 4),
           reads_per_include_W=round((tot["inc"] + tot["non"]) / max(1, tot["inc"]), 1))
(ROOT / "outputs/w_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))
