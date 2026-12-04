"""Pre-registration N, steps 2-3: apply frozen per-review registry filters to the local CT.gov universe; recall of validated included NCTs + workload.
Usage: python scripts/37_ctgov_source_eval.py   (needs outputs/ctgov_arm/filters.json; streams the jsonl)"""
import ast, hashlib, io, json, math, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ARM = ROOT / "outputs/ctgov_arm"

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return round(c-h, 3), round(c+h, 3)

def lst(x):
    if isinstance(x, list): return x
    try: return ast.literal_eval(x) if x else []
    except Exception: return [str(x)]

F = json.load(open(ARM / "filters.json", encoding="utf-8"))
print("filters sha256:", hashlib.sha256((ARM / "filters.json").read_bytes()).hexdigest()[:16])
d = pd.read_pickle(ROOT / "outputs/structured_eval2.pkl")
truth = d[d.valid.fillna(False).astype(bool) & (d.label == 1)].groupby("rid").nct2.apply(set).to_dict()
hits = {r: set() for r in truth}; stage = {r: {"all": 0, "rand": 0, "type": 0, "date": 0, "match": 0} for r in truth}
seen = {}
with open(ROOT / "data/raw/ctgov_cardio.jsonl", encoding="utf-8") as fh:
    for line in fh:
        x = json.loads(line); n = x["nct_id"]
        intv = " ".join(map(str, lst(x.get("interventions")))).lower() + " " + str(x.get("arm_groups", "")).lower()
        cond = " ".join(map(str, lst(x.get("conditions")) + lst(x.get("keywords")))).lower() + " " + str(x.get("title", "")).lower()
        types = set(lst(x.get("intervention_types"))); start = str(x.get("start") or "")[:7]
        for r, f in F.items():
            if r not in truth: continue
            s = stage[r]; s["all"] += 1
            if x.get("allocation") != "RANDOMIZED": continue
            s["rand"] += 1
            if types and not (types & set(f["allowed_intervention_types"])): continue
            s["type"] += 1
            if start and start < f["start_min"]: continue
            s["date"] += 1
            if any(t in intv for t in f["intervention_terms"]) and any(t in cond for t in f["condition_terms"]):
                s["match"] += 1; hits[r].add(n)
tot = got = 0; rows = []
for r, t in sorted(truth.items()):
    k = len(t & hits[r]); tot += len(t); got += k
    rows.append(dict(rid=r, truth=len(t), found=k, candidates=len(hits[r]), missed=sorted(t - hits[r])))
    print(f"{r}: found {k}/{len(t)}, candidates {len(hits[r])}, stages {stage[r]}")
print(f"\nREGISTERED-RECALL at retrieval (steps 2-3): {got}/{tot} = {got/tot:.3f} CI {wilson(got, tot)}")
pd.DataFrame(rows).to_csv(ARM / "retrieval_results.csv", index=False)
