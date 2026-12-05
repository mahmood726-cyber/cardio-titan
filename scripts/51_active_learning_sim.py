"""Pre-registration AC: simulate continuous active learning (CAL) on already-scored pools. One reading trajectory per draw gives all stop values K (the trajectory is the same until the stop).
Rankers: S = descending A+B; C = S until >=20 distinct labels incl. >=3 includes, then logistic regression on [A/100, B/100, TF-IDF] retrained every 25 reads on distinct labelled records.
Replicated population: each sampled negative stands for w identical real negatives; reading processes them consecutively, ties among equal scores broken at random.
Usage: python scripts/51_active_learning_sim.py <scratchpad_dir> --tags u,u2 [--reps 30] [--seed 0]   (prints per-policy pooled recall/share)"""
import io, json, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
KS = (75, 150, 300, 600)

def load(S, tag):
    P = pd.read_parquet(ROOT / f"data/processed/pools_{tag}.parquet"); sv = pd.read_csv(ROOT / f"outputs/{tag}_search_survey.csv").set_index("review_id")
    rows, k = [], 0
    for rid, g in P.groupby("review_id"):
        g = g.sample(frac=1, random_state=0)
        for c0 in range(0, len(g), 40):
            ch = g.iloc[c0:c0 + 40]
            A = json.loads((S / f"{tag}_A" / f"out_{k:02d}.json").read_text(encoding="utf-8")); B = json.loads((S / f"{tag}_B" / f"out_{k:02d}.json").read_text(encoding="utf-8"))
            inp = [json.loads(l)["pmid"] for l in (S / f"{tag}_A" / f"in_{k:02d}.jsonl").read_text(encoding="utf-8").splitlines()[1:]]
            assert inp == [str(x) for x in ch.pmid] and set(A) == set(inp) and set(B) == set(inp), f"{tag} batch {k} mismatch"
            for x in ch.itertuples(): rows.append(dict(rid=rid, label=int(x.label), A=A[str(x.pmid)][0], B=B[str(x.pmid)][0], text=f"{x.title or ''} {x.abstract or ''}"))
            k += 1
    return pd.DataFrame(rows), sv

def run_review(g, hits, n_ret, ranker, rng):
    pos = g[g.label == 1]; neg = g[g.label == 0]
    w = max(1, int(round(max(0, hits - n_ret) / max(1, len(neg)))))
    g = pd.concat([pos, neg]).reset_index(drop=True); mult = np.where(g.label.to_numpy() == 1, 1, w); y = g.label.to_numpy()
    prior = (g.A + g.B).to_numpy(float)
    X = None
    if ranker == "C":
        tf = TfidfVectorizer(max_features=3000, stop_words="english", sublinear_tf=True).fit_transform(g.text)
        X = hstack([csr_matrix(np.c_[g.A.to_numpy() / 100, g.B.to_numpy() / 100]), tf]).tocsr()
    rem = mult.copy(); labelled = np.zeros(len(g), bool); score = prior + rng.random(len(g)) * 1e-6
    reads = found = run = since = 0; snap = {}; total_hits = int(mult.sum())
    while rem.sum() > 0:
        cand = np.flatnonzero(rem > 0); i = cand[np.argmax(score[cand])]
        if ranker == "C": take = int(min(rem[i], 25 - since))
        else: take = int(rem[i])
        for K in KS:                                              # cap the chunk so a stop cannot be overshot
            if K not in snap and y[i] == 0: take = int(min(take, K - run)) if K - run > 0 else take
        take = max(1, take); rem[i] -= take; reads += take; labelled[i] = True; since += take
        if y[i] == 1: found += 1; run = 0
        else:
            run += take
            for K in KS:
                if K not in snap and run >= K: snap[K] = (reads, found)
        if len(snap) == len(KS): break
        if ranker == "C" and since >= 25:
            since = 0; li = np.flatnonzero(labelled)
            if len(li) >= 20 and y[li].sum() >= 3 and (y[li] == 0).any():
                m = LogisticRegression(C=1.0, solver="liblinear", class_weight="balanced").fit(X[li], y[li])
                score = m.decision_function(X) + rng.random(len(g)) * 1e-6
    for K in KS:
        if K not in snap: snap[K] = (reads, found)
    return snap, int(y.sum()), total_hits

def evaluate(S, tags, reps, seed):
    out = {}
    for ranker in ("S", "C"):
        agg = {K: [0.0, 0.0, 0.0, 0.0] for K in KS}; per = {}
        for tag in tags:
            d, sv = load(S, tag)
            for rid, g in d.groupby("rid"):
                s = sv.loc[rid]; rng = np.random.default_rng(seed)
                acc = {K: [0.0, 0.0] for K in KS}
                for _ in range(reps):
                    snap, ninc, th = run_review(g, int(s.hits), int(s.n_retrieved), ranker, rng)
                    for K in KS: acc[K][0] += snap[K][0] / reps; acc[K][1] += snap[K][1] / reps
                for K in KS:
                    agg[K][0] += acc[K][1]; agg[K][1] += ninc; agg[K][2] += acc[K][0]; agg[K][3] += th
                    per.setdefault(K, {})[rid] = dict(found=round(acc[K][1], 2), includes=ninc, share=round(acc[K][0] / th, 4))
        for K in KS: out[(ranker, K)] = (agg[K][0] / agg[K][1], agg[K][2] / agg[K][3], agg[K][1], agg[K][3], per[K])
    return out

if __name__ == "__main__":
    S = Path(sys.argv[1]); tags = sys.argv[sys.argv.index("--tags") + 1].split(","); reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 30
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 0
    res = evaluate(S, tags, reps, seed)
    print("tags", tags, "reps", reps)
    for (r, K), (rec, sh, n, h, per) in res.items(): print(f"ranker {r} K={K}: recall {rec:.4f} (of {n} includes)  share of hits {sh:.4f}  ({h} hits)")
    json.dump({f"{r}_{K}": dict(recall=v[0], share=v[1], includes=v[2], hits=v[3], per_review=v[4]) for (r, K), v in res.items()}, open(ROOT / f"outputs/ac_{'_'.join(tags)}.json", "w"), indent=1)
