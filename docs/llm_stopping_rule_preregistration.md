# Pre-registration AA: score-order reading with a consecutive-non-include stop, on new reviews (written before any new review is mined)

Date: 2026-12-05. Origin: exploratory analysis Z in `docs/COMPARISON.md` (K chosen after seeing 14 fresh pools; not a result).

## Question
Does a human who reads records in descending A+B score order and stops after K consecutive non-includes reach high recall at a human share near 10% on reviews not used to choose K?

## Frozen rule (primary)
- Order: descending A+B, where A is the frozen v1 reviewer and B the frozen v3 recall-oriented reviewer (same prompts as pre-registration U), ties broken randomly (seed 0).
- Stop: the human stops after **K = 75** consecutive non-include reads. K is not changed after seeing any new data.
- Secondary (reported, not a pass criterion): K = 100.
- No other filter is applied before ordering (no both-low exclusion, no third reviewer, no checklist).

## New reviews
- Mined from open-access Europe PMC reviews with a new, fixed topic list (interventional procedures and devices, plus mavacamten/aficamten): drug-coated balloon, TAVI, imaging- and physiology-guided PCI, revascularisation strategy, ablation and pacing, mitral transcatheter repair, hypertrophic cardiomyopathy.
- Selection by the unchanged script 34 rules (at least 5 table-verified PubMed-tagged trials published 2016+, at least 60% of cited PMIDs are trials, title names a post-2010 drug or device from a fixed regex, title not observational/diagnostic/prognostic, never used in any earlier run), seeded random draw of up to 20 reviews, seed 0. The device regex and topic list are fixed in this commit, before mining.
- One AI-written PubMed query per review (same searcher protocol as U), RCT filter, 2016+ window.
- Pool: all table-verified included trials the search retrieves (cap 40) plus a random sample of the other hits (total cap 150, raised from 100 to shrink the weighting of sampled negatives).
- A and B scored on every pooled record by the same two-reviewer protocol as U.

## Evaluation (script 47 method, unchanged)
- Sampled negatives weighted to real-search scale. Recall = includes found before the stop; human share = reads / hits.
- Reported with a bootstrap over reviews.

## Bars (fixed now)
- Bar 1 (recall): pooled recall >= 0.98 at K = 75 (at most 2% of includes lost, point estimate).
- Bar 2 (workload): pooled human share <= 10% of hits at K = 75.
- Both must hold to claim the rule works. If recall holds and share does not, the rule is reported as a recall-safe but heavier policy. Nothing is relaxed after seeing results.

## Stated limits
- Recall is measured, not certified; a stopping heuristic cannot be certified.
- Sampled negatives represent many real hits each (weights up to tens), so stopping points are estimated with noise.
- The pooled share is dominated by large searches; per-review shares are reported.
- Searcher and both reviewers are one model family.
- Records eligible but uncited count as non-includes, so the share is an upper bound on true over-reading.

## Amendment 1 (2026-12-05, before any new review was scored)
The first selection run with the strict "any review listed by any other mining file counts as used" rule left only 6 reviews (about 60 includes), too few to distinguish 98% recall from 95%. Of the 45 mined reviews, only 1 had ever been scored in an earlier run; the rest had merely been listed by earlier mining runs. Because this pre-registration says "never used in any earlier run", "used" is redefined as "actually scored in an earlier run" (pools_*.parquet, k_reviews.json, u_reviews.json, structured_eval2.pkl, adjudication key files), via `--scored-only` in script 34. K = 75, the bars, the topic list, the device regex and every other rule are unchanged. The 6-review first result is disclosed here; no scoring of any new review has taken place.

## Amendment 2 (2026-12-05, before any A/B score exists for the new pools)
The pools are built: 6 reviews, 579 records, 67 includes, real hit counts 241-579 (2,095 total), search recall 1.0 on all six. Because a stop after K = 75 consecutive non-includes costs at least 75 reads whatever the search size, Bar 2 (human share <= 10% of hits) is close to mechanically unreachable on searches this small (75 of 250 hits is already 30%). This was not anticipated when the bar was written. Bar 1 and Bar 2 are unchanged and will be reported as pre-registered. Additionally reported, as size-robust context and not as pass criteria: reads per include, absolute reads per review, and the number of reads beyond the last include found. The pooled share on the earlier 14 reviews (10.6%) was driven by large searches; this test cannot confirm or refute it at that scale.
