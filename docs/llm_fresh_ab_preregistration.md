# Pre-registration C: fresh-review A/B test of recall-oriented second reviewer (written before any fresh record is screened)

Date: 2026-12-03. Goal (user): push recall toward 99% while keeping total human work < 1 h for a typical ~1,000-record search; "test more, use other reviews".
Why fresh reviews: the 24 sealed reviews were already used twice (topical run, realistic run) and the 12 dev reviews shaped prompt/threshold choices. The LLM screener is not trained, so
train/valid reviews that have NEVER been screened are legitimate fresh test data. 20 reviews chosen by seed 1 from the 56 eligible (>=5 verified positives, one per cluster, not in any earlier
screening run): outputs/fresh_reviews.json (list reproduced by the selection code in this repo's history; ids listed in the pools build log).

Design
- Pools: scripts/20_build_realistic_pools.py --split any --cap 150 --min-pos 5 --seed 0 on those 20 reviews (same construction as pre-registration B).
- Reviewer A = frozen v1 prompt (docs/llm_screen_prompt.md). Reviewer B = docs/llm_screen_prompt_v3.md (recall-oriented: broad reading, secondary/post-hoc reports and NMA nodes pass).
  Same records, independent agents, separate directories. Execution rule added for both: a distinct specific reason per record; no default/bulk scores; no helper that fills unscored records.
- Threshold fixed in advance: score < 25 excludes, for both A and B. Union rule: a record is excluded only if BOTH A and B exclude it (human reads everything either passes).
- Criteria text: cardiotitan.criteria.build_criteria (results/effect-size sentences stripped).

Metrics (all reported, whatever happens): recall and specificity for A, B and A-or-B, pooled and per review, with Wilson 95% CIs; includes missed by each; human reads and minutes per 1,000-record search
(2% include rate, 20/30/60 s per record, +0.2% audit); pooled with the 24 sealed reviews' A results as a secondary view (B was not run on them).
Quality checks (reported): fraction of records sharing a batch-dominant (score, reason); batches where >60% are identical are flagged and re-screened before scoring.

Success: union recall >= 99% (point estimate) AND projected human time <= 60 min at 20 s/record for a 1,000-record search. Power note: ~200 includes cannot distinguish 99% from 97.75%;
a pooled CI will be reported honestly and the claim limited to what it supports.
Not allowed after seeing results: changing prompts, thresholds, pools or the union rule and re-running these reviews. A new version needs a new pre-registration and disclosure of this run.
