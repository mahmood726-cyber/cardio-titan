"""Targeted mining of recent open-access cardiology meta-analyses on named topics (Europe PMC -> PMC full text).
Keeps reviews with >= 5 table-verified (extract_strict) PubMed-tagged trials; has_query marks an extractable printed PubMed strategy. Output: data/processed/pmc_reviews_topics.json
(same record shape as pmc_reviews.json; script 29 reads it). Usage: python scripts/33_mine_topic_metas.py [--per-topic 40] [--from-year 2020]"""
import argparse, io, json, sys, time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.pmc import extract_strict  # noqa: E402
from cardiotitan.searchstr import extract_pubmed_query  # noqa: E402

EP = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
TOPICS = {
    "sglt2_hf": '(TITLE:"SGLT2" OR TITLE:"sodium-glucose" OR TITLE:gliflozin OR TITLE:dapagliflozin OR TITLE:empagliflozin) AND (TITLE:"heart failure" OR TITLE:"cardiovascular" OR TITLE:cardiac)',
    "pcsk9_lipid": '(TITLE:PCSK9 OR TITLE:evolocumab OR TITLE:alirocumab OR TITLE:inclisiran OR TITLE:bempedoic OR TITLE:"LDL")',
    "colchicine": '(TITLE:colchicine)',
    "tavi": '(TITLE:TAVI OR TITLE:TAVR OR TITLE:"transcatheter aortic")',
}


BROAD = {
    "hf": '(TITLE:"heart failure")', "af": '(TITLE:"atrial fibrillation")', "htn": '(TITLE:hypertension OR TITLE:"blood pressure")',
    "acs_mi": '(TITLE:"myocardial infarction" OR TITLE:"acute coronary syndrome")', "pci": '(TITLE:"percutaneous coronary" OR TITLE:stent OR TITLE:PCI)',
    "cabg_surg": '(TITLE:"cardiac surgery" OR TITLE:CABG OR TITLE:"coronary artery bypass")', "anticoag": '(TITLE:anticoagulant OR TITLE:DOAC OR TITLE:apixaban OR TITLE:rivaroxaban OR TITLE:antiplatelet)',
    "lipid": '(TITLE:statin OR TITLE:ezetimibe OR TITLE:cholesterol)', "dm_cv": '(TITLE:"cardiovascular outcomes" OR TITLE:"cardiovascular events")',
    "ablation_dev": '(TITLE:ablation OR TITLE:defibrillator OR TITLE:"cardiac resynchronization" OR TITLE:pacing)', "cardiomyopathy_ph": '(TITLE:cardiomyopathy OR TITLE:"pulmonary hypertension" OR TITLE:"cardiac arrest")',
}


DRUGS = {   # first marketed 2011 or later (pre-registration K, amendment 1); queried by TITLE only
    "doac": '(TITLE:apixaban OR TITLE:rivaroxaban OR TITLE:edoxaban OR TITLE:dabigatran OR TITLE:DOAC OR TITLE:NOAC OR TITLE:"direct oral anticoagulant")',
    "antiplatelet_new": '(TITLE:ticagrelor OR TITLE:cangrelor OR TITLE:vorapaxar)',
    "hf_drugs": '(TITLE:sacubitril OR TITLE:ARNI OR TITLE:vericiguat OR TITLE:omecamtiv OR TITLE:mavacamten OR TITLE:finerenone)',
    "sglt2": '(TITLE:SGLT2 OR TITLE:"SGLT-2" OR TITLE:gliflozin OR TITLE:dapagliflozin OR TITLE:empagliflozin OR TITLE:canagliflozin OR TITLE:sotagliflozin)',
    "glp1": '(TITLE:semaglutide OR TITLE:dulaglutide OR TITLE:tirzepatide OR TITLE:"GLP-1")',
    "lipid_new": '(TITLE:evolocumab OR TITLE:alirocumab OR TITLE:inclisiran OR TITLE:"bempedoic" OR TITLE:PCSK9 OR TITLE:"icosapent")',
    "other_new": '(TITLE:tafamidis OR TITLE:patiromer OR TITLE:"zirconium" OR TITLE:macitentan OR TITLE:riociguat OR TITLE:selexipag OR TITLE:sotatercept OR TITLE:andexanet OR TITLE:idarucizumab)',
}

