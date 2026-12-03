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
BAD = re.compile(r"observational|cohort|diagnostic|prognos|screening|prediction|machine learning|obesity|weight|body composition|gastrointestinal|tendon|venous|thromboembol|stroke|thrombolysis|cancer|tumou?r|oncolog|covid|pregnan|neonat|real-world|registry|case-control", re.I)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=12); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    meta = json.loads((ROOT / "data/processed/pmc_reviews_topics3.json").read_text(encoding="utf-8"))
    used = set()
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
        elif not DRUG.search(t): why = "title has no post-2010 drug"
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
    (ROOT / "data/processed/k_reviews.json").write_text(json.dumps(pick), encoding="utf-8")


if __name__ == "__main__":
    main()
