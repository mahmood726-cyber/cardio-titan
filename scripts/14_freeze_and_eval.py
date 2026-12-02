"""Freeze a model, THEN run the sealed evaluation exactly once for that model version.

Order (enforced): 1) fit on non-sealed reviews only (Cohen gold pools are held out as sealed gold),
2) cross-fit OOF scores -> thresholds, 3) write outputs/frozen.json (model hash + thresholds), 4) only then score sealed.
A second sealed evaluation of the same model hash is refused (new version = new hash; all versions stay in the log).
Usage: python scripts/14_freeze_and_eval.py --features lex|lex+emb [--tag v1] [--target-recall 0.995]
"""
import argparse, hashlib, io, json, pickle, sys, time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan.features import fit_tfidf, pair_features, doc_text  # noqa: E402
from cardiotitan.operating import fit_thresholds, review_report  # noqa: E402

OUT = ROOT / "outputs"


def feats(df, texts, vec, use_emb, emb=None):
    X = pair_features(df, texts, vec)
    if use_emb:
        from cardiotitan.embfeat import emb_feats
        pidx, E = emb
        X = np.hstack([X, emb_feats(df, pidx, E)])
    return X


def mk():
    return lgb.LGBMClassifier(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=20, scale_pos_weight=10.0,
                              subsample=0.8, colsample_bytree=0.8, subsample_freq=1, random_state=0, verbose=-1)