DRUGS2 = {   # second drug list (fresh-validation mining, pre-registration U); first marketed / first RCT evidence 2011 or later; TITLE only
    "factor_xi": '(TITLE:abelacimab OR TITLE:asundexian OR TITLE:milvexian OR TITLE:"factor XI")',
    "lpa_lipid2": '(TITLE:pelacarsen OR TITLE:olpasiran OR TITLE:obicetrapib OR TITLE:evinacumab OR TITLE:lomitapide OR TITLE:"lipoprotein(a)")',
    "hf_new2": '(TITLE:aficamten OR TITLE:acoramidis OR TITLE:vutrisiran OR TITLE:patisiran OR TITLE:tolvaptan OR TITLE:"iron" AND TITLE:"heart failure")',
    "sglt2_ext": '(TITLE:ertugliflozin OR TITLE:"SGLT2" AND (TITLE:"myocardial infarction" OR TITLE:"kidney" OR TITLE:"atrial fibrillation" OR TITLE:"HFpEF"))',
    "glp1_ext": '(TITLE:semaglutide OR TITLE:liraglutide OR TITLE:exenatide OR TITLE:lixisenatide OR TITLE:albiglutide OR TITLE:tirzepatide)',
    "antiplatelet2": '(TITLE:prasugrel OR TITLE:ticagrelor OR TITLE:"P2Y12" OR TITLE:"dual antiplatelet" OR TITLE:"de-escalation")',
    "anticoag2": '(TITLE:"low-dose rivaroxaban" OR TITLE:"left atrial appendage" OR TITLE:"atrial fibrillation" AND (TITLE:apixaban OR TITLE:edoxaban OR TITLE:rivaroxaban))',
    "ph_new2": '(TITLE:"pulmonary arterial hypertension" AND (TITLE:macitentan OR TITLE:selexipag OR TITLE:riociguat OR TITLE:sotatercept OR TITLE:treprostinil))',
    "bp_new2": '(TITLE:aprocitentan OR TITLE:baxdrostat OR TITLE:zilebesiran OR TITLE:"renal denervation" OR TITLE:"polypill")',
    "mi_adj2": '(TITLE:"beta-blocker" AND TITLE:"myocardial infarction" OR TITLE:colchicine OR TITLE:"influenza vaccine")',
}

DRUGS3 = {   # third list (pre-registration AA): interventional procedures and devices, plus HCM drugs; TITLE only
    "dcb": '(TITLE:"drug-coated balloon" OR TITLE:"drug-eluting balloon" OR TITLE:"paclitaxel-coated" OR TITLE:"sirolimus-coated")',
    "tavi": '(TITLE:TAVI OR TITLE:TAVR OR TITLE:"transcatheter aortic")',
    "imaging_pci": '(TITLE:IVUS OR TITLE:"intravascular ultrasound" OR TITLE:"optical coherence tomography" OR TITLE:"fractional flow reserve" OR TITLE:"imaging-guided" OR TITLE:"physiology-guided")',
    "revasc": '(TITLE:"complete revascularization" OR TITLE:"complete revascularisation" OR TITLE:"left main" OR TITLE:"bioresorbable" OR TITLE:"lithotripsy" OR TITLE:"chronic total occlusion")',
    "rhythm_device": '(TITLE:"catheter ablation" OR TITLE:"pulsed field" OR TITLE:cryoballoon OR TITLE:"conduction system pacing" OR TITLE:leadless)',
    "mitral": '(TITLE:MitraClip OR TITLE:"transcatheter edge-to-edge" OR TITLE:"transcatheter mitral" OR TITLE:"transcatheter tricuspid")',
    "hcm": '(TITLE:mavacamten OR TITLE:aficamten OR TITLE:"hypertrophic cardiomyopathy")',
}


