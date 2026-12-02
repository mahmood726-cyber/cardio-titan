"""POST-HOC label-quality sensitivity analysis of the sealed Claude-screener run (no new LLM calls, nothing tuned).
Rule fixed before looking at its effect: for sealed PMC reviews, a positive counts only if its PMID is cited in a table whose label/caption says
'characteristics of included studies' (or equivalent) in the review's own full text. Positives failing the rule are DROPPED from the evaluation
(not relabeled negative). Reviews with no such table, and all Cochrane reviews, are kept unchanged (flagged). Usage: python scripts/19_label_sensitivity.py <llm_sealed_dir>"""
import glob, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.pmc import extract_strict  # noqa: E402


def main(d):
    d = Path(d)
    key = pd.read_csv(d / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    sc = {}
    for f in sorted(glob.glob(str(d / "out_*.json"))):
        sc.update({k: float(v[0]) for k, v in json.load(open(f, encoding="utf-8")).items()})
    key["s"] = key.pmid.map(sc)
    status, dropped = {}, []
    keep = np.ones(len(key), bool)
    for rid, g in key.groupby("rid"):
        if not rid.startswith("PMC"):
            status[rid] = "cochrane_unchanged"
            continue
        xp = ROOT / "data/raw/pmc" / f"{rid}.xml"
        strict = set(extract_strict(xp.read_text(encoding="utf-8"))["pmids"]) if xp.exists() else set()
        if not strict:
            status[rid] = "no_characteristics_table_unchanged"
            continue
        status[rid] = "strict_applied"
        bad = g[(g.label == 1) & (~g.pmid.isin(strict))]
        for i in bad.index:
            keep[key.index.get_loc(i)] = False
            dropped.append((rid, key.loc[i, "pmid"], key.loc[i, "s"]))
    k2 = key[keep]
    print("review status:", pd.Series(status).value_counts().to_dict())
    print(f"positives dropped by the strict rule: {len(dropped)} of {int(key.label.sum())}; scores of dropped: {sorted(int(x[2]) for x in dropped)}")
    for name, k in (("ORIGINAL labels", key), ("STRICT-cleaned labels", k2)):
        y, s = k.label.values, k.s.values
        for t in (25, 30):
            miss = int(((s < t) & (y == 1)).sum())
            print(f"{name} | thr<{t}: includes={int(y.sum())} missed={miss} recall={1 - miss / y.sum():.4f} | specificity={(s[y == 0] < t).mean():.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
