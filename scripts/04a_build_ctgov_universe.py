"""Store the ClinicalTrials.gov cardiology randomized-interventional universe locally (an allowed source).
API v2, paged. Keeps a record only if its condition-browse ancestors include Heart/Vascular/Cardiovascular Diseases.
Output: data/raw/ctgov_cardio.jsonl  (+ data/processed/ctgov_summary.json)  Resumable: re-run overwrites cleanly.
"""
import io, json, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
API = "https://clinicaltrials.gov/api/v2/studies"
FIELDS = ("NCTId|BriefTitle|OfficialTitle|Acronym|BriefSummary|Condition|Keyword|InterventionName|InterventionType|"
          "DesignAllocation|DesignPrimaryPurpose|Phase|OverallStatus|StartDate|PrimaryCompletionDate|PrimaryOutcomeMeasure|"
          "ReferencePMID|ReferenceType|ConditionAncestorTerm|ConditionBrowseLeafName|EnrollmentCount|LeadSponsorName|HasResults")
ANCESTORS = {"heart diseases", "vascular diseases", "cardiovascular diseases"}


def get(params, tries=6):
    for k in range(tries):
        try:
            r = requests.get(API, params=params, timeout=90)
            if r.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
            if r.text.lstrip().lower().startswith("<!doctype html") or "<html" in r.text[:200].lower():
                raise RuntimeError("HTML payload")
            return r.json()
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(min(2 ** k, 30))


def flat(st):
    p = st.get("protocolSection", {})
    ident, desc = p.get("identificationModule", {}), p.get("descriptionModule", {})
    cond, des = p.get("conditionsModule", {}), p.get("designModule", {})
    arms, out = p.get("armsInterventionsModule", {}), p.get("outcomesModule", {})
    refs = p.get("referencesModule", {}).get("references", []) or []
    status = p.get("statusModule", {})
    anc = [a["term"].lower() if isinstance(a, dict) else a for a in (st.get("derivedSection", {}).get("conditionBrowseModule", {}).get("ancestors", []) or [])]
    leaves = [x.get("term") or x.get("name") or "" for x in (st.get("derivedSection", {}).get("conditionBrowseModule", {}).get("meshes", []) or [])]
    return dict(
        nct_id=ident.get("nctId"), title=ident.get("briefTitle", ""), official_title=ident.get("officialTitle", ""),
        acronym=ident.get("acronym", ""), summary=desc.get("briefSummary", ""), conditions=cond.get("conditions", []),
        keywords=cond.get("keywords", []), interventions=[i.get("name") for i in arms.get("interventions", []) or []],
        allocation=des.get("designInfo", {}).get("allocation"), purpose=des.get("designInfo", {}).get("primaryPurpose"),
        phases=des.get("phases", []), status=status.get("overallStatus"), start=status.get("startDateStruct", {}).get("date"),
        primary_outcomes=[o.get("measure") for o in out.get("primaryOutcomes", []) or []],
        pmids=[r["pmid"] for r in refs if r.get("pmid")], ancestors=anc, mesh_leaves=leaves,
        enrollment=p.get("designModule", {}).get("enrollmentInfo", {}).get("count"),
        has_results=bool(st.get("hasResults")),
        # PICO-bearing fields (P: eligibility; I/C: arm groups + interventions; O: primary+secondary outcomes)
        eligibility=p.get("eligibilityModule", {}).get("eligibilityCriteria", ""),
        sex=p.get("eligibilityModule", {}).get("sex"), min_age=p.get("eligibilityModule", {}).get("minimumAge"),
        max_age=p.get("eligibilityModule", {}).get("maximumAge"),
        arm_groups=[dict(label=g.get("label"), type=g.get("type"), description=g.get("description"),
                         interventions=g.get("interventionNames", [])) for g in arms.get("armGroups", []) or []],
        intervention_types=[i.get("type") for i in arms.get("interventions", []) or []],
        primary_outcome_detail=[dict(measure=o.get("measure"), time=o.get("timeFrame")) for o in out.get("primaryOutcomes", []) or []],
        secondary_outcomes=[o.get("measure") for o in out.get("secondaryOutcomes", []) or []],
        masking=des.get("designInfo", {}).get("maskingInfo", {}).get("masking"),
        model=des.get("designInfo", {}).get("interventionModel"),
        completion=status.get("primaryCompletionDateStruct", {}).get("date"),
        sponsor=p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name"),
    )


def main():
    q = {
        "query.cond": "Heart Diseases OR Vascular Diseases OR Cardiovascular Diseases",
        "filter.advanced": "AREA[DesignAllocation]RANDOMIZED AND AREA[StudyType]INTERVENTIONAL",
        "pageSize": 1000, "countTotal": "true", "format": "json",
    }
    out_path = ROOT / "data" / "raw" / "ctgov_cardio.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tok, n_seen, n_keep, total = None, 0, 0, None
    with open(out_path, "w", encoding="utf-8") as f:
        while True:
            p = dict(q)
            if tok:
                p["pageToken"] = tok
            j = get(p)
            total = j.get("totalCount", total)
            for st in j.get("studies", []):
                n_seen += 1
                r = flat(st)
                if not r["nct_id"]:
                    continue
                r["cardio_ancestor"] = bool(ANCESTORS & set(r["ancestors"]))
                f.write(json.dumps(r) + "\n"); n_keep += 1
            print(f"seen={n_seen}/{total}", flush=True)
            tok = j.get("nextPageToken")
            if not tok:
                break
    assert n_seen == total or total is None, f"incomplete download {n_seen}/{total}"
    rows = [json.loads(l) for l in open(out_path, encoding="utf-8")]
    summ = dict(total=total, stored=len(rows), with_cardio_ancestor=sum(r["cardio_ancestor"] for r in rows),
                with_pmid_ref=sum(1 for r in rows if r["pmids"]), with_results=sum(r["has_results"] for r in rows))
    (ROOT / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "processed" / "ctgov_summary.json").write_text(json.dumps(summ), encoding="utf-8")
    print("DONE", summ)


if __name__ == "__main__":
    main()
