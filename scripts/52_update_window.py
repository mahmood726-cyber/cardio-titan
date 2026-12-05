"""Pre-registration AD: previous-meta-analysis window. For each target review find its previous review (most shared included PMIDs, review year <= target year, >= 2 shared), extract that review's SEARCH DATE from its cached full text, and measure (i) how many pooled includes are covered by the previous review's list or published on/after the search year, (ii) the share of hits published on/after that year.
Usage: python scripts/52_update_window.py   (reads data/processed/pmc_reviews*.json, u*/ab reviews, pools_u/u2/ab4, data/raw/pmc/*.xml; writes outputs/ad_report.json)"""
import glob, io, json, re, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
MON = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
MN = r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
DATE = re.compile(rf"(?:\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{MN},?\s+(\d{{4}})\b)|(?:\b{MN}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b)|(?:\b{MN},?\s+(\d{{4}})\b)|(?:\b(\d{{4}})-(\d{{2}})(?:-(\d{{2}}))?\b)|(?:\b(\d{{1,2}})/(\d{{4}})\b)", re.I)
SEARCHY = re.compile(r"search|queried|retriev|inception|database", re.I)
def extract_dates(sentence):
    out = []
    for m in DATE.finditer(sentence):
        g = m.groups()
        try:
            if g[0]: y, mo = int(g[2]), MON[g[1][:3].lower()]                # 14 May 2021
            elif g[3]: y, mo = int(g[5]), MON[g[3][:3].lower()]              # May 14, 2021
            elif g[6]: y, mo = int(g[7]), MON[g[6][:3].lower()]              # May 2021
            elif g[8]: y, mo = int(g[8]), int(g[9])                          # 2021-05(-14)
            elif g[11]: y, mo = int(g[12]), int(g[11])                       # 05/2021
            elif g[13]: y, mo = int(g[15]), int(g[14])                       # 31/03/2025 (day/month/year)
            else: continue
        except Exception: continue
        if 2000 <= y <= 2027 and 1 <= mo <= 12: out.append((y, mo))
    return out
def search_date(rid, pub_year):
    f = ROOT / "data/raw/pmc" / f"{rid}.xml"
    if not f.exists(): return None
    t = re.sub(r"<[^>]+>", " ", f.read_text(encoding="utf-8", errors="replace")); t = re.sub(r"\s+", " ", t)
    m = re.search(r"\bmethods?\b", t, re.I); head = t[:12000] if not m else t[max(0, m.start() - 3000): m.start() + 9000]     # abstract + start of Methods
    best = None
    for s in re.split(r"(?<=[.;])\s+", head):
        if SEARCHY.search(s):
            for ym in extract_dates(s):
                if pub_year and ym[0] > pub_year: continue
                if best is None or ym > best: best = ym
    return best
revs = {}
for f in glob.glob(str(ROOT / "data/processed/pmc_reviews*.json")) + [str(ROOT / f"data/processed/{n}") for n in ("u_reviews.json", "u2_reviews.json", "ab_reviews.json")]:
    try:
        for r in json.loads(Path(f).read_text(encoding="utf-8")): revs.setdefault(r["review_id"], r)
    except Exception: pass
pools = {t: pd.read_parquet(ROOT / f"data/processed/pools_{t}.parquet") for t in ("u", "u2", "ab4")}
surv = {t: pd.read_csv(ROOT / f"outputs/{t}_search_survey.csv").set_index("review_id") for t in pools}
rows, nw = [], 0
for t, P in pools.items():
    for rid, g in P.groupby("review_id"):
        T = revs[rid]; ty = int(T["review_year"]); tp = set(map(str, T["pmids"]))
        best = None
        for cid, c in revs.items():
            if cid == rid or not str(c["review_year"]).isdigit() or int(c["review_year"]) > ty: continue
            sh = len(tp & set(map(str, c["pmids"])))
            if sh >= 2 and (best is None or (sh, int(c["review_year"])) > (best[1], best[2])): best = (cid, sh, int(c["review_year"]))
        s = surv[t].loc[rid]; neg = g[g.label == 0]; w = max(0, int(s.hits) - int(s.n_retrieved)) / max(1, len(neg))
        row = dict(set=t, review=rid, target_year=ty, includes=int(g.label.sum()), hits=int(s.hits))
        if best is None: row["prior"] = None; rows.append(row); continue
        cid, sh, cy = best; sd = search_date(cid, cy); fb = sd is None
        cut_year = (cy - 1) if fb else sd[0]
        covered_set = set(map(str, revs[cid]["pmids"]))
        inc = g[g.label == 1]; cov = inc.pmid.astype(str).isin(covered_set)
        yrs = pd.to_numeric(inc.year, errors="coerce"); new_after = (~cov) & (yrs >= cut_year); missed = (~cov) & ~(yrs >= cut_year)
        negy = pd.to_numeric(neg.year, errors="coerce"); after_neg = (negy >= cut_year)
        hits_after = (after_neg.sum() * w + inc[yrs >= cut_year].shape[0]) / max(1, int(s.hits))
        row.update(prior=cid, shared=sh, prior_year=cy, search_date=(None if fb else f"{sd[0]}-{sd[1]:02d}"), fallback=fb, cutoff_year=cut_year, covered=int(cov.sum()), new_after=int(new_after.sum()), missed_before=int(missed.sum()), hits_after_share=round(float(hits_after), 3))
        rows.append(row)
df = pd.DataFrame(rows); has = df[df.prior.notna()]
print(df[["set", "review", "target_year", "includes", "hits", "prior", "shared", "prior_year", "search_date", "cutoff_year", "covered", "new_after", "missed_before", "hits_after_share"]].to_string(index=False))
out = dict(targets=len(df), with_prior=len(has), extracted_dates=int((~has.fallback.astype(bool)).sum()) if len(has) else 0, fallback_dates=int(has.fallback.astype(bool).sum()) if len(has) else 0)
if len(has):
    I = has.includes.sum(); out.update(includes_in_targets_with_prior=int(I), covered=int(has.covered.sum()), new_after=int(has.new_after.sum()), missed_before=int(has.missed_before.sum()),
        recoverable_share=round(float((has.covered.sum() + has.new_after.sum()) / I), 4), hits_after_share_pooled=round(float((has.hits_after_share * has.hits).sum() / has.hits.sum()), 4))
    out["bar1_recoverable_ge_0.98"] = bool(out["recoverable_share"] >= 0.98); out["bar2_hits_after_le_0.50"] = bool(out["hits_after_share_pooled"] <= 0.50)
print(json.dumps(out, indent=1)); (ROOT / "outputs/ad_report.json").write_text(json.dumps(dict(summary=out, rows=rows), indent=1, default=str), encoding="utf-8")
