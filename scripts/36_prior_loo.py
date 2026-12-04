"""Leave-one-review-out inclusion-list prior (pre-registration M). Usage: python scripts/36_prior_loo.py"""
import io, math, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return round(c-h, 3), round(c+h, 3)

df = pd.read_pickle(ROOT / "outputs/structured_eval2.pkl")
df["nctv"] = df.nct2.where(df.valid.fillna(False).astype(bool)) if "valid" in df else df.nct2
pos = df[df.label == 1]
def prior(r):
    o = pos[pos.rid != r.rid]
    return bool((o.pmid == r.pmid).any() or (r.nctv is not None and pd.notna(r.nctv) and (o.nctv == r.nctv).any()))
df["prior"] = df.apply(prior, axis=1)
N = len(df); P = int(df.label.sum())
print(f"records {N}, positives {P}, reviews {df.rid.nunique()}")
for v in (True, False):
    g = df[df.prior == v]; k = int(g.label.sum()); print(f"prior={v}: n={len(g)} positives={k} rate={k/max(1,len(g)):.3f} CI={wilson(k, len(g))}")
low = (df.A < 25) & (df.B < 25)
miss = df[low & (df.label == 1)]; resc = miss[miss.prior]
print(f"both-low positives (missed by rule): {len(miss)}; carrying prior (rescued): {len(resc)}")
cost = df[low & df.prior & (df.label == 0)]
print(f"extra reads from prior on both-low negatives: {len(cost)} = {100*len(cost)/N:.2f}% of records (bar <=1%)")
keep = ~low | df.prior
# one read per trial: records sharing a validated NCT read once
r = df[keep]; reads = r.nctv.isna().sum() + r.nctv.dropna().nunique()
rec = 1 - int((~keep & (df.label == 1)).sum()) / P
k = P - int((~keep & (df.label == 1)).sum())
print(f"combined: reads {reads} = {100*reads/N:.1f}% of records; recall {rec:.4f} CI={wilson(k, P)} (missed {P-k}/{P})")
print("verdict:", "useful" if len(resc) >= 1 and 100*len(cost)/N <= 1 else "not useful (within pre-set bars)")
