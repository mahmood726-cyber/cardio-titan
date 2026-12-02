"""Gold set: Cohen 2006 drug-class reviews (cardiology topics) = REAL search pools with real abstract-level decisions.
Label = abstract-level screening decision 'I' (what a title/abstract screener passes to full text).
Fetches abstracts from PubMed (allowed source). Output: data/processed/gold_cohen.parquet + gold_text.json
Criteria text is written from the topic name only (no leakage from labels).
"""
import io, json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402

TOPICS = {
    "ACEInhibitors": "Angiotensin-converting enzyme inhibitors: comparative effectiveness and safety in adults with hypertension, heart failure, or cardiovascular disease",
    "BetaBlockers": "Beta-adrenergic blockers: comparative effectiveness and safety in adults with hypertension, heart failure, or cardiovascular disease",
    "CalciumChannelBlockers": "Calcium channel blockers: comparative effectiveness and safety in adults with hypertension or cardiovascular disease",
    "Statins": "HMG-CoA reductase inhibitors (statins): comparative effectiveness and safety for lipid lowering and cardiovascular prevention in adults",
}
REASON = {"E": "excluded_nonspecific", "1": "foreign_language", "2": "wrong_outcome", "3": "wrong_drug", "4": "wrong_population",
          "5": "wrong_publication_type", "6": "wrong_design", "7": "wrong_duration", "8": "background_article", "9": "abstract_only", "I": "included"}


def main():
    t = pd.read_csv(ROOT / "data/raw/cohen_epc_ir.tsv", sep="\t", header=None, names=["topic", "endnote", "pmid", "abs", "art"], dtype=str)
    t = t[t["topic"].isin(TOPICS)].drop_duplicates(["topic", "pmid"])
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    recs = pubmed.fetch_records(sorted(set(t["pmid"])), cache)
    miss = set(t["pmid"]) - set(recs)
    print(f"pmids={t['pmid'].nunique()} fetched={len(recs)} missing={len(miss)}", flush=True)
    rows = []
    for r in t.itertuples():
        x = recs.get(r.pmid)
        if x is None or not x["title"]:
            continue
        rows.append(dict(review_id="COHEN_" + r.topic, split_key="COHEN_" + r.topic, pmid=r.pmid, nct_id=(x["nct"][0] if x["nct"] else None),
                         doi=x["doi"] or None, title=x["title"], abstract=x["abstract"], year=x["year"],
                         label=int(r.abs == "I"), reason=REASON.get(r.abs, r.abs), article_included=int(r.art == "I"),
                         ptypes=json.dumps(x["ptypes"]), mesh=json.dumps(x["mesh"]), gold=1))
    df = pd.DataFrame(rows)
    assert len(df) > 8000 and df["label"].sum() > 800, "gold build incomplete: blocker"
    df.to_parquet(ROOT / "data/processed/gold_cohen.parquet", index=False)
    (ROOT / "data/processed/gold_text.json").write_text(json.dumps(
        {"COHEN_" + k: dict(title=v, abstract="", mesh=[]) for k, v in TOPICS.items()}), encoding="utf-8")
    print(df.groupby("review_id").agg(n=("pmid", "size"), inc=("label", "sum"), art_inc=("article_included", "sum")))
    print("abstract present:", round((df["abstract"].fillna("").str.len() > 0).mean(), 3))
    print("excluded-reason mix:", df[df.label == 0]["reason"].value_counts().to_dict())


if __name__ == "__main__":
    main()
