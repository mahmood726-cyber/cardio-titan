"""Build data/processed/universe.parquet: every cardiology interventional RCT (CT.gov structured PICO + PubMed-only trials
with PICO left null) and report cross-source linkage. Also writes outputs/universe_report.json."""
import io, json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from cardiotitan import pubmed  # noqa: E402
from cardiotitan.universe import ctgov_rows, pubmed_only_rows, link_stats  # noqa: E402

NOT_PRIMARY = {"Meta-Analysis", "Systematic Review", "Review", "Editorial", "Comment", "Letter", "News", "Published Erratum",
               "Retraction of Publication", "Retracted Publication", "Practice Guideline", "Guideline", "Case Reports"}


def main():
    ct = [json.loads(l) for l in open(ROOT / "data/raw/ctgov_cardio.jsonl", encoding="utf-8")]
    assert len(ct) > 30000, "CT.gov universe missing"
    reg = ctgov_rows(ct)
    cache = pubmed.Cache(ROOT / "data/raw" / pubmed.CACHE_FILE)
    ids = json.loads((ROOT / "data/processed/pubmed_universe_ids.json").read_text(encoding="utf-8"))
    papers = [r for r in cache.get_many(ids).values() if not (set(r["ptypes"]) & NOT_PRIMARY)]
    # PubMed->registry link via NCT in the paper OR registry reference PMIDs
    pm_only = pubmed_only_rows(papers, reg)
    df = pd.DataFrame(reg + pm_only)
    for c in df.columns:
        if df[c].map(lambda v: isinstance(v, (list, dict))).any():
            df[c] = df[c].map(lambda v: json.dumps(v) if isinstance(v, (list, dict)) else v)
    out = ROOT / "data/processed/universe.parquet"
    df.to_parquet(out, index=False)
    st = link_stats(reg, papers)
    miss = pd.Series([m for r in reg for m in r["pico_missing"]]).value_counts().to_dict()
    rep = dict(rows=len(df), registry_rows=len(reg), pubmed_only_rows=len(pm_only), link=st,
               registry_link_rate=round(st["registry_with_pubmed"] / max(1, st["registry_total"]), 3),
               interventional_cardiology_subset=int(sum(1 for r in reg if r["I_interventional_cardiology"])),
               pico_missing_counts=miss, pico_missing_pct={k: round(100 * v / len(reg), 1) for k, v in miss.items()})
    (ROOT / "outputs/universe_report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
