"""Store the PubMed/MEDLINE cardiology-RCT universe locally. Year-sliced esearch (<10k/slice) then efetch into
the shared sqlite cache; writes data/processed/pubmed_universe_ids.json. Run AFTER other NCBI jobs finish
(shared 3 req/s limit). Resumable (cache).  Usage: python scripts/04b_build_pubmed_universe.py [--from 1946] [--to 2026]
"""
import argparse, io, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402

TERM = ('("Cardiovascular Diseases"[MeSH Terms] OR "Cardiovascular Agents"[MeSH Terms] OR "Cardiovascular Procedures"[MeSH Terms] '
        'OR "Heart"[MeSH Terms]) AND ("randomized controlled trial"[pt] OR "controlled clinical trial"[pt])')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="y0", type=int, default=1946)
    ap.add_argument("--to", dest="y1", type=int, default=2026)
    a = ap.parse_args()
    cache = pubmed.Cache(ROOT / "data" / "raw" / "pubmed_cache.sqlite")
    ids, per_year = [], {}
    for y in range(a.y0, a.y1 + 1):
        v = pubmed.cached_search(TERM, cache, mindate=str(y), maxdate=str(y), cap=9999)
        assert v["count"] <= 9999, f"year {y} has {v['count']} > 9999: slice finer"
        per_year[y] = v["count"]
        ids += v["ids"]
        print(f"{y}: {v['count']}", flush=True)
    ids = sorted(set(ids))
    print("universe pmids:", len(ids), flush=True)
    for i in range(0, len(ids), 2000):
        pubmed.fetch_records(ids[i:i + 2000], cache)
        print(f"fetched {min(i + 2000, len(ids))}/{len(ids)}", flush=True)
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "processed" / "pubmed_universe_ids.json").write_text(json.dumps(ids), encoding="utf-8")
    (ROOT / "data" / "processed" / "pubmed_universe_per_year.json").write_text(json.dumps(per_year), encoding="utf-8")
    print("DONE", len(ids))


if __name__ == "__main__":
    main()
