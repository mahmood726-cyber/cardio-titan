"""Phase 1: inventory Pairwise70 reviews and fetch each review's own PubMed record
(title + abstract incl. 'Selection criteria' + MeSH). Output: data/processed/reviews_raw.json
Usage: python scripts/01_inventory.py [--limit N]
"""
import argparse, glob, json, sys, io
from pathlib import Path

import pandas as pd
import pyreadr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402

import os
_P70 = os.environ.get("CARDIOTITAN_P70_DATA")  # directory of Pairwise70 *.rda files (no default: fail closed)
P70 = Path(_P70) if _P70 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--p70", default=str(P70) if P70 else None, help="dir of Pairwise70 *.rda (or set CARDIOTITAN_P70_DATA)")
    a = ap.parse_args()
    if not a.p70:
        sys.exit("Set --p70 or CARDIOTITAN_P70_DATA to the Pairwise70 data directory")
    files = sorted(glob.glob(str(Path(a.p70) / "*.rda")))
    if a.limit:
        files = files[: a.limit]
    assert files, f"no .rda files in {a.p70}"
    cache = pubmed.Cache(ROOT / "data" / "raw" / "pubmed_cache.sqlite")
    out, noresolve = [], []
    for i, f in enumerate(files, 1):
        rid = Path(f).stem.replace("_data", "")
        df = list(pyreadr.read_r(f).values())[0]
        for c in ("Study", "Study.year", "review_doi", "Analysis.name"):
            assert c in df.columns, f"{rid}: missing column {c}"
        dois = df["review_doi"].dropna().unique().tolist()
        if len(dois) != 1:
            noresolve.append((rid, f"dois={dois}"))
            continue
        doi = dois[0]
        studies = (
            df[["Study", "Study.year"]].dropna(subset=["Study"]).drop_duplicates()
            .assign(year=lambda d: d["Study.year"])
        )
        yrs = pd.to_numeric(studies["year"], errors="coerce")
        slist = [{"label": str(lab), "year": None if y != y else int(y)} for lab, y in zip(studies["Study"], yrs)]
        v = pubmed.cached_search(f'"{doi}"[aid]', cache, cap=20)
        if len(v["ids"]) != 1:
            noresolve.append((rid, f"doi {doi} -> {len(v['ids'])} pmids"))
            continue
        rec = pubmed.fetch_records(v["ids"], cache).get(v["ids"][0])
        if not rec:
            noresolve.append((rid, "efetch empty"))
            continue
        out.append(dict(
            review_id=rid, doi=doi, review_pmid=rec["pmid"], review_title=rec["title"],
            review_abstract=rec["abstract"], review_mesh=rec["mesh"], review_year=rec["year"],
            analysis_names=sorted(set(df["Analysis.name"].dropna().astype(str)))[:30],
            studies=slist,
        ))
        if i % 25 == 0:
            print(f"[{i}/{len(files)}] ok={len(out)} unresolved={len(noresolve)}", flush=True)
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "processed" / "reviews_raw.json").write_text(json.dumps(out), encoding="utf-8")
    (ROOT / "data" / "processed" / "reviews_unresolved.json").write_text(json.dumps(noresolve), encoding="utf-8")
    print(f"DONE reviews={len(out)} unresolved={len(noresolve)}")
    assert len(out) > 0, "zero reviews resolved - blocker"


if __name__ == "__main__":
    main()
