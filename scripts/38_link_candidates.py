"""Pre-registration O: candidate generator. Writes outputs/linkage/candidates.pkl (record -> top-5 NCTs) and prints top-5 recall on the gold pairs.
Usage: python scripts/38_link_candidates.py [--aact DIR]   (AACT dir from --aact or env AACT_TSV_DIR)"""
import argparse, io, json, math, os, re, sqlite3, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
NRE = re.compile(r"(?:\bn\s*=\s*|\b(?:total of|enrolled|randomi[sz]ed|randomly assigned)\s+)(\d[\d,]{1,6})\b|(\d[\d,]{1,6})\s+(?:patients|participants|subjects|adults|individuals|women|men|children)\b", re.I)

def sample_n(text):
    v = []
    for m in NRE.finditer(text or ""):
        try: v.append(int((m.group(1) or m.group(2)).replace(",", "")))
        except ValueError: pass
    return max(v) if v else None

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return round(c-h, 3), round(c+h, 3)

def main(aact, v2=False):
    D = Path(aact)
    st = pd.read_csv(D / "studies.txt", sep="|", dtype=str, usecols=["nct_id", "brief_title", "official_title", "acronym", "study_type", "start_date", "enrollment"], low_memory=False)
    st = st[st.study_type == "INTERVENTIONAL"].reset_index(drop=True)
    iv = pd.read_csv(D / "interventions.txt", sep="|", dtype=str, usecols=["nct_id", "name"], low_memory=False).dropna().groupby("nct_id").name.apply(" ".join)
    if v2:
        cd = pd.read_csv(D / "conditions.txt", sep="|", dtype=str, usecols=["nct_id", "name"], low_memory=False).dropna().groupby("nct_id").name.apply(" ".join)
        st["cond"] = st.nct_id.map(cd).fillna("")
    else:
        st["cond"] = ""
    st["txt"] = (st.cond + " " + st.brief_title.fillna("") + " " + st.official_title.fillna("") + " " + st.acronym.fillna("") + " " + st.nct_id.map(iv).fillna("")).str.lower()
    st["yr"] = pd.to_numeric(st.start_date.str[:4], errors="coerce"); st["enr"] = pd.to_numeric(st.enrollment, errors="coerce")
    d = pd.read_pickle(ROOT / "outputs/structured_eval2.pkl"); d["pmid"] = d.pmid.astype(str); d = d.drop_duplicates("pmid").reset_index(drop=True)
    c = sqlite3.connect(ROOT / "data/raw/pubmed_cache_v2.sqlite"); c2 = sqlite3.connect(ROOT / "data/raw/pubmed_cache.sqlite"); ab = {}
    for p in d.pmid:
        for cc in (c, c2):
            r = cc.execute("select js from rec where pmid=?", (p,)).fetchone()
            if r: ab[p] = json.loads(r[0]); break
    d["text"] = [((ab.get(p, {}).get("title") or "") + " " + (ab.get(p, {}).get("abstract") or "")).lower() for p in d.pmid]
    d["n"] = [sample_n(t) for t in d.text]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, stop_words="english", max_features=600000, dtype=np.float32)
    X = vec.fit_transform(st.txt); S = (vec.transform(d.text) @ X.T).tocsr()
    ids, yr, enr = st.nct_id.values, st.yr.values, st.enr.values; out = []
    for i in range(len(d)):
        r = S.getrow(i); py = pd.to_numeric(str(d.year.iloc[i])[:4], errors="coerce"); n = d.n.iloc[i]
        sc = r.data.copy(); ix = r.indices
        ok = np.ones(len(ix), bool) if np.isnan(py) else (yr[ix] <= py) & (yr[ix] >= py - 15)
        if n: sc = sc + 0.3 * (np.abs(enr[ix] - n) / n <= 0.10)
        sc = np.where(ok, sc, -1); o = np.argsort(-sc)[:(10 if v2 else 5)]
        out.append([(ids[ix[j]], float(sc[j])) for j in o if sc[j] > 0])
    d["cands"] = out
    (ROOT / "outputs/linkage").mkdir(parents=True, exist_ok=True); d.to_pickle(ROOT / "outputs/linkage" / ("candidates_v2.pkl" if v2 else "candidates.pkl"))
    g = d[d.valid.fillna(False).astype(bool)]; hit = sum(t in [x[0] for x in cs] for t, cs in zip(g.nct2, g.cands))
    print(f"gold pairs {len(g)}; true NCT in top-{10 if v2 else 5}: {hit}/{len(g)} = {hit/len(g):.3f} CI {wilson(hit, len(g))}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--aact", default=os.environ.get("AACT_TSV_DIR")); ap.add_argument("--v2", action="store_true"); a = ap.parse_args()
    if not a.aact: sys.exit("give --aact DIR or set AACT_TSV_DIR")
    main(a.aact, a.v2)
