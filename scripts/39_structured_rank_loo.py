"""Exploratory: leave-one-review-out ranking of the records kept by the both-low rule, using A/B scores + CT.gov structured features (AACT) + inclusion-list prior.
Question: how many kept non-includes could a learned score drop while keeping every include (threshold fixed from the OTHER reviews only)?
Usage: python scripts/39_structured_rank_loo.py [--aact DIR] (or env AACT_TSV_DIR). Development pools; exploratory; no AI calls."""
import argparse, os, re, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); ap.add_argument("--aact", default=os.environ.get("AACT_TSV_DIR")); a = ap.parse_args()
if not a.aact: sys.exit("give --aact DIR or set AACT_TSV_DIR")
D = Path(a.aact)
d = pd.read_pickle(ROOT / "outputs/structured_eval2.pkl")
k = d[d.route != "exclude"].copy().reset_index(drop=True)
ncts = set(k.nct2.dropna())
st = pd.read_csv(D / "studies.txt", sep="|", dtype=str, usecols=["nct_id", "phase", "enrollment", "start_date", "number_of_arms", "overall_status", "study_type"], low_memory=False)
st = st[st.nct_id.isin(ncts)].set_index("nct_id")
dg = pd.read_csv(D / "design_groups.txt", sep="|", dtype=str, usecols=["nct_id", "group_type"], low_memory=False)
dg = dg[dg.nct_id.isin(ncts)]
plc = dg.assign(p=dg.group_type.str.contains("PLACEBO", na=False)).groupby("nct_id").p.max()
act = dg.assign(p=dg.group_type.str.contains("ACTIVE", na=False)).groupby("nct_id").p.max()
oc = pd.read_csv(D / "outcomes.txt", sep="|", dtype=str, usecols=["nct_id", "outcome_type", "title"], low_memory=False)
oc = oc[oc.nct_id.isin(ncts) & (oc.outcome_type == "PRIMARY")]
mace = oc.assign(p=oc.title.str.contains(r"cardiovascular death|MACE|major adverse|myocardial infarction|stroke", case=False, regex=True)).groupby("nct_id").p.max()
mort = oc.assign(p=oc.title.str.contains(r"death|mortality|survival", case=False, regex=True)).groupby("nct_id").p.max()
renal = oc.assign(p=oc.title.str.contains(r"kidney|renal|eGFR|albumin", case=False, regex=True)).groupby("nct_id").p.max()
hf = oc.assign(p=oc.title.str.contains(r"heart failure|hospitali", case=False, regex=True)).groupby("nct_id").p.max()
f = pd.DataFrame({"A": k.A, "B": k.B})
n = k.nct2
f["has_nct"] = n.notna().astype(int)
f["enroll"] = np.log1p(pd.to_numeric(n.map(st.enrollment), errors="coerce"))
f["year"] = pd.to_datetime(n.map(st.start_date), errors="coerce").dt.year
f["placebo_arm"] = n.map(plc).astype(float); f["active_arm"] = n.map(act).astype(float)
f["narms"] = pd.to_numeric(n.map(st.number_of_arms), errors="coerce")
f["p_mace"] = n.map(mace).astype(float); f["p_mort"] = n.map(mort).astype(float); f["p_renal"] = n.map(renal).astype(float); f["p_hf"] = n.map(hf).astype(float)
f["phase3"] = n.map(st.phase).str.contains("3", na=False).astype(int)
f["title_len"] = k.title.str.len()
# prior: PMID/NCT positive in ANOTHER review
pos = d[d.label == 1]
f["prior"] = [int(((pos.pmid == p) & (pos.rid != r)).any() or (isinstance(c, str) and ((pos.nct2 == c) & (pos.rid != r)).any())) for p, c, r in zip(k.pmid, n, k.rid)]
y = k.label.values; rid = k.rid.values
out = {}
for name, cols in [("AB only", ["A", "B"]), ("AB+prior", ["A", "B", "prior"]), ("AB+prior+structured", list(f.columns))]:
    res = []
    for r in sorted(set(rid)):
        tr, te = rid != r, rid == r
        m = HistGradientBoostingClassifier(max_depth=3, max_iter=80, learning_rate=0.07, random_state=0)
        m.fit(f.loc[tr, cols], y[tr])
        # threshold from the training reviews only: below the lowest score of any training include (zero loss on training data), with cross-fitted scores
        sc_tr = np.zeros(tr.sum()); idx = np.where(tr)[0]; rtr = rid[tr]
        for r2 in set(rtr):
            m2 = HistGradientBoostingClassifier(max_depth=3, max_iter=80, learning_rate=0.07, random_state=0)
            msk = rtr != r2; m2.fit(f.loc[idx[msk], cols], y[idx[msk]]); sc_tr[~msk] = m2.predict_proba(f.loc[idx[~msk], cols])[:, 1]
        thr = sc_tr[y[tr] == 1].min()
        s = m.predict_proba(f.loc[te, cols])[:, 1]
        drop = s < thr
        res.append((r, int(te.sum()), int(y[te].sum()), int(drop.sum()), int(y[te][drop].sum())))
    t = np.array([x[1:] for x in res]).sum(0)
    out[name] = (t, res)
    print(f"{name}: kept {t[0]}, includes {t[1]}, droppable {t[2]} ({t[2]/t[0]:.1%} of kept), includes lost {t[3]}")
for r in out["AB+prior+structured"][1]: print(r)
