# Pre-registration Y: reviewer E conditioned on each review's own eligibility criteria (written before any reviewer-E score exists)

Date: 2026-12-05. Baselines: rule U; failed W (abstract-only third reviewer) and X (full-evidence reviewer). Both lost includes that the review cited despite stated criteria pointing the other way (e.g. a phase 1 pharmacokinetic study in healthy volunteers cited by a broad semaglutide adverse-effects review). This tests whether the review's real eligibility text fixes that.

## Question
When the reviewer is given the review's own published eligibility criteria (Methods) in place of the abstract-derived criteria, plus all other available evidence, can it remove non-includes without losing includes?

## Frozen design
- Eligibility source: Methods text of each review from Europe PMC OA full text (script 45): only sentences around "eligibility / inclusion criteria / we included / exclusion criteria", cut before Results. Never the included-trial list. This is information a review team has at protocol stage. 12 of 14 reviews yielded text; PMC8364727 and PMC9592305 yielded none and fall back to the abstract-derived criteria (stated, not hidden).
- Population: ALL 444 records kept by rule U, so rule Y is compared directly with U.
- Reviewer E (Opus): sees the review's eligibility text, the abstract-derived criteria, the abstract, and registry or OA-Methods evidence where it exists (same evidence payload as reviewer D). No labels, no A/B/C/D scores.
- Rule Y: exclude if rule U excludes OR E < 25.
- Bar 1 (hard): zero additional includes lost versus rule U. Fail = not adopted.
- Bar 2 (reported): pool share, real-search non-include share, reads per include; per review.
- No threshold tuning, one run, deviations logged. The two failed prior reviewers are not used as features.

## Limits stated in advance
- Same model family as A/B/C/D. A zero-loss result on 152 includes is not a recall certificate.
- Eligibility text of 2 of 14 reviews is unavailable.
- Reviews still cite trials that break their own text; this can only be partly fixed.
- Negatives include eligible but uncited trials, so the non-include share is an upper bound on true over-reading.
