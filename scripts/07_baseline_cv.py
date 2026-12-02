"""Grouped-by-review cross-validated baseline (TF-IDF cosine + MeSH + LightGBM). Uses ONLY train+valid reviews
(sealed untouched). Reports pooled spec@recall>=0.99 and human share from out-of-fold scores.
Usage: python scripts/07_baseline_cv.py [--folds 5]
"""
import argparse, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.features import fit_tfidf, pair_features, doc_text  # noqa: E402
from cardiotitan.operating import fit_thresholds, disposition, review_report  # noqa: E402
from cardiotitan.split import base_id  # noqa: E402


def frontier(s, y, target=0.99):
    """pooled: fraction of ALL records that must go to humans (everything not auto-excluded) at recall>=target."""
    tl, th = fit_thresholds(s, y, target_recall=target, min_auto_include_precision=0.8)
    d = disposition(s, tl, th)
    kept = d != "exclude"
    rec = y[kept].sum() / y.sum()
    return dict(t_low=tl, t_high=th, recall=float(rec), frac_exclude=float((d == "exclude").mean()),
                frac_human=float((d == "human").mean()), frac_auto_include=float((d == "include").mean()),
                auto_inc_prec=float(y[d == "include"].mean()) if (d == "include").any() else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    base = ROOT / "data/processed" / ("dev" if a.dev else "")
    df = pd.read_parquet(base / "corpus.parquet")
    df = df[df["split"].isin(["train", "valid"])].reset_index(drop=True)
    texts = json.loads((base / "reviews_text.json").read_text(encoding="utf-8"))
    vec = fit_tfidf(doc_text(df))
    X = pair_features(df, texts, vec)
    y = df["label"].values.astype(int)
    groups = df["review_id"].map(base_id).values
    oof = np.zeros(len(df))
    for k, (tr, te) in enumerate(GroupKFold(n_splits=a.folds).split(X, y, groups)):
        m = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=20,
                               scale_pos_weight=10.0, subsample=0.8, colsample_bytree=0.8, subsample_freq=1,
                               random_state=0, verbose=-1)
        m.fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
        print(f"fold {k}: n_te={len(te)} pos_te={int(y[te].sum())}", flush=True)
    res = {t: frontier(oof, y, t) for t in (0.95, 0.99)}
    from sklearn.metrics import roc_auc_score
    print("OOF AUC:", round(roc_auc_score(y, oof), 4), "prevalence:", round(y.mean(), 4))
    for t, r in res.items():
        print(f"target recall {t}:", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
    (ROOT / "outputs").mkdir(exist_ok=True)
    (ROOT / "outputs" / ("baseline_cv_DEV.json" if a.dev else "baseline_cv.json")).write_text(json.dumps(res), encoding="utf-8")


if __name__ == "__main__":
    main()
