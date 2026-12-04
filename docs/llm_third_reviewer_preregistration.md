# Pre-registration W: stronger third reviewer on the borderline band (written before any reviewer-C score exists)

Date: 2026-12-04. Baseline: pre-registration U (frozen rule A<25 AND B<25 -> exclude; recall 152/155, lower 95% bound 0.951; real-search non-include share 31.3%).

## Question
Can a stronger reviewer C, run only on kept records where max(A,B) < 60, remove non-includes without losing any further include?

## Frozen design
- Population: records of pools_u kept by rule U with max(A,B) < 60 (186 records, 33 includes; counted from the existing scores, before C).
- Reviewer C: a stronger model (Opus), same review criteria text as A and B, instructed to reject on any design, population or intervention mismatch visible in the abstract, and to score 0-100. No access to labels, A/B scores or other records' scores.
- Rule W: exclude additionally iff C < 25. Everything else stays with a human. Records with max(A,B) >= 60 are untouched.
- Bar 1 (safety, hard): zero additional includes lost. Any lost include fails W.
- Bar 2 (benefit, reported, no pass/fail): change in pool share, real-search non-include share and reads per include, using the script 41 method.
- No threshold tuning after seeing C. One run. Deviations are logged.

## Limits stated in advance
- Same model family as A/B, so errors may correlate.
- Even if W removes every band non-include, the 80+ band (91 non-includes, many probably eligible but uncited) keeps the share far above 3-5%.
- 33 includes in the band give weak evidence of safety; a zero-loss result is not a recall certificate.
