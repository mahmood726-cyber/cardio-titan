# Pre-registration AC: continuous active learning on the existing scored pools (written before any CAL result exists)

Date: 2026-12-05. Motivation: the static score-order stop rule fails on large searches (section AB). The published sub-10% results use continuous active learning (CAL): a model retrains on the human's decisions as they read. No new AI scoring is used; this is a simulation on pools already scored by reviewers A and B.

## Data split (fixed now)
- Development: pools_u (14 reviews, 155 includes) and pools_u2 (6 reviews, 67 includes).
- Test, used once: pools_ab4 (4 large-search reviews, 32 includes).
- Only the development sets may be used to pick a policy.

## Policies (the full grid, fixed now)
- Ranker S (static): descending A+B.
- Ranker C (CAL): start as ranker S; once the simulated human has labelled at least 20 distinct records including at least 3 includes, rank unread records by a per-review logistic regression (L2, C = 1) on [A, B, TF-IDF of title+abstract, fit on the review's own pool], retrained every 25 labels on the distinct labelled records (one copy each, no replicate weighting).
- Stop rule: stop after K consecutive non-include reads, K in {75, 150, 300, 600}.
- 8 policies in total (2 rankers x 4 values of K).

## Selection and evaluation
- Selection on development data only: the policy with the lowest pooled human share of hits whose development recall is at least 0.98. If none reaches 0.98, no policy is chosen and the test set is not scored for a claim.
- The chosen policy is evaluated once on pools_ab4. All 8 policies are also shown there descriptively.
- Bars on the test set for the chosen policy: recall >= 0.98 and human share <= 10% of hits. Both needed.
- Estimator: the replicated-population simulation of script 50 (each sampled negative replicated by its weight, ties interleaved at random, 60 draws), with the CAL ranker retrained inside the simulation.

## Limits stated in advance
- Recall is measured, not certified; test n = 32 includes.
- Replicated negatives are identical records, so a simulated model sees fewer distinct negatives than a real one would; the estimate is only approximate.
- A and B scores are inputs to the ranker; this tests ranking and stopping, not the AI scoring.
- The test set is tiny and the development sets are mostly small searches, so a pass would be weak evidence and a fail is informative.
