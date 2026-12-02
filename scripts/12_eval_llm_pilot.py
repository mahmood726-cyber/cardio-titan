"""Score a blinded LLM-screening pilot: join pmid->score outputs with the withheld key, report AUC and the
exclusion/human frontier at recall targets. Usage: python scripts/12_eval_llm_pilot.py <pilot_dir>"""
import glob, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.operating import fit_thresholds, disposition  # noqa: E402


def main(d, pat="out_*.json"):
    key = pd.read_csv(Path(d) / "key_DO_NOT_READ.csv", dtype={"pmid": str})
    sc = {}
    for f in sorted(glob.glob(str(Path(d) / pat))):
        sc.update({str(k): float(v[0] if isinstance(v, (list, tuple)) else v) for k, v in json.load(open(f, encoding="utf-8")).items()})
    k = key[key["pmid"].isin(sc)].copy()
    print(f"scored {len(k)}/{len(key)}  includes={int(k.label.sum())}")
    assert len(k) > 0 and k.label.sum() > 0
    s = k["pmid"].map(sc).values / 100.0
    y = k["label"].values.astype(int)
    print("AUC:", round(roc_auc_score(y, s), 4), " score-ties frac:", round(1 - len(set(s)) / len(s), 3))
    for t in (0.95, 0.99, 1.0):
        # direct: exclude everything below the minimum score among includes (recall==1), or at target recall
        tl, th = fit_thresholds(s, y, target_recall=min(t, 0.9999), min_auto_include_precision=0.8)
        dd = disposition(s, tl, th)
        print(f"target recall {t}: recall={y[dd != 'exclude'].sum() / y.sum():.3f} exclude={float((dd == 'exclude').mean()):.3f} "
              f"human={float((dd == 'human').mean()):.3f} auto_include={float((dd == 'include').mean()):.3f} t_low={tl:.2f}")
    lo = s[y == 1].min()
    print(f"lowest score among true includes: {lo:.2f}; records scored below that (safe excludes at recall=1.0): {(s < lo).mean():.3f}")
    miss = k[(y == 1) & (s < 0.30)]
    print("includes scored <30:", len(miss), list(miss["pmid"])[:5])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out_*.json")
