"""Make identical A and B input batches (one record per line, criteria on line 1) for a pools file, replaying the shuffle used by scripts/41 and 49 (per review, random_state=0, chunks of 40).
Usage: python scripts/48_make_ab_batches.py --pools pools_u2.parquet --texts pools_u2.parquet.texts.json --out DIR  -> DIR/u2_A/in_NN.jsonl and DIR/u2_B/in_NN.jsonl"""
import argparse, io, json, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.criteria import build_criteria  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--pools", required=True); ap.add_argument("--texts", required=True); ap.add_argument("--out", required=True); ap.add_argument("--tag", default="u2")
a = ap.parse_args(); out = Path(a.out)
P = pd.read_parquet(ROOT / "data/processed" / a.pools); T = json.loads((ROOT / "data/processed" / a.texts).read_text(encoding="utf-8"))
for side in "AB": (out / f"{a.tag}_{side}").mkdir(parents=True, exist_ok=True)
k = 0
for rid, g in P.groupby("review_id"):
    g = g.sample(frac=1, random_state=0); crit = build_criteria(T[rid])
    for c0 in range(0, len(g), 40):
        ch = g.iloc[c0:c0 + 40]
        lines = [json.dumps(dict(criteria=crit), ensure_ascii=False)] + [json.dumps(dict(pmid=str(x.pmid), title=x.title, abstract=(x.abstract or "")[:2500]), ensure_ascii=False) for x in ch.itertuples()]
        for side in "AB": (out / f"{a.tag}_{side}" / f"in_{k:02d}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        k += 1
print("batches", k, "records", len(P), "includes", int(P.label.sum()))
