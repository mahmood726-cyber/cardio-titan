"""Offline corpus building against the locally stored PubMed universe (no API calls)."""
import random
import re
from collections import Counter, defaultdict

from .resolve import parse_label, choose, _norm, GENERIC_MESH

PUB_NOISE = GENERIC_MESH | {"bias", "systematic reviews as topic", "meta-analysis as topic", "cost-benefit analysis",
                            "quality of life", "risk factors", "prognosis", "recurrence", "incidence", "mortality",
                            "morbidity", "treatment failure", "risk assessment", "drug therapy", "secondary prevention",
                            "primary prevention", "prospective studies", "retrospective studies", "placebos"}


def build_index(records):
    by_author_year = defaultdict(list)
    by_year = defaultdict(list)
    for r in records:
        try:
            y = int(r.get("year") or 0)
        except ValueError:
            y = 0
        by_year[y].append(r)
        for a in r.get("authors", [])[:3]:
            by_author_year[(_norm(a[0]).split()[-1] if a[0] else "", y)].append(r)
    return dict(aa=by_author_year, yr=by_year)


def candidates_for(lab, idx):
    if lab is None:
        return []
    y = lab["year"]
    out, seen = [], set()
    if lab["kind"] == "surname":
        sur = lab["name"].split()[-1]
        for dy in (-1, 0, 1):
            for r in idx["aa"].get((sur, y + dy), []):
                if r["pmid"] not in seen:
                    seen.add(r["pmid"]); out.append(r)
    else:
        key = re.sub(r"[^a-z0-9]+", " ", lab["name"]).strip()
        pat = re.compile(r"\b" + re.escape(key) + r"\b")
        for dy in (-1, 0, 1):
            for r in idx["yr"].get(y + dy, []):
                t = re.sub(r"[^a-z0-9]+", " ", _norm(r.get("title", "") + " " + r.get("abstract", "")))
                if pat.search(t) and r["pmid"] not in seen:
                    seen.add(r["pmid"]); out.append(r)
    return out


def topical_terms(pos_recs, review_mesh):
    cnt = Counter()
    for r in pos_recs:
        for m in {x.lower() for x in r.get("mesh", [])} - PUB_NOISE:
            cnt[m] += 1
    n = max(1, len(pos_recs))
    terms = [m for m, c in cnt.most_common(8) if c / n >= 0.4][:2]
    if len(terms) < 2:
        extra = [m.lower() for m in review_mesh if m.lower() not in PUB_NOISE and m.lower() not in terms]
        terms = (terms + extra)[:2]
    return terms


def topical_pool(records, terms, max_year, exclude, cap, seed=0):
    """Universe records carrying ALL topical MeSH terms, published <= max_year, not in `exclude`; sampled to cap."""
    if not terms:
        return []
    want = {t.lower() for t in terms}
    pool = []
    for r in records:
        if r["pmid"] in exclude:
            continue
        try:
            y = int(r.get("year") or 0)
        except ValueError:
            y = 0
        if y == 0 or y > max_year:
            continue
        if want <= {m.lower() for m in r.get("mesh", [])}:
            pool.append(r)
    rng = random.Random(seed)
    if len(pool) > cap:
        pool = rng.sample(pool, cap)
    return pool


def label_review(rev, idx, records, cap=1500, seed=0):
    stat = Counter()
    positives, uncertain, scores = {}, set(), {}
    for s in rev["studies"]:
        lab = parse_label(s["label"]) or (parse_label(f'{s["label"]} {s["year"]}') if s.get("year") else None)
        res = choose(lab, candidates_for(lab, idx), rev["review_mesh"]) if lab else dict(pmid=None, status="unparsed", uncertain=[])
        stat[res["status"]] += 1
        uncertain.update(res["uncertain"])
        if res["pmid"]:
            positives[res["pmid"]] = s["label"]
            scores[res["pmid"]] = res["score"]
    byid = {r["pmid"]: r for r in records}
    pos_recs = [byid[p] for p in positives if p in byid]
    if not positives:
        return dict(positives=[], uncertain=sorted(uncertain), negatives=[], terms=[], stats=dict(stat), scores={})
    ry = int(rev["review_year"]) if str(rev["review_year"]).isdigit() else 2026
    terms = topical_terms(pos_recs, rev["review_mesh"])
    pool = topical_pool(records, terms, ry, exclude=set(positives) | uncertain, cap=cap, seed=seed)
    return dict(positives=list(positives), uncertain=sorted(uncertain - set(positives)), negatives=pool, terms=terms, stats=dict(stat), scores=scores)


def label_review_pmids(rev, records, cap=1500, seed=0):
    """Reviews whose included trials are given directly as PMIDs (PMC-mined). Positives must exist in the universe."""
    byid = {r["pmid"]: r for r in records}
    positives = [p for p in dict.fromkeys(rev["pmids"]) if p in byid]
    stat = dict(listed=len(rev["pmids"]), resolved=len(positives), not_in_universe=len(rev["pmids"]) - len(positives))
    if not positives:
        return dict(positives=[], uncertain=[], negatives=[], terms=[], stats=stat)
    ry = int(rev["review_year"]) if str(rev["review_year"]).isdigit() else 2026
    terms = topical_terms([byid[p] for p in positives], rev["review_mesh"])
    pool = topical_pool(records, terms, ry, exclude=set(positives), cap=cap, seed=seed)
    return dict(positives=positives, uncertain=[], negatives=pool, terms=terms, stats=stat)


def cluster_reviews(positives_by_review, min_shared=3, frac=0.3):
    """Union reviews sharing >= max(min_shared, frac*min(size)) positives; returns {review_id: cluster_key}.
    The cluster key (smallest member id) is what the pre-registered split hash is applied to."""
    ids = sorted(positives_by_review)
    parent = {i: i for i in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            A, B = positives_by_review[ids[a]], positives_by_review[ids[b]]
            sh = len(A & B)
            if sh >= max(min_shared, frac * min(len(A), len(B))):
                parent[find(ids[b])] = find(ids[a])
    groups = defaultdict(list)
    for i in ids:
        groups[find(i)].append(i)
    return {i: min(groups[find(i)]) for i in ids}
