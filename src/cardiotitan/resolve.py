"""Resolve Cochrane study labels ("Author 2001", "HYVET 2008") to PMIDs, fail-closed.

Rules: never guess. Ambiguous candidates are returned as `uncertain` so the caller can
exclude them from the negative pool (they may be true positives).
"""
import re
import unicodedata

THRESHOLD = 5.0
MARGIN = 1.5
GENERIC_MESH = {
    "humans", "male", "female", "adult", "aged", "middle aged", "adolescent", "child", "infant",
    "randomized controlled trials as topic", "treatment outcome", "animals", "young adult",
    "follow-up studies", "double-blind method", "time factors", "aged, 80 and over",
}


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower().replace("'", "").strip())


_LABEL = re.compile(r"^(?P<name>.+?)\s+(?P<year>(?:19|20)\d{2})\s*[a-z]?\s*(?:\(.*\))?$", re.I)


def parse_label(label):
    if not isinstance(label, str) or not label.strip():
        return None
    m = _LABEL.match(label.strip())
    if not m:
        return None
    raw = m.group("name").strip()
    year = int(m.group("year"))
    name = _norm(raw)
    if not name:
        return None
    letters = re.sub(r"[^A-Za-z]", "", raw)
    is_acr = bool(letters) and (
        (raw.upper() == raw and len(letters) >= 2)
        or "-" in raw and raw.split("-")[0].isupper()
        or any(ch.isdigit() for ch in raw)
    )
    return dict(kind="acronym" if is_acr else "surname", name=name, year=year, raw=raw)


def _mesh_overlap(rec, review_mesh):
    a = {_norm(x) for x in rec.get("mesh", [])} - GENERIC_MESH
    b = {_norm(x) for x in review_mesh} - GENERIC_MESH
    return len(a & b)


def score_candidate(lab, rec, review_mesh):
    s = 0.0
    try:
        y = int(rec.get("year") or 0)
    except ValueError:
        y = 0
    dy = abs(y - lab["year"]) if y else 99
    s += {0: 2.0, 1: 1.0}.get(dy, 0.0) if dy <= 1 else (-1.0 if dy == 2 else -6.0)
    authors = [_norm(a[0]) for a in rec.get("authors", [])]
    if lab["kind"] == "surname":
        n = lab["name"]
        if authors and (authors[0] == n or authors[0].endswith(" " + n.split()[-1]) and n.split()[-1] == authors[0].split()[-1]):
            s += 3.0
        elif n in authors or any(a.split()[-1:] == n.split()[-1:] for a in authors):
            s += 1.5
        else:
            s -= 2.0
    else:
        text = _norm(rec.get("title", "") + " " + rec.get("abstract", ""))
        key = re.sub(r"[^a-z0-9]+", " ", lab["name"]).strip()
        ttext = re.sub(r"[^a-z0-9]+", " ", text)
        s += 3.0 if re.search(r"\b" + re.escape(key) + r"\b", ttext) else -5.0
    pts = {p.lower() for p in rec.get("ptypes", [])}
    if "randomized controlled trial" in pts:
        s += 1.5
    elif "clinical trial" in pts or "controlled clinical trial" in pts:
        s += 1.0
    elif re.search(r"random", rec.get("title", ""), re.I):
        s += 0.5
    s += min(3, _mesh_overlap(rec, review_mesh)) * 1.0
    return s


def choose(lab, recs, review_mesh):
    if lab is None or not recs:
        return dict(pmid=None, status="unresolved", score=None, uncertain=[])
    sc = sorted(((score_candidate(lab, r, review_mesh), r["pmid"]) for r in recs), reverse=True)
    best, second = sc[0], (sc[1] if len(sc) > 1 else (-99.0, None))
    if best[0] < THRESHOLD:
        return dict(pmid=None, status="unresolved", score=best[0], uncertain=[])
    if best[0] - second[0] < MARGIN:
        unc = [p for s, p in sc if best[0] - s < MARGIN]
        return dict(pmid=None, status="ambiguous", score=best[0], uncertain=unc)
    return dict(pmid=best[1], status="resolved", score=best[0],
                uncertain=[p for s, p in sc[1:] if s >= THRESHOLD - 1.5])
