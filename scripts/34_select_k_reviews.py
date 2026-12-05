"""Pre-registration K review selection (deterministic). Input data/processed/pmc_reviews_topics3.json (+ the review XML cache). Rules (docs/llm_dual4_preregistration.md + amendment 1):
>= 5 table-verified (amendment 2; was 8) trials that PubMed tags as trials and that were published 2016+; >= 60% of table-cited PMIDs are trials; title names a post-2010 drug/class (fixed regex);
title not observational/diagnostic/prognostic/screening/non-cardiology; never used in any earlier run; seeded random draw of 12 (seed 0). Writes data/processed/k_reviews.json.
Usage: python scripts/34_select_k_reviews.py [--n 12] [--seed 0]"""
import argparse, glob, io, json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402

TRIAL = {"Randomized Controlled Trial", "Controlled Clinical Trial", "Clinical Trial", "Pragmatic Clinical Trial", "Equivalence Trial"}
NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum", "Retraction of Publication",
               "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}
MIN_RECENT = 5
DRUG = re.compile(r"apixaban|rivaroxaban|edoxaban|dabigatran|\bDOACs?\b|\bNOACs?\b|direct oral anticoagulant|ticagrelor|cangrelor|vorapaxar|sacubitril|\bARNI\b|vericiguat|omecamtiv|"
                  r"mavacamten|dapagliflozin|empagliflozin|canagliflozin|ertugliflozin|sotagliflozin|SGLT-?2|gliflozin|finerenone|semaglutide|dulaglutide|tirzepatide|GLP-1|"
                  r"evolocumab|alirocumab|inclisiran|bempedoic|evinacumab|PCSK9|icosapent|tafamidis|patiromer|zirconium|macitentan|riociguat|selexipag|sotatercept|andexanet|idarucizumab", re.I)
DRUG_U = re.compile(r"P2Y12|dual antiplatelet|DAPT|ferric carboxymaltose|derisomaltose|intravenous iron|tolvaptan|treprostinil", re.I)   # pre-registration U, Amendment 1 (added before any fresh review was scored)
DRUG_AA = re.compile(r"drug-(coated|eluting) balloon|paclitaxel-coated|sirolimus-coated|\bTAVI\b|\bTAVR\b|transcatheter|\bIVUS\b|intravascular ultrasound|optical coherence|fractional flow reserve|imaging-guided|physiology-guided|complete revasculari|left main|bioresorbable|lithotripsy|chronic total occlusion|catheter ablation|pulsed field|cryoballoon|conduction system pacing|leadless|MitraClip|mavacamten|aficamten|hypertrophic cardiomyopathy", re.I)   # pre-registration AA (written before mining)
BAD = re.compile(r"observational|cohort|diagnostic|prognos|screening|prediction|machine learning|obesity|weight|body composition|gastrointestinal|tendon|venous|thromboembol|stroke|thrombolysis|cancer|tumou?r|oncolog|covid|pregnan|neonat|real-world|registry|case-control", re.I)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=12); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--in", dest="inp", default="pmc_reviews_topics3.json"); ap.add_argument("--out", default="k_reviews.json")
    ap.add_argument("--scored-only", action="store_true", help="pre-registration AA Amendment 1: 'used' means actually scored in an earlier run (pools_*.parquet, k/u_reviews.json, structured_eval2.pkl, adjudication keys), not merely listed by an earlier mining run")
    ap.add_argument("--aa", action="store_true", help="pre-registration AA: also accept titles matching DRUG_AA (interventional devices/procedures, HCM drugs)")
    ap.add_argument("--exclude-other-mined", action="store_true", help="pre-registration U: also treat every review in any OTHER data/processed/pmc_reviews*.json, k_reviews.json and outputs/structured_eval2.pkl as used")
    a = ap.parse_args()
    meta = json.loads((ROOT / "data/processed" / a.inp).read_text(encoding="utf-8"))
    used = set()
    if a.scored_only:
        for f in (ROOT / "data/processed").glob("pools_*.parquet"):
            used |= set(pd.read_parquet(f, columns=["review_id"]).review_id.astype(str))
        for n in ("k_reviews.json", "u_reviews.json"):
            fp = ROOT / "data/processed" / n
            if fp.exists():
                used |= {r["review_id"] for r in json.loads(fp.read_text(encoding="utf-8"))}
        used |= set(pd.read_pickle(ROOT / "outputs/structured_eval2.pkl").rid)
    if a.exclude_other_mined and not a.scored_only:
        for f in (ROOT / "data/processed").glob("pmc_reviews*.json"):
            if f.name != a.inp:
                used |= {r["review_id"] for r in json.loads(f.read_text(encoding="utf-8"))}
        used |= {r["review_id"] for r in json.loads((ROOT / "data/processed/k_reviews.json").read_text(encoding="utf-8"))}
        used |= set(pd.read_pickle(ROOT / "outputs/structured_eval2.pkl").rid)
    for f in glob.glob(str(ROOT / "outputs/**/key_DO_NOT_READ.csv"), recursive=True) + glob.glob(str(Path.home() / "AppData/Local/Temp/claude/*/*/scratchpad/*/key_DO_NOT_READ.csv")):
        try:
            used |= set(pd.read_csv(f).rid)
        except Exception:
            pass
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    allp = sorted({p for r in meta for p in r["pmids"]})
    recs = pubmed.fetch_records(allp, cache)
    elig, log = [], []
    for r in meta:
        t = r["review_title"]
        trials = [p for p in r["pmids"] if p in recs and (set(recs[p]["ptypes"]) & TRIAL) and not (set(recs[p]["ptypes"]) & NOT_PRIMARY)]
        recent = [p for p in trials if str(recs[p]["year"]).isdigit() and int(recs[p]["year"]) >= 2016]
        why = None
        if r["review_id"] in used: why = "used before"
        elif not (DRUG.search(t) or (a.exclude_other_mined and DRUG_U.search(t)) or (a.aa and DRUG_AA.search(t))): why = "title has no post-2010 drug"
        elif BAD.search(t): why = "title excluded"
        elif len(recent) < MIN_RECENT: why = f"only {len(recent)} recent trials (min {MIN_RECENT})"
        elif len(trials) / len(r["pmids"]) < 0.6: why = "<60% of cited PMIDs are trials"
        log.append((r["review_id"], why or "ELIGIBLE", t[:80]))
        if why is None:
            elig.append(r)
    for x in log:
        print(*x, sep=" | ")
    rng = np.random.default_rng(a.seed)
    pick = [elig[i] for i in rng.permutation(len(elig))[: a.n]]
    print(f"eligible {len(elig)} -> selected {len(pick)}: {[p['review_id'] for p in pick]}")
    (ROOT / "data/processed" / a.out).write_text(json.dumps(pick), encoding="utf-8")


if __name__ == "__main__":
    main()
