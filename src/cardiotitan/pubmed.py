"""Minimal, cached, fail-closed PubMed E-utilities client (PubMed/MEDLINE is an allowed source).

- No personal identifiers are sent (tool name only).
- Retries with bounded backoff; an HTML/error payload is never treated as data.
- All parsed records cached in sqlite so reruns are free and resumable.
"""
import json
import re
import sqlite3
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

CACHE_FILE = "pubmed_cache_v2.sqlite"  # v2: identifier-parse fix (v1 DOIs/NCTs could come from reference lists)
EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TOOL = "cardiotitan-research"
MIN_INTERVAL = 0.36  # <3 req/s without API key
_last = [0.0]


class PubMedError(RuntimeError):
    pass


def _get(path, params=None, data=None, tries=6):
    params = dict(params or {})
    params["tool"] = TOOL
    for k in range(tries):
        dt = time.time() - _last[0]
        if dt < MIN_INTERVAL:
            time.sleep(MIN_INTERVAL - dt)
        _last[0] = time.time()
        try:
            if data is None:
                r = requests.get(EU + path, params=params, timeout=60)
            else:
                r = requests.post(EU + path, params=params, data=data, timeout=120)
            if r.status_code in (429, 500, 502, 503, 504):
                raise PubMedError(f"HTTP {r.status_code}")
            r.raise_for_status()
            txt = r.text
            head = txt[:200].lower()
            if "<html" in head or "<!doctype html" in head:
                raise PubMedError("HTML payload instead of data")
            return txt
        except (requests.RequestException, PubMedError) as e:
            if k == tries - 1:
                raise PubMedError(f"{path} failed after {tries} tries: {e}")
            time.sleep(min(2 ** k, 30))


def esearch(term, retmax=100000, mindate=None, maxdate=None, retstart=0):
    p = {"db": "pubmed", "term": term, "retmax": retmax, "retstart": retstart, "retmode": "json"}
    if mindate or maxdate:
        p.update(datetype="pdat", mindate=mindate or "1900", maxdate=maxdate or "3000")
    j = json.loads(_get("esearch.fcgi", p))
    if "esearchresult" not in j or "error" in j["esearchresult"]:
        raise PubMedError(f"esearch error for {term!r}: {str(j)[:200]}")
    r = j["esearchresult"]
    return [str(x) for x in r["idlist"]], int(r["count"])


def esearch_all(term, mindate=None, maxdate=None, cap=20000):
    """Page through results (esearch hard cap 10k per call)."""
    out, start = [], 0
    while True:
        ids, count = esearch(term, retmax=min(9999, cap - len(out)), mindate=mindate, maxdate=maxdate, retstart=start)
        out += ids
        start += len(ids)
        if not ids or len(out) >= min(count, cap):
            return out, count


def _text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def parse_articles(xml_text):
    root = ET.fromstring(xml_text)
    recs = []
    for art in root.iter("PubmedArticle"):
        mc = art.find("MedlineCitation")
        pmid = _text(mc.find("PMID"))
        a = mc.find("Article")
        title = _text(a.find("ArticleTitle"))
        parts = []
        ab = a.find("Abstract")
        if ab is not None:
            for t in ab.findall("AbstractText"):
                lab = t.get("Label")
                txt = _text(t)
                parts.append(f"{lab}: {txt}" if lab else txt)
        authors = []
        for au in a.iter("Author"):
            ln, ini = _text(au.find("LastName")), _text(au.find("Initials"))
            if ln:
                authors.append((ln, ini))
        year = ""
        for path in ("Journal/JournalIssue/PubDate/Year", "ArticleDate/Year"):
            y = a.find(path)
            if y is not None and y.text:
                year = y.text
                break
        if not year:
            md = _text(a.find("Journal/JournalIssue/PubDate/MedlineDate"))
            m = re.search(r"(19|20)\d{2}", md)
            year = m.group(0) if m else ""
        mesh = [_text(d) for d in mc.iter("DescriptorName")]
        ptypes = [_text(p) for p in a.iter("PublicationType")]
        ids = {}
        for ai in art.findall("PubmedData/ArticleIdList/ArticleId"):  # article's own ids only (NOT ReferenceList)
            ids[ai.get("IdType")] = _text(ai)
        own = ET.tostring(mc, encoding="unicode")  # MedlineCitation only: abstract, databank, secondary ids
        nct = sorted({m.group(0) for m in re.finditer(r"NCT\d{8}", own)})
        isrctn = sorted({m.group(0) for m in re.finditer(r"ISRCTN\d{8}", own)})
        recs.append(dict(
            pmid=pmid, title=title, abstract="\n".join(parts), authors=authors, year=year,
            journal=_text(a.find("Journal/Title")), mesh=mesh, ptypes=ptypes,
            doi=ids.get("doi", ""), nct=nct, isrctn=isrctn,
        ))
    return recs


class Cache:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.execute("create table if not exists rec(pmid text primary key, js text)")
        self.db.execute("create table if not exists q(term text primary key, js text)")
        self.db.commit()

    def get_many(self, pmids):
        out = {}
        for i in range(0, len(pmids), 500):
            ch = pmids[i:i + 500]
            q = ",".join("?" * len(ch))
            for p, js in self.db.execute(f"select pmid,js from rec where pmid in ({q})", ch):
                out[p] = json.loads(js)
        return out

    def put(self, recs):
        self.db.executemany("insert or replace into rec values(?,?)", [(r["pmid"], json.dumps(r)) for r in recs])
        self.db.commit()

    def get_q(self, key):
        r = self.db.execute("select js from q where term=?", (key,)).fetchone()
        return json.loads(r[0]) if r else None

    def put_q(self, key, val):
        self.db.execute("insert or replace into q values(?,?)", (key, json.dumps(val)))
        self.db.commit()


def fetch_records(pmids, cache):
    """Return {pmid: record}; missing pmids (not returned by NCBI) are simply absent."""
    pmids = [str(p) for p in pmids]
    have = cache.get_many(pmids)
    need = [p for p in pmids if p not in have]
    for i in range(0, len(need), 200):
        ch = need[i:i + 200]
        xml_text = _get("efetch.fcgi", {"db": "pubmed", "retmode": "xml"}, data={"id": ",".join(ch)})
        recs = parse_articles(xml_text)
        cache.put(recs)
        for r in recs:
            have[r["pmid"]] = r
    return {p: have[p] for p in pmids if p in have}


def cached_search(term, cache, mindate=None, maxdate=None, cap=20000):
    key = f"{term}|{mindate}|{maxdate}|{cap}"
    v = cache.get_q(key)
    if v is None:
        ids, count = esearch_all(term, mindate, maxdate, cap)
        v = {"ids": ids, "count": count}
        cache.put_q(key, v)
    return v
