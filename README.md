# CardioTitan

A research prototype for title/abstract screening of **cardiology interventional RCTs**, searching only PubMed/MEDLINE and
ClinicalTrials.gov (ISRCTN is a minor third source and is not yet implemented). It is **not** a validated replacement for human screening.

## Status (honest summary, 2026-12-03)
The original target was 99% recall with at most 1-3% of records needing a human. **That target was not reached.**

| Method (sealed reviews unless stated) | Recall | Share of negatives auto-excluded | Human share |
|---|---|---|---|
| Lexical + MedCPT embeddings + LightGBM, thresholds fit by cross-fitting (24 sealed reviews) | 100% (excludes ~nothing) | 0.02% | ~100% |
| Claude screener (Sonnet subagents), review's own eligibility text, threshold score < 25 (24 sealed reviews, 252 includes, pre-registered, run once) | 96.8% (8 of 252 missed) | 69.6% | ~15% (projected) |
| same, threshold score < 30 | 96.0% | 75.2% | ~13% (projected) |

Read these numbers carefully:
- Negatives are *topical PubMed pools*, not real search results, and they contain unlabeled eligible trials, so specificity is a **lower bound**.
- Positives came from tables of open-access meta-analyses and from resolving Cochrane study labels. Of the 8 "missed" includes, 4 are confirmed in their review's own
  characteristics table (real misses, mostly because the abstract's criteria are narrower than what the authors included), 3 belong to reviews with no such table
  (unverified) and 1 is a Cochrane author-year match. So true recall is between 96.8% and about 98.4%, not certainly higher. A blinded clinician adjudication sheet
  (`outputs/adjudication_sheet.csv`) exists to measure the rest; it is **unfilled**.
- Human share for the Claude screener is *projected* from per-review specificity at the real pool size; it was not measured on real search results.
- Sealed set: 24 reviews / 13 independent clusters / 252-267 includes, below the pre-registered bar of 30 reviews; the real Cohen gold pools were never evaluated.
- Claude screening needs the review's real eligibility criteria. Criteria guessed from secondary documents lost 19 of 25 includes (exploratory, discarded).

See `docs/COMPARISON.md` for how this compares with TITAN-SR, single/dual human screening and published LLM screeners.
Intended workflow if used: AI first pass excludes (score < 25), a human second reviewer screens only the AI-passed records.

## Latest result (2026-12-03): realistic search-like pools, pre-registered, sealed, run once
Claude (Sonnet) first-pass screener, AI excludes if score < 25; 24 sealed reviews, 2,682 records, 267 includes: **recall 97.75% (95% CI 95.2-99.0%)**, specificity 99.1% (98.3% on individually-judged negatives),
about **30-38 human reads per 1,000-record search (~10-15 min at 20 s/record)**. The pre-registered one-hour goal is met; the 99%-recall goal is **not**.
Important limits: the pools may be easier than a librarian-built search (on tight topical pools specificity was ~70%, i.e. ~300 reads per 1,000); some agents bulk-labelled obviously off-topic records;
24 reviews / ~13 independent clusters; human time per record is an assumption. Details and caveats: `docs/COMPARISON.md`.

## What is reusable
- `data/processed/universe.parquet` (built by `scripts/13`): 121,300 rows = 24,898 CT.gov interventional cardiology RCTs with structured PICO
  (population complete; outcomes 98.8%; comparator typed for 82.9%, the rest flagged missing) + 96,402 PubMed-only RCT records with PICO left null.
  49% of registry trials link to PubMed. Raw data are not committed (gitignored).
- Offline PubMed/CT.gov universe builders, label->PMID resolver, PMC meta-analysis miner, leakage-guarded corpus builder (PMID/DOI/NCT level),
  pre-registered split (hash of the cluster key), freeze-then-evaluate-once script, blinded LLM batch builder and scorer.
- Tests: `python -m pytest tests -q` (unit tests pass; `tests/test_blinded_acceptance.py` encodes the original goal and still fails by design).

## Pipeline (scripts/)
01 inventory Pairwise70 reviews -> 02 cardiology whitelist -> 04a/04b CT.gov and PubMed universes -> 06 corpus -> 07/07b grouped-CV baselines ->
08 MedCPT embeddings -> 14 freeze + sealed eval (lexical/embedding model) -> 15-17 LLM screening batches and pre-registered scoring ->
18 adjudication sheet. See `docs/SPEC.md`, `docs/PLAN.md`, `docs/llm_sealed_preregistration.md` and `PROGRESS.md`.

## Known limits
No GPU (CPU-only fine-tuning not attempted); PubMed v1 cache had an identifier-parsing bug (v2 fixes it); only 42% of Cochrane-listed included trials resolve into the
PubMed universe; existing open-access meta-analyses cover ~0.6% of the universe (no saturation yet); records carry no publication year in LLM batches.
