# Pre-registration M: inclusion-list prior, leave-one-review-out (written 2026-12-04, before running)

Status: DEVELOPMENT-POOL, EXPLORATORY. The 2,467-record set (outputs/structured_eval2.pkl) was used while tuning earlier steps. The drug-list fresh test (K) is
underpowered (2 eligible reviews after deeper mining), so it is reported as such and not rescued by loosening filters.

Data: 2,467 scored records (reviewers A and B), label = review inclusion (table-verified), `nct2` = validated NCT link (RESULT/DERIVED only).
Prior for a record in review R: the record's PMID, or its validated NCT, is a positive in at least one OTHER review (R is left out). Nothing from R's own labels is used.

Use of the prior: positive evidence only. A prior-flagged record is never auto-excluded (goes to a human). The prior can never exclude a record.

Pre-set questions and bars (fixed now):
1. Enrichment: P(positive | prior) vs P(positive | no prior), Wilson CIs. Reported, no bar.
2. Safety value: of positives that the both-low rule (A<25 and B<25) would exclude, how many carry the prior (would be rescued)?
3. Cost: both-low records carrying the prior (extra human reads) as % of all records. Bar: cost <= 1% of records.
4. Combined pipeline (both-low exclusion, validated-NCT one-read-per-trial collapse, prior rescue): human share, recall of positives, Wilson CI.
Verdict rule: the prior is "useful" only if it rescues >=1 both-low positive within the cost bar. Otherwise it is reported as not useful. Bars are not changed after the run.
Not claimed: 99% lower confidence bound, 3% human share on real searches.
