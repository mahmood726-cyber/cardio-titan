# Pre-registration I: two reviewers + adjudicator, rule v2, on FRESH pools (written before reviewer B or the adjudicator sees any record of these pools)

Date: 2026-12-03. Follows pre-registration H, whose result (recall 96.7%, human share 5.6%; pass bar recall >= 98% AND share <= 8% failed on recall) is in docs/COMPARISON.md. Rule v2 is a change made AFTER seeing H's results, so it is tested only on pools that H never used.
Fresh pools: the 10 topic meta-analysis pools of pre-registration G (1,060 records, 116 table-verified positives; reviewer A scores already exist from run G, v1 prompt). These are broad topical pools (easier than real searches): specificity and human share here are optimistic, recall is the primary output.
Routing rule v2 (fixed now): (1) exclude if A < 25 AND B < 25; (2) AI-include if A >= 70 AND B >= 70 (human verifies); (3) otherwise DISPUTED: if max(A, B) >= 70 the record goes straight to a human; the remaining disputed records go to the adjudicator (frozen prompt v4, which already says unsure => include), "include" -> human, "exclude" -> excluded.
Reviewer B: frozen prompt v3, same criteria text, blind. Adjudicator blind to A and B. Same-family models; errors correlated.
Outputs: recall (Wilson 95% CI), human share at 2% prevalence + 0.2% audit, number sent to the adjudicator, misses with their A/B/adjudicator values; also the same rule v2 applied post hoc to pre-registration H's pools (labelled post hoc, because the rule was designed after seeing them).
Pass bar: recall >= 98% AND human share <= 8%; the user's 3% target reported separately. With 116 positives a 98% point estimate still has a wide interval; no claim of 99% will be made.
Not allowed after seeing results: changing thresholds, prompts or the routing and re-running on these pools.
