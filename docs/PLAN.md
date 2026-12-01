# CardioTitan - full plan (v0.1, 2026-12-01)

Goal and metric definitions: see SPEC.md. Execution is autonomous; stop only for
(a) goal met + verified, (b) a decision only the user can make (spend money, publish), (c) 3 failed bounded attempts at the same blocker -> logged to STUCK_FAILURES.md.

## Blinding protocol (written BEFORE any data/model)
- Review->split assignment is `sha256("cardiotitan-v1:"+review_id) % 100`: <25 = SEALED TEST, 25-34 = VALIDATION (threshold/calibration), else TRAIN. Deterministic, set before data is seen, cannot be tuned.
- Sealed test is touched exactly once per frozen model version by `scripts/run_sealed_eval.py`, which refuses to run unless the model hash + threshold are frozen in `outputs/frozen.json`. Any later model change = new version, and the previous sealed result is kept and reported (no cherry-picking).
- Leakage guards (tests/test_split_integrity.py): no PMID / NCT / DOI overlap between TRAIN and SEALED; negatives for a sealed review never enter TRAIN; validation never used for training.
- Acceptance tests (tests/test_blinded_acceptance.py) written now, red until the goal is truly met.
- Sealed set additionally gets a "gold" subset (real screened-out labels, e.g. SYNERGY/CC0 cardiology reviews) where negatives are not proxy-noisy.

## Phases (each ends with tests + commit + PROGRESS.md refresh)
0. Preflight: network (PubMed/CT.gov/ISRCTN OK), deps, disk (41 GB), pyreadr. DONE.
1. Review inventory: read Pairwise70 .rda (595 reviews) -> identify cardiology reviews (CD id + analysis terms + PubMed MeSH of the review) -> `reviews.csv`. Count must be reported; if < ~150 cardio reviews, add SYNERGY cardio + more Cochrane via OA sources.
2. Positives: resolve included-study labels ("Author Year") -> PMIDs via PubMed E-utilities with topic constraint; accept only unambiguous matches (author+year+journal/topic score); log resolve rate; unresolved are dropped, not guessed.
3. Negatives: per review, PubMed query from review topic (MeSH cardio + RCT publication type + date window), excluding positives; plus cross-review hard negatives. Mark `neg_source`. Registry records: CT.gov v2 + ISRCTN API pulls for the same topics, link to PMIDs via secondary IDs.
4. Gold set: download open cardiology screening datasets (ASReview/SYNERGY, CC0) with real exclusions; add to sealed+train by review hash.
5. Baselines (CPU): BM25, TF-IDF+LR (criteria-conditioned via interaction features). Establish the number to beat.
6. Model: (a) frozen PubMedBERT/BioLinkBERT embeddings of (criteria, title+abstract) + calibrated gradient-boosted/LR head, FN-weighted; (b) cardio continued-pretraining/fine-tune of a small BERT on CPU if (a) plateaus; (c) rent GPU only with user approval. Ensemble, isotonic calibration on VALIDATION.
7. Operating point: choose threshold on VALIDATION reviews for per-review recall >= 0.99 (conformal / risk-controlling bound, not point estimate). Escalation band + random audit sample define human_fraction.
8. Sealed eval once; report per-review recall, worst-review recall, human_fraction, specificity@99, CIs. If goal missed -> diagnose on VALIDATION only, iterate, new version, re-seal-eval (all versions reported).
9. Registry arm: structured-field classifier for CT.gov/ISRCTN records (design=randomized, cardiology conditions, interventional) + linkage rate to PubMed.
10. Ship: README without marketing claims, E156-PROTOCOL.md, TruthCert, Sentinel scan, push only after user approves publication (outward-facing).

## Amendment 1 (2026-12-01, user insight): closed-world universe
Counts measured today: PubMed cardiovascular-MeSH RCTs ~92.8k; CT.gov randomized interventional cardiovascular ~31.6k
(only ~4.6k with posted results); ISRCTN ~3.8k. Bounded and storable locally (data/raw, gitignored).
Phase 2'': store the whole universe (scripts/04a ctgov, 04b pubmed, 04c isrctn); link NCT/ISRCTN <-> PMID.
Consequences: (1) label resolution becomes an OFFLINE match against the universe (no per-label API); (2) negatives = real
cardiology RCTs from the universe not included in the review (replaces MeSH-topical proxy pools); (3) universe coverage of
included trials is itself measured and reported as a ceiling; (4) deployment search space = this universe.
Tests for coverage + linkage are added before use.

## Amendment 2 (2026-12-01): universe table with PICO; 3% human accepted
- `universe.parquet`: one row per cardiology RCT (key = NCT/ISRCTN/PMID, merged by registry<->publication links).
  PICO fields: CT.gov = conditions + eligibility (P), interventions (I), arm groups (C), primary outcomes (O) from the API;
  PubMed = rule-based extraction from structured abstract sections first, model-assisted only if validated against CT.gov
  pairs (linked NCT<->PMID gives free supervision). Never fabricate a missing PICO element: leave null + flag.
- Screening becomes: (a) closed-world match of a candidate to the universe, (b) criteria-conditioned relevance of that
  trial's PICO + text to the review's eligibility criteria. Acceptance bar: recall >= 0.99, human share <= 3% (stretch 1%).

## Honest risk register
- 1% human at 99% recall needs ~99% specificity at 99% recall; TITAN-SR reports ~90%. Cardio-only + RCT pre-filter + criteria conditioning is the lever. If unreachable, the report states achieved human_fraction.
- Proxy negatives are noisy -> specificity understated (conservative); recall unaffected.
- CPU-only: fine-tuning limited; embeddings + heads first.
