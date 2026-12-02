# Pre-registration B: sealed run of the Claude screener on REALISTIC search-like pools (written before any sealed pool record is screened)

Date: 2026-12-03. Motivation: the first sealed run (docs/llm_sealed_preregistration.md) used tight topical pools; user clarified real cardiology searches are 100-5,000 records
(usually ~1,000) and that total human work must be < 1 hour. Dev check on 4 TRAIN reviews with realistic pools (1,434 records, 50 includes): AUC 0.989;
threshold < 25 -> recall 98.0% (1/50 missed), specificity 87.1%; a 1,000-record search needs ~148 human reads (49 min at 20 s, 74 min at 30 s per record).
Dev bar set beforehand: specificity >= 84-90% at ~97% recall. It was met, so the sealed run proceeds.

Frozen
- Prompt: docs/llm_screen_prompt.md v1 + the instruction "publication year is not provided; do not exclude on date unless the abstract shows it". Model: Sonnet subagents, full abstracts.
- Criteria text: review title + methods-side abstract (cardiotitan.criteria.build_criteria, no full-text eligibility: it showed no benefit).
- Threshold: AI excludes if score < 25 (primary). Records scoring >= 25 go to the human second reviewer. No auto-include zone.
- Pools: scripts/20_build_realistic_pools.py --split sealed --all-reviews --cap 150 --min-pos 5 --seed 0 (broad MeSH-OR + RCT-filter PubMed search, date <= last included trial year,
  verified positives guaranteed present, all other records labelled 0). Pool cap is for token cost; specificity and recall are invariant to the sampling ratio.

Metrics (all reported): pooled and macro recall; includes missed per review; pooled and per-review specificity; projected human reads and minutes for a 1,000-record search
(2% include rate; 20/30/60 s per record; +0.2% audit); lower-bound caveat (unlabeled eligible trials count as negatives).

Success criteria for the one-hour goal: pooled recall >= 97% AND projected human time <= 60 min at 20 s/record for a 1,000-record search.
Original 99%-recall target remains unmet unless pooled recall >= 99%. Not allowed after seeing results: changing prompt/threshold/pools/model and re-running this sealed set.
Known weak spot from dev: broad topics (e.g. statins for VTE) exclude far fewer negatives; per-review spread will be reported.
