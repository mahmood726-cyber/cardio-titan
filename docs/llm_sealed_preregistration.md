# Pre-registration: sealed run of the Claude screener (written BEFORE any sealed record is screened)

Date: 2026-12-03. Basis: dev run on 8 TRAIN reviews (586 records, 103 includes): AUC 0.953; specificity 61.7% @100% recall, 63.6% @99%.

Frozen artifacts
- Prompt: docs/llm_screen_prompt.md v1 (unchanged). Model: Sonnet subagents. Criteria text: review's own methods/eligibility, results/conclusions stripped (scripts/15_make_llm_batches.py).
- Operating thresholds fixed from DEV only: auto-exclude if score < 25 (primary; 0/103 dev includes lost). Secondary report at < 30. No auto-include zone (dev showed none is trustworthy), so every record scoring >= 25 is routed to a human.
- Audit sample: 0.2% of auto-excluded records (counted as human work), as in src/cardiotitan/operating.py.

Sample (the only deviation from "all records": the topical negative pool is capped for token cost)
- ALL 24 sealed reviews (no cherry-picking), each with all verified positives (cap 20) + up to 60 randomly sampled topical-pool negatives (seed 0).
- Because negatives are subsampled, the primary metrics are recall and SPECIFICITY (share of negatives auto-excluded), which are invariant to the sampling ratio. Human share is projected, not measured, and labelled as such.

Metrics reported (all of them, whatever the outcome): pooled and macro recall; pooled specificity at the frozen threshold (25 and 30); includes missed per review;
specificity at recall >= 0.99 (oracle, descriptive only); per-review table. Proxy negatives include unlabeled positives, so specificity is a LOWER bound.

Success criteria (unchanged from the user goal): pooled recall >= 0.99 AND projected human share <= 3% (stretch 1%). Expected to fail on specificity; will be reported as-is.
Not allowed after seeing sealed results: changing the prompt, thresholds, sample, model, or criteria text and re-running the same sealed set. A new version = new pre-registration + disclosure of this run.

## Addendum A (2026-12-03, decided BEFORE any sealed score or label was inspected)
Execution deviation: the agent that screened batches 14-23 reported reading abstracts truncated to ~420-900 chars (frozen prompt rule 1 requires the full abstract)
and, in 21-22, guessing publication years from PMIDs (records carry no year). This is an execution fault, not a protocol change.
Action: batches 14-23 are re-screened with an explicit full-abstract instruction and the clarification "publication year is not provided; do not exclude on date
unless the abstract itself shows it". The truncated outputs are preserved as trunc_out_*.json and BOTH runs are reported; the faithful re-run is the primary result.
Prompt text, thresholds (25 primary / 30 secondary), sample and model are unchanged. No score or label was viewed before this decision.
