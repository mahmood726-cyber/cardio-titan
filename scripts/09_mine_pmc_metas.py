"""Mine open-access cardiology meta-analyses of RCTs from Europe PMC (labels source only; screening sources stay
PubMed/CT.gov/ISRCTN). Output: data/processed/pmc_reviews.json. Resumable (raw XML cached in data/raw/pmc/).
Usage: python scripts/09_mine_pmc_metas.py [--max 2500]
"""
import argparse, io, json, re, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.pmc import extract_included  # noqa: E402

EP = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
Q = ('(OPEN_ACCESS:y) AND (TITLE:"meta-analysis" OR TITLE:"systematic review" OR TITLE:"network meta") AND '
     '(MESH:"Cardiovascular Diseases" OR TITLE:"heart" OR TITLE:"cardiac" OR TITLE:"hypertension" OR TITLE:"coronary" OR '
     'TITLE:"atrial fibrillation" OR TITLE:"myocardial" OR TITLE:"cardiovascular") AND ("randomized controlled" OR "randomised controlled") '
     'AND PUB_YEAR:[2008 TO 2026] AND SRC:MED NOT TITLE:protocol NOT TITLE:"diagnostic accuracy" NOT TITLE:prognostic')
CARDIO = re.compile(r"\b(heart|cardi\w*|myocard\w*|coronary|atrial|ventricular|arrhythm\w*|angina|hypertensi\w*|antihypertensive|"
                    r"blood pressure|valv\w+|aortic|stent\w*|angioplasty|anticoagul\w*|atheroscl\w*|thrombo\w*|statin\w*|"
                    r"peripheral arter\w*|claudication|aneurysm|tavi|tavr|pci|cabg|lipid|cholesterol)\b", re.I)
BAD = re.compile(r"\b(cancer|tumou?r|oncolog\w*|stroke only|dental|neonat\w*|preterm|covid\w*|pregnan\w*|diagnostic|screening|"
                 r"observational|cohort|machine learning|prognos\w*|prediction)\b", re.I)


def get(url, params=None, tries=3):
    for k in range(tries):
        try:
            r = requests.get(url, params=params, timeout=25)
            if r.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(r.status_code)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r
        except Exception:
            if k == tries - 1:
                return None
            time.sleep(min(2 ** k, 20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=2500)
    ap.add_argument("--wide", action="store_true", help="broader query (drops the free-text RCT phrase; adds Heart/Vascular Diseases, Hypertension MeSH)")
    ap.add_argument("--out", default="pmc_reviews.json")
    a = ap.parse_args()
    global Q
    if a.wide:
        Q = ('(OPEN_ACCESS:y) AND (TITLE:"meta-analysis" OR TITLE:"systematic review" OR TITLE:"network meta") AND '
             '(MESH:"Cardiovascular Diseases" OR MESH:"Heart Diseases" OR MESH:"Hypertension" OR MESH:"Vascular Diseases" OR '
             'MESH:"Myocardial Infarction" OR MESH:"Heart Failure" OR MESH:"Atrial Fibrillation") AND PUB_YEAR:[2008 TO 2026] AND '
             'SRC:MED NOT TITLE:protocol NOT TITLE:"diagnostic accuracy" NOT TITLE:prognostic')
    raw = ROOT / "data/raw/pmc"
    raw.mkdir(parents=True, exist_ok=True)
    cands, cur = [], "*"
    while len(cands) < a.max:
        r = get(EP + "search", dict(query=Q, format="json", pageSize=100, resultType="core", cursorMark=cur))
        if r is None:
            break
        j = r.json()
        res = j["resultList"]["result"]
        if not res:
            break
        cands += res
        nxt = j.get("nextCursorMark")
        if not nxt or nxt == cur:
            break
        cur = nxt
    print("search hits fetched:", len(cands), flush=True)
    keep = [c for c in cands if c.get("pmcid") and c.get("pmid") and CARDIO.search(c["title"]) and not BAD.search(c["title"])]
    print("after cardio-title filter:", len(keep), flush=True)
    out = []
    for i, c in enumerate(keep, 1):
        f = raw / f"{c['pmcid']}.xml"
        if f.exists():
            xml = f.read_text(encoding="utf-8")
        else:
            r = get(EP + f"{c['pmcid']}/fullTextXML")
            xml = r.text if r is not None else ""
            if len(xml) > 200:          # never cache a failed/empty fetch (it would be skipped forever)
                f.write_text(xml, encoding="utf-8")
            time.sleep(0.2)
        ex = extract_included(xml)
        if len(ex["pmids"]) >= 5:
            mesh = [m["descriptorName"] for m in c.get("meshHeadingList", {}).get("meshHeading", [])]
            out.append(dict(review_id=c["pmcid"], review_pmid=c["pmid"], review_title=c["title"], review_abstract=c.get("abstractText", ""),
                            review_mesh=mesh, review_year=c.get("pubYear", ""), pmids=ex["pmids"], basis=ex["basis"], n_refs=ex["n_refs"]))
        if i % 50 == 0:
            print(f"[{i}/{len(keep)}] kept={len(out)}", flush=True)
    (ROOT / "data/processed" / a.out).write_text(json.dumps(out), encoding="utf-8")
    from collections import Counter
    print("DONE kept", len(out), Counter(o["basis"] for o in out))


if __name__ == "__main__":
    main()
