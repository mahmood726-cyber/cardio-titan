"""Phase 1b: classify each Pairwise70 review as cardiology (core/vascular) or not, using the
review's own PubMed MeSH + title. Writes data/processed/reviews.csv and review_ids.json
(only cardiology reviews). Rules are explicit so the selection is auditable.
"""
import csv, io, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.split import split_of  # noqa: E402

CORE = re.compile(
    r"\b(heart|cardi\w*|myocard\w*|coronary|atrial|ventricular|arrhythm\w*|tachycardia|bradycardia|angina|"
    r"hypertension|antihypertensive|blood pressure|valv\w+|aortic|endocarditis|pericard\w*|cardiomyopath\w*|"
    r"defibrillat\w*|pacemaker|angioplasty|stent\w*|thrombolytic|anticoagul\w*|atherosclero\w*|acute coronary)\b", re.I)
VASC = re.compile(
    r"\b(peripheral arter\w*|intermittent claudication|aneurysm|venous thrombo\w*|thromboembol\w*|"
    r"deep vein|varicose|pulmonary embol\w*|vascular|arterial|vein)\b", re.I)
# not cardiology on its own: stroke-only, pure lipid, pre-eclampsia hypertension in pregnancy kept by CORE
EXCLUDE_TITLE = re.compile(r"\b(cancer|tumou?r|neoplasm|dental|periodont\w*|smoking cessation|asthma|copd|diabet\w+ foot|"
                           r"neonat\w*|preterm|premature infant)\b", re.I)


def tier(r):
    mesh = " | ".join(r["review_mesh"])
    title = r["review_title"]
    core = bool(CORE.search(mesh) or CORE.search(title))
    vasc = bool(VASC.search(mesh) or VASC.search(title))
    if EXCLUDE_TITLE.search(title) and not CORE.search(title):
        return "excluded"
    if core:
        return "core"
    if vasc:
        return "vascular"
    return "excluded"


def main():
    revs = json.loads((ROOT / "data" / "processed" / "reviews_raw.json").read_text(encoding="utf-8"))
    assert revs, "no reviews"
    rows = []
    for r in revs:
        t = tier(r)
        rows.append(dict(review_id=r["review_id"], tier=t, split=split_of(r["review_id"]),
                         n_studies=len(r["studies"]), title=r["review_title"], doi=r["doi"]))
    with open(ROOT / "data" / "processed" / "reviews.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    keep = [x for x in rows if x["tier"] in ("core", "vascular")]
    (ROOT / "data" / "processed" / "review_ids.json").write_text(json.dumps(sorted(x["review_id"] for x in keep)), encoding="utf-8")
    print("tiers:", Counter(x["tier"] for x in rows))
    print("cardio by split:", Counter(x["split"] for x in keep))
    print("cardio included-study totals by split:",
          {s: sum(x["n_studies"] for x in keep if x["split"] == s) for s in ("train", "valid", "sealed")})
    print("--- sample core titles"); [print(" ", x["title"][:100]) for x in keep[:12]]
    print("--- sample excluded titles"); [print(" ", x["title"][:100]) for x in [y for y in rows if y["tier"] == "excluded"][:12]]


if __name__ == "__main__":
    main()