def spec_at_recall(s, y, target=0.99):
    tl, _ = fit_thresholds(s, y, target_recall=target, min_auto_include_precision=0.99)
    return float(((s < tl) & (y == 0)).sum() / max(1, (y == 0).sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", choices=["lex", "lex+emb"], default="lex")
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--target-recall", type=float, default=0.995)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--skip-gold", action="store_true", help="gold embeddings unavailable: gold reviews are NOT evaluated (recorded in the report)")
    a = ap.parse_args()
    use_emb = a.features == "lex+emb"
    corpus = pd.read_parquet(ROOT / "data/processed/corpus.parquet")
    texts = json.loads((ROOT / "data/processed/reviews_text.json").read_text(encoding="utf-8"))
    gold = pd.read_parquet(ROOT / "data/processed/gold_cohen.parquet")
    gtexts = json.loads((ROOT / "data/processed/gold_text.json").read_text(encoding="utf-8"))
    emb = None
    if use_emb:
        from cardiotitan.embfeat import load_emb
        emb = load_emb()
        for name, d in (("corpus", corpus),) + (() if a.skip_gold else (("gold", gold),)):
            miss = (~d["pmid"].isin(emb[0])).sum()
            assert miss == 0, f"{miss} {name} records lack embeddings: run scripts/08_embed_medcpt.py"
    fit_df = corpus[corpus["split"].isin(["train", "valid"])].reset_index(drop=True)
    sealed = corpus[corpus["split"] == "sealed"].reset_index(drop=True)
    assert len(fit_df) > 0 and len(sealed) > 0
    # ---- 1-2: fit + cross-fit thresholds (sealed and gold untouched) ----
    vec = fit_tfidf(doc_text(fit_df))
    X = feats(fit_df, texts, vec, use_emb, emb)
    y = fit_df["label"].values.astype(int)
    groups = fit_df["split_key"].values
    oof = np.zeros(len(fit_df))
    for tr, te in GroupKFold(n_splits=a.folds).split(X, y, groups):
        m = mk().fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
    t_low, t_high = fit_thresholds(oof, y, target_recall=a.target_recall, min_auto_include_precision=0.8)
    model = mk().fit(X, y)
    # baseline: TF-IDF logistic regression (doc text only), same training rows
    Xt = vec.transform(doc_text(fit_df))
    base = LogisticRegression(C=4.0, max_iter=400, class_weight={0: 1, 1: 6}, solver="liblinear").fit(Xt, y)
    # ---- 3: freeze (hash BEFORE sealed is touched) ----
    (OUT / "model").mkdir(parents=True, exist_ok=True)
    model.booster_.save_model(str(OUT / f"model/{a.tag}.lgb.txt"))
    pickle.dump(vec, open(OUT / f"model/{a.tag}.tfidf.pkl", "wb"))
    h = hashlib.sha256()
    h.update((OUT / f"model/{a.tag}.lgb.txt").read_bytes()); h.update((OUT / f"model/{a.tag}.tfidf.pkl").read_bytes())
    sha = h.hexdigest()
    frozen = dict(model_sha256=sha, threshold=[t_low, t_high], features=a.features, tag=a.tag, target_recall=a.target_recall,
                  threshold_fit_on="train+valid_oof", fit_reviews=int(fit_df.review_id.nunique()), frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    log_p = OUT / "sealed_eval_log.json"
    log = json.loads(log_p.read_text()) if log_p.exists() else {}
    if sha in log:
        sys.exit(f"REFUSED: sealed evaluation already run for model {sha[:12]} (version {log[sha]['tag']}). Change the model to re-evaluate.")
    (OUT / "frozen.json").write_text(json.dumps(frozen, indent=1), encoding="utf-8")
    print("frozen", sha[:12], "thresholds", round(t_low, 5), round(t_high, 5), flush=True)
    # ---- 4: sealed evaluation (once) ----
    Xs = feats(sealed, texts, vec, use_emb, emb)
    ss = model.predict_proba(Xs)[:, 1]
    ys = sealed["label"].values.astype(int)
    rep = review_report(ss, ys, sealed["review_id"].values, t_low, t_high)
    for r in rep:
        r["gold"] = False
    if a.skip_gold:
        grep, gs, gy = [], np.array([]), np.array([], int)
    else:
        gX = feats(gold, gtexts, vec, use_emb, emb)
        gs = model.predict_proba(gX)[:, 1]
        gy = gold["label"].values.astype(int)
        grep = review_report(gs, gy, gold["review_id"].values, t_low, t_high)
        for r in grep:
            r["gold"] = True
    allrep = rep + grep
    bs = base.predict_proba(vec.transform(doc_text(sealed)))[:, 1]
    report = dict(
        model_sha256=sha, threshold=[t_low, t_high], threshold_fit_on="train+valid_oof", sealed_eval_count_for_this_version=1,
        sources=["pubmed"], reviews=allrep, features=a.features, tag=a.tag,
        pooled=dict(specificity_at_recall99=spec_at_recall(ss, ys, 0.99), n_sealed_records=int(len(ys)), n_sealed_includes=int(ys.sum()),
                    gold_specificity_at_recall99=(None if a.skip_gold else spec_at_recall(gs, gy, 0.99)), gold_evaluated=not a.skip_gold),
        baselines=dict(tfidf_lr=dict(specificity_at_recall99=spec_at_recall(bs, ys, 0.99))),
        note="sealed Cochrane/PMC reviews use topical-universe proxy negatives (conservative: unlabeled positives count as human work); "
             "gold = Cohen real search pools, held out of all fitting",
    )
    (OUT / "sealed_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    log[sha] = dict(tag=a.tag, features=a.features, at=frozen["frozen_at"])
    log_p.write_text(json.dumps(log, indent=1))
    # ---- summary ----
    def agg(rs):
        n = sum(x["n_records"] for x in rs); inc = sum(x["n_included"] for x in rs); mis = sum(x["n_missed"] for x in rs)
        hu = sum(x["n_to_human"] + x["n_audit_sample"] for x in rs); ai = sum(x["n_auto_include"] for x in rs); tp = sum(x["n_auto_include_tp"] for x in rs)
        return dict(reviews=len(rs), records=n, includes=inc, recall=round(1 - mis / max(1, inc), 4), human_share=round(hu / max(1, n), 4),
                    auto_exclude_share=round(sum(x["n_auto_exclude"] for x in rs) / max(1, n), 4), auto_include_precision=round(tp / max(1, ai), 3))
    print("SEALED (Cochrane/PMC proxy pools):", json.dumps(agg(rep)))
    print("GOLD (Cohen real pools, held out):", "NOT EVALUATED (--skip-gold)" if a.skip_gold else json.dumps(agg(grep)))
    print("pooled spec@recall99  model:", round(report["pooled"]["specificity_at_recall99"], 4), " tfidf-LR baseline:",
          round(report["baselines"]["tfidf_lr"]["specificity_at_recall99"], 4), " gold:", report["pooled"]["gold_specificity_at_recall99"])


if __name__ == "__main__":
    main()
