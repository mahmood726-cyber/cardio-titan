# Pre-registration U: fresh-review validation of the frozen screening rule (written 2026-12-04, BEFORE any fresh review is selected, pooled or scored)

Goal: obtain the evidence needed for a pooled recall lower bound on cardiology drug RCT reviews that played no part in building the rule, and an honest human-share figure.
## Frozen rule (no changes allowed after selection)
1. Reviewer A (frozen v1 prompt) and reviewer B (v3 prompt), criteria-conditioned on each review's own criteria text (written blind to the included list).
2. Exclude a record iff A < 25 AND B < 25; everything else goes to a human.
3. Reads collapse to one per validated NCT (RESULT/DERIVED reference types). Content links (two-verifier agreement) are candidates only and are not used to exclude.
4. PICO checklist and inclusion-list prior are ranking only, never exclusion.
## Review selection (fixed now, deterministic)
Mining: scripts/33 --drugs2 (data/processed/pmc_reviews_topics4.json), Europe PMC open-access meta-analyses 2019+, drug-name topics listed in DRUGS2.
Eligible: same rules as pre-registration K (scripts/34, MIN_RECENT 5, >= 60% of table-cited PMIDs are trials, title names a post-2010 drug/class, BAD title regex excluded, never used in any earlier run in this project (any file in data/processed pools or outputs), plus: review_id NOT in pmc_reviews_topics3.json / k_reviews.json). Seeded random draw (seed 0) of up to 25.
## Pools
Pool = the review's included trials (table-verified, PubMed-tagged trials) plus negatives built the same way as the earlier pooled-negative design (script 26/29 family); development-pool figures, NOT real-search figures. State which.
## Endpoints and bars (fixed now)
Primary: includes lost to the both-low exclusion, pooled over all fresh reviews, with an exact (Clopper-Pearson) one-sided 95% upper bound on the miss rate. 
- 99% recall claim is made ONLY if the lower bound on recall is >= 99% (this needs about 299 includes with 0 lost, or 459 for 99% confidence; if fewer includes are available the claim is not made and the achieved bound is reported).
- Secondary: human share (records kept and reads after collapse), pooled and per review, with Wilson CIs. The 3% target is NOT a bar; the figure is reported as is.
- Any include lost is reported with its record; the rule is NOT changed afterwards on these reviews (a change is a new pre-registration).
## Compliance
Human verifies includes, disputes and an audit sample. Not claimed: real-search performance, 3% human share.
## Deviations log
Maintained in docs/COMPARISON.md section U.

## Amendment 1 (2026-12-04, after selection under the original rules but BEFORE any fresh review was pooled or scored)
Original rules (scripts/34 --exclude-other-mined, seed 0, n=25) found only 9 eligible reviews (5-47 table-cited PMIDs each; upper bound 162 includes), far short of the ~299 includes needed for a 99% recall claim, and several of the 9 are only loosely cardiology (liver outcomes, beta-cell function, endothelial function). Amendment: the eligibility drug regex additionally accepts P2Y12 / dual antiplatelet / DAPT / ferric carboxymaltose / derisomaltose / intravenous iron / tolvaptan / treprostinil (post-2010 drug classes whose reviews often omit the drug name from the title). All other rules, the BAD title regex, MIN_RECENT 5, the 60% trial share and seed 0 are unchanged. The draw is re-run once under the amended rule; the final list is whatever it returns (up to 25). No outcome data have been seen.
