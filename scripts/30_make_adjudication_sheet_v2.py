"""Blind adjudication sheet v2 from all realistic-pool runs (reviewer A scores). Rows: every miss (score<25 on a positive; resolver-suspect Cochrane review capped), a random sample of high-scored negatives (score>=50),
and blind controls (caught includes, low-scored negatives). Output: outputs/adjudication_sheet_v2.csv (BLIND: id, review_criteria, trial_title, trial_abstract) + outputs/adjudication_key_v2_DO_NOT_OPEN.csv.
Usage: python scripts/30_make_adjudication_sheet_v2.py <scratchpad_dir> [--dirs pool_sealed fresh_A pmc_strict real_search] [--n-high 70] [--n-ctrl-pos 12] [--n-ctrl-neg 18]"""
import argparse, glob, io, json, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
SUSPECT_COCHRANE_CAP = {"CD005566_pub4": 3}   # author-year resolver label errors were demonstrated in this review


def load_dir(base, d):
    base = Path(base) / d
    key = pd.read_csv(base / "key_DO_NOT_READ.csv", dtype={"pmid": str}); by = {r: set(g.pmid) for r, g in key.groupby("rid")}; rows = []
    for f in sorted(glob.glob(str(base / "out_*.json"))):
        i = re.search(r"out_(\d+)", f).group(1); o = json.load(open(f, encoding="utf-8")); inp = json.load(open(base / f"in_{i}.json", encoding="utf-8"))
        recs = {r["pmid"]: r for r in inp["records"]}; rid = [r for r, s in by.items() if set(recs) <= s][0]
        for k, v in o.items():
            rows.append(dict(run=d, rid=rid, pmid=k, s=float(v[0]), criteria=inp["criteria"], title=recs[k]["title"], abstract=recs[k]["abstract"]))
    return pd.DataFrame(rows).merge(key[["rid", "pmid", "label"]], on=["rid", "pmid"])


def clean(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(x))).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("--dirs", nargs="*", default=["pool_sealed", "fresh_A", "pmc_strict", "real_search"])
    ap.add_argument("--n-high", type=int, default=70)
    ap.add_argument("--n-ctrl-pos", type=int, default=12)
    ap.add_argument("--n-ctrl-neg", type=int, default=18)
    a = ap.parse_args()
    parts = []
    for d in a.dirs:
        try:
            parts.append(load_dir(a.base, d))
        except Exception as e:
            print("skipped", d, "->", str(e)[:70])
    D = pd.concat(parts, ignore_index=True).drop_duplicates(["rid", "pmid"])
    miss = D[(D.label == 1) & (D.s < 25)]
    keep = []
    for rid, g in miss.groupby("rid"):
        keep.append(g.head(SUSPECT_COCHRANE_CAP.get(rid, len(g))))
    miss = pd.concat(keep) if keep else miss
    pick = pd.concat([
        miss,
        D[(D.label == 1) & (D.s >= 25)].sample(a.n_ctrl_pos, random_state=1),
        D[(D.label == 0) & (D.s >= 50)].sample(min(a.n_high, int(((D.label == 0) & (D.s >= 50)).sum())), random_state=1),
        D[(D.label == 0) & (D.s < 25)].sample(a.n_ctrl_neg, random_state=1),
    ]).sample(frac=1, random_state=7).reset_index(drop=True)
    pick["id"] = [f"B{i + 1:03d}" for i in range(len(pick))]
    out = ROOT / "outputs"
    pd.DataFrame(dict(id=pick.id, review_criteria=pick.criteria.map(clean).str[:1800], trial_title=pick.title.map(clean),
                      trial_abstract=pick.abstract.map(clean).str[:1800])).to_csv(out / "adjudication_sheet_v2.csv", index=False, encoding="utf-8-sig")
    pick[["id", "run", "rid", "pmid", "label", "s"]].rename(columns={"s": "screener_score"}).to_csv(out / "adjudication_key_v2_DO_NOT_OPEN.csv", index=False)
    print(f"sheet rows={len(pick)}: misses={int(((pick.label == 1) & (pick.s < 25)).sum())}, caught-include controls={int(((pick.label == 1) & (pick.s >= 25)).sum())}, "
          f"high-scored negatives={int(((pick.label == 0) & (pick.s >= 50)).sum())}, low-scored negative controls={int(((pick.label == 0) & (pick.s < 25)).sum())}; runs: {sorted(pick.run.unique())}")


if __name__ == "__main__":
    main()
