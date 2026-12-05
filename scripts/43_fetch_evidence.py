"""Fetch extra evidence for pool records: Europe PMC core metadata (PMCID, OA flag, NCT links, abstract), CT.gov v2 registry record per NCT, and PMC open-access full text (Methods/eligibility excerpt) from Europe PMC.
No emails or keys are sent. Cached under --cache (json per id); resumable. Usage: python scripts/43_fetch_evidence.py --pools data/processed/pools_u.parquet --cache DIR [--limit N]"""
import argparse, json, re, time, sys, io
from pathlib import Path
import urllib.request, urllib.parse
import pandas as pd
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
UA = {"User-Agent": "cardio-titan-research/0.1"}
NCT = re.compile(r"NCT\d{8}")

def get(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1:
                return None
            time.sleep(2 * (i + 1))

def epmc(pmids, cache):
    todo = [p for p in pmids if not (cache / f"epmc_{p}.json").exists()]
    for i in range(0, len(todo), 25):
        ch = todo[i:i + 25]
        q = " OR ".join(f"EXT_ID:{p}" for p in ch)
        u = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({"query": f"({q}) AND SRC:MED", "resultType": "core", "format": "json", "pageSize": 100})
        t = get(u)
        if t is None:
            print("epmc batch failed", i); continue
        res = {r["id"]: r for r in json.loads(t).get("resultList", {}).get("result", [])}
        for p in ch:
            r = res.get(p, {})
            ncts = set(NCT.findall(json.dumps(r.get("dataBankList", {})) + " " + (r.get("abstractText") or "")))
            slim = dict(pmid=p, found=bool(r), pmcid=r.get("pmcid"), isOpenAccess=r.get("isOpenAccess"), inEPMC=r.get("inEPMC"), ncts=sorted(ncts), pubTypes=(r.get("pubTypeList") or {}).get("pubType"))
            (cache / f"epmc_{p}.json").write_text(json.dumps(slim), encoding="utf-8")
        time.sleep(0.4)

def ctgov(ncts, cache):
    for n in ncts:
        f = cache / f"ct_{n}.json"
        if f.exists(): continue
        t = get(f"https://clinicaltrials.gov/api/v2/studies/{n}")
        if t is None:
            f.write_text("{}", encoding="utf-8"); continue
        j = json.loads(t); p = j.get("protocolSection", {})
        slim = dict(nct=n, title=p.get("identificationModule", {}).get("officialTitle") or p.get("identificationModule", {}).get("briefTitle"),
                    summary=p.get("descriptionModule", {}).get("briefSummary"), conditions=p.get("conditionsModule", {}).get("conditions"),
                    design=p.get("designModule", {}).get("studyType"), allocation=p.get("designModule", {}).get("designInfo", {}).get("allocation"),
                    arms=[(a.get("label"), a.get("type"), a.get("description")) for a in p.get("armsInterventionsModule", {}).get("armGroups", [])],
                    interventions=[i.get("name") for i in p.get("armsInterventionsModule", {}).get("interventions", [])],
                    eligibility=(p.get("eligibilityModule", {}).get("eligibilityCriteria") or "")[:2500],
                    primary=[o.get("measure") for o in p.get("outcomesModule", {}).get("primaryOutcomes", [])])
        f.write_text(json.dumps(slim), encoding="utf-8"); time.sleep(0.3)

def fulltext(pmcids, cache):
    for c in pmcids:
        f = cache / f"ft_{c}.json"
        if f.exists(): continue
        t = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{c}/fullTextXML")
        if not t:
            f.write_text("{}", encoding="utf-8"); continue
        t = re.sub(r"<xref.*?</xref>", "", t, flags=re.S)
        secs = re.findall(r"<sec[^>]*>\s*<title>(.*?)</title>(.*?)</sec>", t, flags=re.S | re.I)
        keep = [(re.sub(r"<[^>]+>", "", a), re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", b))) for a, b in secs if re.search(r"method|participant|patient|eligib|design|population|study", a, re.I)]
        txt = " || ".join(f"{a}: {b[:1800]}" for a, b in keep[:3])
        f.write_text(json.dumps(dict(pmcid=c, methods=txt[:5000])), encoding="utf-8"); time.sleep(0.3)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--pools", required=True); ap.add_argument("--cache", required=True); ap.add_argument("--limit", type=int)
    a = ap.parse_args(); cache = Path(a.cache); cache.mkdir(parents=True, exist_ok=True)
    pm = sorted({str(x) for x in pd.read_parquet(a.pools).pmid})[:a.limit]
    epmc(pm, cache)
    E = [json.loads((cache / f"epmc_{p}.json").read_text(encoding="utf-8")) for p in pm if (cache / f"epmc_{p}.json").exists()]
    ctgov(sorted({n for e in E for n in e["ncts"]}), cache)
    fulltext(sorted({e["pmcid"] for e in E if e["pmcid"] and e["isOpenAccess"] == "Y"}), cache)
    print(dict(pmids=len(pm), epmc_found=sum(e["found"] for e in E), with_pmcid=sum(bool(e["pmcid"]) for e in E), oa=sum(e["isOpenAccess"] == "Y" for e in E), with_nct=sum(bool(e["ncts"]) for e in E)))
