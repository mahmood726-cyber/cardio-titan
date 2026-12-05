"""Extract each review's own eligibility criteria (Methods) from Europe PMC OA full text. Usage: python scripts/45_review_eligibility.py --reviews data/processed/u_reviews.json --out FILE.json
Takes only eligibility/inclusion/selection text from Methods, never the results or the included-trial list."""
import argparse, json, re, urllib.request, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "cardio-titan-research/0.1"}), timeout=40) as r: return r.read().decode("utf-8", "replace")
    except Exception: return None
ap = argparse.ArgumentParser(); ap.add_argument("--reviews", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
out = {}
for r in json.load(open(a.reviews, encoding="utf-8")):
    t = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{r['review_id']}/fullTextXML")
    txt = ""
    if t:
        t = re.sub(r"<xref.*?</xref>", "", t, flags=re.S)
        body = t.split("<body", 1)[-1]
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
        m = re.search(r"methods?", plain, re.I)
        res = re.search(r"results?", plain[m.end():] if m else plain, re.I)
        meth = plain[m.end(): m.end() + res.start()] if m and res else plain[:15000]       # Methods section only, never Results
        spans = [x.start() for x in re.finditer(r"eligib|inclusion criteria|were included if|we included|studies were included|exclusion criteria", meth, re.I)]
        last = -10**9
        for sp in spans:
            if sp - last > 1200:
                txt += re.split(r"\sResults\s(?=[A-Z])", meth[max(0, sp - 150): sp + 1300])[0] + " ... "; last = sp
    out[r["review_id"]] = dict(title=r["review_title"], eligibility=txt.strip()[:6000])
    print(r["review_id"], len(txt))
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