def get(url, params=None, tries=3):
    for k in range(tries):
        try:
            r = requests.get(url, params=params, timeout=30)
            if r.status_code == 404:
                return None
            if r.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(r.status_code)
            r.raise_for_status()
            return r
        except Exception:
            if k == tries - 1:
                return None
            time.sleep(min(2 ** k, 20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-topic", type=int, default=40)
    ap.add_argument("--from-year", type=int, default=2020)
    ap.add_argument("--any-query", action="store_true", help="with --broad: keep reviews even without an extractable printed strategy; writes pmc_reviews_topics3.json")
    ap.add_argument("--drugs", action="store_true", help="drug-name topics (first marketed 2011+); keeps reviews without a printed strategy; writes pmc_reviews_topics3.json")
    ap.add_argument("--drugs2", action="store_true", help="second drug list DRUGS2; writes the file named by --out")
    ap.add_argument("--drugs3", action="store_true", help="third list DRUGS3 (interventional procedures/devices, HCM drugs); writes the file named by --out")
    ap.add_argument("--drugs4", action="store_true", help="DRUGS and DRUGS2 joined (pre-registration AB, deeper per-topic cap); writes the file named by --out")
    ap.add_argument("--out", default=None, help="output filename under data/processed (required with --drugs2/--drugs3/--drugs4; never overwrites an existing file)")
    ap.add_argument("--broad", action="store_true", help="broad cardiology topic list; keeps only reviews with an extractable printed PubMed strategy; writes pmc_reviews_topics2.json")
    a = ap.parse_args()
    raw = ROOT / "data/raw/pmc"; raw.mkdir(parents=True, exist_ok=True)
    out, seen = [], set()
    if a.drugs or a.drugs2 or a.drugs3 or a.drugs4:
        a.broad = a.any_query = True
    if a.drugs2 or a.drugs3 or a.drugs4:
        if not a.out or (ROOT / "data/processed" / a.out).exists():
            raise SystemExit("--drugs2 needs a new --out filename (refusing to overwrite)")
    topics = {**DRUGS, **DRUGS2} if a.drugs4 else DRUGS3 if a.drugs3 else DRUGS2 if a.drugs2 else (DRUGS if a.drugs else (BROAD if a.broad else TOPICS))
    for topic, q in topics.items():
        full = (f'(OPEN_ACCESS:y) AND (TITLE:"meta-analysis" OR TITLE:"systematic review" OR TITLE:"network meta") AND {q} '
                f'AND PUB_YEAR:[{a.from_year} TO 2026] AND SRC:MED NOT TITLE:protocol NOT TITLE:observational')
        r = get(EP + "search", dict(query=full, format="json", pageSize=a.per_topic, resultType="core"))
        res = r.json()["resultList"]["result"] if r is not None else []
        print(f"{topic}: {len(res)} candidates", flush=True)
        for c in res:
            rid = c.get("pmcid")
            if not rid or not c.get("pmid") or rid in seen:
                continue
            seen.add(rid)
            f = raw / f"{rid}.xml"
            if f.exists():
                xml = f.read_text(encoding="utf-8")
            else:
                rr = get(EP + f"{rid}/fullTextXML"); xml = rr.text if rr is not None else ""
                if len(xml) > 200:
                    f.write_text(xml, encoding="utf-8")
                time.sleep(0.2)
            if len(xml) < 200:
                continue
            ex = extract_strict(xml); qq = extract_pubmed_query(xml)
            ok = len(ex["pmids"]) >= 5 and (qq is not None or not a.broad or a.any_query)
            print(f"  {rid} {c.get('pubYear')} strict={len(ex['pmids'])} query={'yes' if qq else 'no'} {c['title'][:70]}")
            if ok:
                mesh = [m["descriptorName"] for m in c.get("meshHeadingList", {}).get("meshHeading", [])]
                out.append(dict(review_id=rid, review_pmid=c["pmid"], review_title=c["title"], review_abstract=c.get("abstractText", ""), review_mesh=mesh,
                                review_year=c.get("pubYear", ""), pmids=ex["pmids"], basis="table", n_refs=0, topic=topic, has_query=qq is not None))
    (ROOT / "data/processed" / (a.out if (a.drugs2 or a.drugs3 or a.drugs4) else ("pmc_reviews_topics3.json" if a.any_query else "pmc_reviews_topics2.json") if a.broad else "pmc_reviews_topics.json")).write_text(json.dumps(out), encoding="utf-8")
    print("kept", len(out), {t: sum(o["topic"] == t for o in out) for t in topics})


if __name__ == "__main__":
    main()
