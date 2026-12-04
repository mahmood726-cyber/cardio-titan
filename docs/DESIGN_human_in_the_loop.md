# Human-in-the-loop screening design for cardiology interventional RCT reviews (what is supported, what is not)

All numbers are from development pools (exploratory; see docs/COMPARISON.md sections M-S). Pre-registered bars were never relaxed; failures are reported.

## Pipeline
1. Search: PubMed (review's own strategy) and, as a supplement only, ClinicalTrials.gov linked records. The registry alone is not a search source (recall 0.719 vs target 0.95).
2. Two frozen AI reviewers score each record against the review criteria (A frozen v1, B v3). Exclude only if BOTH score < 25; everything else goes to a human. No AI adjudicator (rejected).
3. Study-level collapse: records sharing a validated NCT (RESULT/DERIVED references) are read once. Content-based links (two-verifier agreement) are candidates only; any exclusion that depends on one needs human confirmation.
4. Ranking aids (never exclusion): inclusion-list prior from other reviews (about 6x enrichment, rescued 0), PICO checklist (rank only; strict rule lost 1/60 includes, softened rule 0/60 but only a 19.7% cut and post hoc).
5. Humans: read every kept study, confirm any link-based exclusion, resolve disputes, and audit a sample of AI exclusions. This matches Cochrane/RAISE expectations (human oversight, validation, transparent reporting).

## Where it stands
- Human share on the five drug reviews: about 15% of records (reads), 0 includes lost under the safe rules; the 3% target is NOT met (about 5x over).
- 99% recall lower confidence bound: NOT demonstrated. Fresh-pool validation of the combined pipeline: not possible with current data (only 2 eligible GLP-1 reviews).
- Not covered: mavacamten (no review in data).
- Real-search shares differ from pool-based development figures.

## To reach 3%
Needs (a) fresh reviews to validate a rule that safely excludes the on-topic non-included trials (the remaining reads), or (b) accepting a documented, human-audited exclusion rule with a stated recall risk. Neither is claimed here.
