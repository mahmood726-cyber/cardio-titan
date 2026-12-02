"""Blinded clinician adjudication sheet for the sealed Claude-screener run.
Rows: ALL 'missed' includes (score<25) + 12 random caught includes (controls) + 100 high-scored negatives (score>=50) + 20 low-scored negatives (controls),
shuffled. The sheet hides label and LLM score; the key (hidden) maps id -> label/score/review. Judgement = does the TRIAL meet THIS REVIEW's eligibility criteria?
Usage: python scripts/18_make_adjudication_sheet.py <llm_sealed_dir>"""
import glob, io, json, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def main(d):
    d = Path(d)
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    sc = {}
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        sc.update({k: float(v[0]) for k, v in json.load(open(f, encoding="utf-8")).items()})
    key["s"] = key.pmid.map(sc)
    # file -> review mapping: the review whose pmid set contains every record of the batch
    by_rid = key.groupby("rid")["pmid"].apply(set).to_dict()
    recs, crit = {}, {}
    for f in sorted(glob.glob(str(d / "in_*.json"))):
        j = json.load(open(f, encoding="utf-8"))
        pm = {r["pmid"] for r in j["records"]}
        owners = [rid for rid, s in by_rid.items() if pm <= s]
        assert len(owners) >= 1, f"no owning review for {f}"
        rid = owners[0] if len(owners) == 1 else None
        if rid is None:  # tie (identical pmid sets): fall back to criteria title match
            t = j["criteria"].splitlines()[0]
            rid = [o for o in owners if t[:40]][0]
        for r in j["records"]:
            recs[(rid, r["pmid"])] = r
            crit[rid] = j["criteria"]
    key = key[[(a, b) in recs for a, b in zip(key.rid, key.pmid)]]
    pick = pd.concat([
        key[(key.label == 1) & (key.s < 25)],
        key[(key.label == 1) & (key.s >= 25)].sample(12, random_state=1),
        key[(key.label == 0) & (key.s >= 50)].sample(100, random_state=1),
        key[(key.label == 0) & (key.s < 25)].sample(20, random_state=1),
    ]).sample(frac=1, random_state=7).reset_index(drop=True)
    pick["id"] = [f"A{i + 1:03d}" for i in range(len(pick))]
    rows = []
    for r in pick.itertuples():
        t = recs[(r.rid, r.pmid)]
        clean = lambda x: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()
        rows.append(dict(id=r.id, review_criteria=clean(crit[r.rid])[:1800], trial_title=clean(t["title"]), trial_abstract=clean(t["abstract"])[:1600],
                         meets_criteria_YNU="", comment=""))
    out = ROOT / "outputs"
    pd.DataFrame(rows).to_csv(out / "adjudication_sheet.csv", index=False, encoding="utf-8-sig")
    pick[["id", "rid", "pmid", "label", "s"]].rename(columns={"s": "llm_score"}).to_csv(out / "adjudication_key_DO_NOT_OPEN.csv", index=False)
    print(f"sheet rows={len(pick)} (missed includes={int(((pick.label == 1) & (pick.s < 25)).sum())}, "
          f"caught includes={int(((pick.label == 1) & (pick.s >= 25)).sum())}, high-scored negatives={int(((pick.label == 0) & (pick.s >= 50)).sum())}, "
          f"low-scored negatives={int(((pick.label == 0) & (pick.s < 25)).sum())})")
    print("wrote", out / "adjudication_sheet.csv")


if __name__ == "__main__":
    main(sys.argv[1])
