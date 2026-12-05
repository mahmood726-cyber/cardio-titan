"""Pre-registration X report: rule X = rule U plus exclude if reviewer D < 25 on records with registry or OA full-text evidence. Usage: python scripts/44_full_evidence_report.py <scratchpad_dir> (needs u_scores.csv from script 41's table and u_D/band.csv + out_NN.json). Writes outputs/x_report.json."""
import io, json, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
S = Path(sys.argv[1]); THR = 25
d = pd.read_csv(S / "u_scores.csv", dtype={"pmid": str}); d["key"] = d.rid + "|" + d.pmid
band = pd.read_csv(S / "u_D" / "band.csv").rename(columns={"id": "key"})
Dsc = {}
for f in sorted((S / "u_D").glob("out_*.json")):
    Dsc.update({k: v[0] for k, v in json.loads(f.read_text(encoding="utf-8")).items()})
assert set(Dsc) == set(band.key), f"D keys mismatch: {len(Dsc)} vs {len(band)}"
d["D"] = d.key.map(Dsc)
d["exclX"] = d.excl | (d.D < THR)
inc = d[d.label == 1]; lost_new = inc[(~inc.excl) & inc.exclX]
sv = pd.read_csv(ROOT / "outputs/u_search_survey.csv").set_index("review_id")
tot = dict(H=0, inc=0.0, non=0.0)
for rid, g in d.groupby("rid"):
    s = sv.loc[rid]; H = int(s.hits); pos = g[g.label == 1]; neg = g[g.label == 0]
    q = (~neg.exclX).mean() if len(neg) else 0.0
    tot["H"] += H; tot["inc"] += int((~pos.exclX).sum()); tot["non"] += q * max(0, H - int(s.n_retrieved))
out = dict(evidence_records=len(band), evidence_includes=int(band.label.sum()), D_excluded=int((d.D < THR).sum()), D_excluded_includes=int(((d.D < THR) & (d.label == 1)).sum()),
           additional_includes_lost=len(lost_new), lost_records=lost_new[["rid", "pmid", "A", "B", "D"]].to_dict("records"),
           bar1_zero_additional_loss=bool(len(lost_new) == 0), pool_share_U=round((~d.excl).mean(), 4), pool_share_X=round((~d.exclX).mean(), 4),
           real_share_X=round((tot["inc"] + tot["non"]) / tot["H"], 4), real_noninclude_share_X=round(tot["non"] / tot["H"], 4),
           reads_per_include_X=round((tot["inc"] + tot["non"]) / max(1, tot["inc"]), 1))
(ROOT / "outputs/x_report.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))
