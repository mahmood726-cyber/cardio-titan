"""Phase 2b: extra cardiology 'reviews' from the user's curated rapidmeta / LivingMeta apps.
Positives = NCT IDs verified against the stored CT.gov universe (exists, cardiovascular, in scope).
Apps are clustered by trial overlap (Jaccard>=0.5) and split by cluster id so a trial never spans splits.
Output: data/processed/rm_reviews.json
"""
import glob, io, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.pico import in_scope_ctgov  # noqa: E402

import os
# directories holding rapidmeta / LivingMeta *.html apps, separated by os.pathsep (no default: fail closed)
SRC_DIRS = [d for d in os.environ.get("CARDIOTITAN_RAPIDMETA_DIRS", "").split(os.pathsep) if d]
NCT = re.compile(r"NCT\d{8}")


def block(s, start):
    """brace-match the object starting at s[start]=='{' (string-aware)."""
    depth, i, q = 0, start, None
    while i < len(s):
        c = s[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[start:i + 1]
        i += 1
    return ""


def parse_app(path):
    s = open(path, encoding="utf-8", errors="replace").read()
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    title = re.sub(r"\s+", " ", t.group(1)).strip() if t else Path(path).stem
    title = re.sub(r"(?i)^rapidmeta[^|]*\|\s*", "", title)
    title = re.sub(r"(?i)\s*(ultra-precision\s*)?v\d+(\.\d+)*\s*$", "", title).strip()
    trials = {}
    for m in re.finditer(r"realData\s*[:=]\s*\{", s):
        b = block(s, m.end() - 1)
        pos = [(x.start(), x.group(1)) for x in re.finditer(r"\b(NCT\d{8})\s*:\s*\{", b)]
        for k, (p, nct) in enumerate(pos):
            seg = b[p:(pos[k + 1][0] if k + 1 < len(pos) else len(b))]
            nm = re.search(r'name\s*:\s*"([^"]{1,80})"', seg)
            pm = re.search(r'pmid\s*:\s*"?(\d{4,9})"?', seg)
            yr = re.search(r"year\s*:\s*(\d{4})", seg)
            trials.setdefault(nct, dict(nct=nct, name=nm.group(1) if nm else None,
                                        pmid=pm.group(1) if pm else None, year=int(yr.group(1)) if yr else None))
    return title, trials


def main():
    if not SRC_DIRS:
        sys.exit("Set CARDIOTITAN_RAPIDMETA_DIRS (os.pathsep-separated app directories)")
    uni = {}
    for l in open(ROOT / "data/raw/ctgov_cardio.jsonl", encoding="utf-8"):
        r = json.loads(l)
        uni[r["nct_id"]] = r
    assert len(uni) > 30000, "CT.gov universe missing/incomplete"
    apps = []
    for d in SRC_DIRS:
        for f in sorted(glob.glob(str(Path(d) / "*.html"))):
            stem = Path(f).stem
            if "_AUTO" in stem.upper() and d.endswith("finerenone"):
                continue  # AUTO tier: truncated candidate lists (see memory) -> excluded
            try:
                title, tr = parse_app(f)
            except Exception as e:
                print("PARSE-FAIL", stem, e); continue
            ver = {k: v for k, v in tr.items() if k in uni and in_scope_ctgov(uni[k])}
            if len(tr) >= 5 and len(ver) >= 5 and len(ver) / len(tr) >= 0.8:
                apps.append(dict(app_id="RM_" + stem, title=title, src=Path(d).name, n_parsed=len(tr), n_verified=len(ver),
                                 trials=list(ver.values())))
    # cluster by overlap
    parent = list(range(len(apps)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    sets = [{t["nct"] for t in a["trials"]} for a in apps]
    for i in range(len(apps)):
        for j in range(i + 1, len(apps)):
            u = len(sets[i] | sets[j])
            if u and len(sets[i] & sets[j]) / u >= 0.5:
                parent[find(j)] = find(i)
    for i, a in enumerate(apps):
        a["cluster_id"] = "RMC_" + apps[find(i)]["app_id"]
    (ROOT / "data/processed").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/processed/rm_reviews.json").write_text(json.dumps(apps), encoding="utf-8")
    cl = {a["cluster_id"] for a in apps}
    print(f"apps kept={len(apps)} clusters={len(cl)} verified-trials(unique)={len(set().union(*sets)) if sets else 0}")
    for a in apps[:15]:
        print(" ", a["app_id"][:40].ljust(40), a["n_verified"], "/", a["n_parsed"], a["title"][:60])


if __name__ == "__main__":
    main()
