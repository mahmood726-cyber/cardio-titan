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


# Explicit whitelist (base CD ids) from a title-only scope review on 2026-12-01 (no labels/results seen).
# Cardiology = heart, hypertension/BP, arrhythmia, antithrombotic therapy for cardiac/vascular disease,
# cardiac surgery/rehab, PAD/aortic/venous-vascular. Excluded: kidney, obstetric, neonatal, ophthalmic, oncology,
# stroke-only, obesity, prognostic/diagnostic designs.
WHITELIST = set("""CD000028 CD003331 CD003333 CD003598 CD003833 CD004184 CD004372 CD005566 CD006680 CD006742 CD007130 CD007131
CD007895 CD007896 CD008493 CD008564 CD009752 CD011197 CD011468 CD011575 CD011626 CD011762 CD011793 CD011851 CD011858
CD012570 CD012572 CD013255 CD013332 CD013358 CD013408 CD013421 CD013508 CD013707 CD013729 CD013745 CD013781 CD013816
CD013857 CD014541 CD014678 CD014736 CD014741 CD014769 CD014808 CD014811 CD014920 CD015003 CD015022 CD015192 CD015464
CD015779 CD015824""".split())


def base(rid):
    return re.sub(r"_pub\d+$", "", rid)


def tier(r):
    if base(r["review_id"]) in WHITELIST:
        return "core"
    return "excluded"


def _tier_regex_unused(r):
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
    (ROOT / "data" / "processed" / "cardio_whitelist.json").write_text(json.dumps(sorted(x["review_id"] for x in keep)), encoding="utf-8")
    print("tiers:", Counter(x["tier"] for x in rows))
    print("cardio by split:", Counter(x["split"] for x in keep))
    print("cardio included-study totals by split:",
          {s: sum(x["n_studies"] for x in keep if x["split"] == s) for s in ("train", "valid", "sealed")})
    print("--- sample core titles"); [print(" ", x["title"][:100]) for x in keep[:12]]
    print("--- sample excluded titles"); [print(" ", x["title"][:100]) for x in [y for y in rows if y["tier"] == "excluded"][:12]]


if __name__ == "__main__":
    main()
