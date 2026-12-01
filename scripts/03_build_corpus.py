"""Phase 2+3: per-review positives (resolved PMIDs) and topical PubMed negatives.
Resumable: one JSON per review in data/processed/per_review/. Network results cached in sqlite.
Usage: python scripts/03_build_corpus.py [--cap 1500] [--limit N]
"""
import argparse, io, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.resolve import parse_label, choose, GENERIC_MESH  # noqa: E402

PUB_MESH_NOISE = GENERIC_MESH | {"bias", "systematic reviews as topic", "meta-analysis as topic", "cost-benefit analysis",
                                  "quality of life", "risk factors", "prognosis", "recurrence", "incidence", "mortality",
                                  "morbidity", "treatment failure", "risk assessment", "drug therapy", "secondary prevention",
                                  "primary prevention", "prospective studies", "retrospective studies", "placebos"}


def label_candidates(lab, cache):
    y = lab["year"]
    if lab["kind"] == "surname":
        sur = lab["name"].split()[-1]
        term = f'"{sur}"[1au]'
    else:
        term = f'"{lab["raw"]}"[tiab]'
    v = pubmed.cached_search(term, cache, mindate=str(y - 1), maxdate=str(y + 1), cap=60)
    return v["ids"]


def topical_query(pos_recs, review_mesh):
    cnt = Counter()
    for r in pos_recs:
        for m in {x.lower() for x in r["mesh"]} - PUB_MESH_NOISE:
            cnt[m] += 1
    n = max(1, len(pos_recs))
    terms = [m for m, c in cnt.most_common(8) if c / n >= 0.4][:2]
    if len(terms) < 2:
        extra = [m.lower() for m in review_mesh if m.lower() not in PUB_MESH_NOISE and m.lower() not in terms]
        terms = (terms + extra)[:2]
    return terms


def process(rev, cache, cap):
    labs = []
    for s in rev["studies"]:
        lab = parse_label(s["label"])
        if lab is None and s.get("year"):
            lab = parse_label(f'{s["label"]} {s["year"]}')
        labs.append((s["label"], lab))
    cand_by_label, all_ids = {}, set()
    for raw, lab in labs:
        if lab is None:
            cand_by_label[raw] = []
            continue
        ids = label_candidates(lab, cache)
        cand_by_label[raw] = ids
        all_ids.update(ids)
    recs = pubmed.fetch_records(sorted(all_ids), cache)
    positives, uncertain, stat = {}, set(), Counter()
    for raw, lab in labs:
        cands = [recs[p] for p in cand_by_label[raw] if p in recs]
        res = choose(lab, cands, rev["review_mesh"])
        stat[res["status"] if lab else "unparsed"] += 1
        uncertain.update(res["uncertain"])
        if res["pmid"]:
            positives[res["pmid"]] = raw
    pos_recs = [recs[p] for p in positives]
    terms = topical_query(pos_recs, rev["review_mesh"])
    pool_ids, pool_count, q = [], 0, None
    ry = int(rev["review_year"]) if str(rev["review_year"]).isdigit() else 2026
    if terms:
        q = " AND ".join(f'"{t}"[MeSH Terms]' for t in terms) + ' AND "randomized controlled trial"[pt]'
        v = pubmed.cached_search(q, cache, maxdate=str(ry), cap=cap)
        pool_ids, pool_count = v["ids"], v["count"]
    neg_ids = [p for p in pool_ids if p not in positives and p not in uncertain]
    neg_recs = pubmed.fetch_records(neg_ids, cache)
    retrieved = sum(1 for p in positives if p in set(pool_ids))
    return dict(
        review_id=rev["review_id"], n_studies=len(rev["studies"]), resolve_stats=dict(stat),
        positives=list(positives), uncertain=sorted(uncertain - set(positives)), query=q, query_terms=terms,
        pool_count=pool_count, pool_fetched=len(neg_ids), positives_retrieved_by_query=retrieved,
        negatives=list(neg_recs),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=1500)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    revs = {r["review_id"]: r for r in json.loads((ROOT / "data/processed/reviews_raw.json").read_text(encoding="utf-8"))}
    ids = json.loads((ROOT / "data/processed/review_ids.json").read_text(encoding="utf-8"))
    if a.limit:
        ids = ids[: a.limit]
    out_dir = ROOT / "data" / "processed" / "per_review"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache = pubmed.Cache(ROOT / "data" / "raw" / "pubmed_cache.sqlite")
    for i, rid in enumerate(ids, 1):
        f = out_dir / f"{rid}.json"
        if f.exists():
            continue
        try:
            res = process(revs[rid], cache, a.cap)
        except pubmed.PubMedError as e:
            print(f"[{i}/{len(ids)}] {rid} NETWORK-FAIL {e}", flush=True)
            continue
        f.write_text(json.dumps(res), encoding="utf-8")
        print(f"[{i}/{len(ids)}] {rid} stats={res['resolve_stats']} pos={len(res['positives'])} neg={res['pool_fetched']}/{res['pool_count']} q={res['query_terms']}", flush=True)


if __name__ == "__main__":
    main()
