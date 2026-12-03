"""Exploratory: structured-field routing on top of the two-reviewer scores (development pools; NOT a validation).
Pools: real-search + GLP-1 (outputs/dual_scores.pkl) and fresh topic pools (outputs/dual2_scores.pkl); each has A, B scores, label, route.
Schemes (human set; recall = positives kept; share = records a human reads per 100 at 2% prevalence + 0.2% audit; study-level share counts one read per NCT group):
 S0 both-low exclusion; S1 +publication-type/title auto-exclude; S2 +registry (linked NCT whose CT.gov allocation is NON-randomised/NA -> exclude);
 S3 = S2 + study-level collapse (records sharing an NCT: a human reads only the main report = earliest eligible RCT-typed non-secondary record).
Usage: python scripts/35_structured_eval.py"""
import io, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.structured import record_flags, registry_flags  # noqa: E402

CT_CACHE = ROOT / "data/raw/ctgov_info.json"


def fetch_ct(ncts):
    cache = json.loads(CT_CACHE.read_text(encoding="utf-8")) if CT_CACHE.exists() else {}
    todo = [n for n in ncts if n not in cache]
    for i in range(0, len(todo), 40):
        ch = todo[i:i + 40]
        r = requests.get("https://clinicaltrials.gov/api/v2/studies", params={"filter.ids": "|".join(ch), "pageSize": 100,
                         "fields": "NCTId|DesignAllocation|DesignPrimaryPurpose|EnrollmentCount|HasResults|ReferencePMID|ReferenceType|StudyType"}, timeout=90)
        r.raise_for_status()
        got = {}
        for s in r.json().get("studies", []):
            ps = s["protocolSection"]; n = ps["identificationModule"]["nctId"]
            got[n] = dict(allocation=ps.get("designModule", {}).get("designInfo", {}).get("allocation"), purpose=ps.get("designModule", {}).get("designInfo", {}).get("primaryPurpose"),
                          enroll=ps.get("designModule", {}).get("enrollmentInfo", {}).get("count"), has_results=s.get("hasResults"), stype=ps.get("designModule", {}).get("studyType"),
                          refs=[(x.get("pmid"), x.get("type")) for x in ps.get("referencesModule", {}).get("references", [])])
        for n in ch:
            cache[n] = got.get(n, {})                        # {} = fetched, not found
        time.sleep(0.3)
    CT_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    return cache


def share(pos, neg, p_keep, n_keep):
    return 100 * (0.02 * p_keep + 0.98 * n_keep + 0.002)


def main():
    D = pd.concat([pd.read_pickle(ROOT / "outputs/dual_scores.pkl").assign(pool="real+glp1"), pd.read_pickle(ROOT / "outputs/dual2_scores.pkl").assign(pool="topics")], ignore_index=True)
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    recs = pubmed.fetch_records(sorted(set(D.pmid)), cache)
    D["title"] = D.pmid.map(lambda p: recs.get(p, {}).get("title", "")); D["ptypes"] = D.pmid.map(lambda p: recs.get(p, {}).get("ptypes", []))
    D["year"] = D.pmid.map(lambda p: recs.get(p, {}).get("year", ""))
    D["nct"] = D.pmid.map(lambda p: (recs.get(p, {}).get("nct") or [None])[0])
    ncts = sorted({n for n in D.nct if n}); ct = fetch_ct(ncts)
    print(f"records {len(D)} (positives {int(D.label.sum())}); with NCT {int(D.nct.notna().sum())}; distinct NCT {len(ncts)}; found in CT.gov {sum(bool(ct[n]) for n in ncts)}")
    fl = D.apply(lambda r: record_flags(r.title, r.ptypes), axis=1, result_type="expand"); D = pd.concat([D, fl], axis=1)
    rf = D.nct.map(lambda n: registry_flags(ct.get(n) if n else None)); D["randomized"] = rf.map(lambda d: d["randomized"])
    keep0 = D.route != "exclude"
    keep1 = keep0 & ~(D.sec_title | D.non_trial_type)
    keep2 = keep1 & ~(D.randomized == False)                     # noqa: E712 (explicit False only; None = unknown stays)
    # study-level: main report per NCT group among kept records = earliest year RCT-typed non-secondary; others collapsed (not read)
    D["ranked"] = D.year.map(lambda y: int(y) if str(y).isdigit() else 9999)
    k = D[keep2].copy(); main = pd.Series(False, index=D.index)
    grp = k[k.nct.notna()].sort_values(["nct", "ranked"]).groupby("nct")
    first = grp.head(1).index; main.loc[first] = True; main.loc[k[k.nct.isna()].index] = True
    keep3 = keep2 & main
    rows = []
    for pool, g in list(D.groupby("pool")) + [("ALL", D)]:
        pos, neg = g[g.label == 1], g[g.label == 0]
        for name, kp in (("S0 both-low", keep0), ("S1 +pubtype/title", keep1), ("S2 +registry randomised", keep2), ("S3 +one report per NCT", keep3)):
            pk, nk = kp[pos.index].mean(), kp[neg.index].mean()
            miss = int((~kp[pos.index]).sum())
            rows.append(dict(pool=pool, scheme=name, missed=f"{miss}/{len(pos)}", recall=round(pk, 4), human_share_pct=round(share(pos, neg, pk, nk), 1)))
    print(pd.DataFrame(rows).to_string(index=False))
    print("\nregistry: positives with NCT", int(D[(D.label == 1)].nct.notna().sum()), "| randomized False among positives",
          int(((D.label == 1) & (D.randomized == False)).sum()), "| among negatives with NCT", int(((D.label == 0) & (D.randomized == False)).sum()), "of", int(((D.label == 0) & D.nct.notna()).sum()))
    m = D[(D.label == 1) & ~keep3]; print("\npositives lost by S3:"); print(m[["pool", "rid", "pmid", "A", "B", "route", "sec_title", "non_trial_type", "randomized", "nct", "title"]].to_string()[:2500])
    D.drop(columns=["ptypes"]).to_pickle(ROOT / "outputs/structured_eval.pkl")


if __name__ == "__main__":
    main()
