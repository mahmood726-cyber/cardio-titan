# Pre-registration AB: the frozen stop rule on large searches (written before mining)

Date: 2026-12-05. Follows pre-registration AA (recall bar passed 0/67 lost; share bar failed because searches had only 241-579 hits). This tests the case that decides the share question.

## Question
On reviews whose AI-written PubMed search returns at least 2,000 hits, does reading in A+B score order and stopping after K = 75 consecutive non-includes keep recall at or above 0.98 and the human share at or below 10% of hits?

## Frozen rule (unchanged from AA)
Order by descending A+B (A = frozen v1 prompt, B = frozen v3 prompt), ties random (seed 0); stop after K = 75 consecutive non-include reads. Secondary K = 100 reported. No other filter.

## Reviews
- Candidates: open-access Europe PMC reviews mined from the existing drug-class topic lists (DRUGS and DRUGS2, joined), per topic cap 150, from 2018, OA only.
- Eligible by the unchanged script 34 rules (>= 5 table-verified PubMed-tagged trials from 2016+, >= 60% of cited PMIDs trials, title names a post-2010 drug or device from the existing regexes, title not observational/diagnostic/prognostic), never scored in any earlier run (`--scored-only`), seeded order (seed 0).
- One blind AI-written PubMed query per eligible review (same searcher protocol). Reviews are kept for scoring ONLY if query AND RCT filter AND 2016+ window returns >= 2,000 hits. This rule depends on the search, not on any score or label, and is fixed here. Up to 12 qualifying reviews, in seed order.
- Pool: retrieved table-verified included trials (cap 40) plus a random sample of other hits, total cap 150.

## Bars (fixed now)
- Bar 1: pooled recall >= 0.98 at K = 75.
- Bar 2: pooled human share <= 10% of hits at K = 75.
- Both needed to claim the rule works on large searches. Also reported: reads per include, per-review shares, bootstrap over reviews.

## Stated limits
- Recall is measured, not certified; with about 100-200 includes a 0-2 loss gives a one-sided lower bound near 0.95-0.98 at best.
- Sampled negatives stand for many real hits (weights up to about 100), so stopping points are estimated coarsely; this is the main weakness of a sampled evaluation.
- If fewer than 5 reviews reach 2,000 hits the test is reported as underpowered and no bar is claimed.
- One model family for searcher and both reviewers; negatives include eligible but uncited trials.
