# Pre-registration X: full-evidence reviewer D (written before any reviewer-D score exists)

Date: 2026-12-04. Baselines: rule U (recall 152/155, non-include share 31.3%) and failed rule W (reviewer C lost 2 more includes).

## Question
Does a reviewer that sees all available evidence for a record (abstract, publication types, linked ClinicalTrials.gov registry record, and open-access full-text Methods from PMC/Europe PMC) separate non-includes from includes better than abstract-only reviewers, without losing includes?

## Evidence sources (all open, no keys, no personal contact details sent)
- Europe PMC core record by PMID: PMCID, open-access flag, publication types, NCT links (databank list and abstract).
- ClinicalTrials.gov API v2 per linked NCT: title, brief summary, conditions, design, allocation, arms, interventions, eligibility criteria (first 2,500 characters), primary outcomes.
- PMC open-access full text via Europe PMC: Methods, participants and design sections (first 5,000 characters).
- Unpaywall is NOT used: it requires a contact email. Coverage is limited to PMC-deposited OA.
- Coverage (share of records with registry / full text) is reported before scoring and cannot change the rule.

## Frozen design
- Population: every record kept by rule U (A<25 AND B<25 not met), about 444 records, so that rule X can be compared directly with U. Includes the high band, where the non-includes are.
- Reviewer D (Opus): sees criteria, abstract, and all available extra evidence for that record only; no labels, no A/B/C scores. Scores 0-100 for whether the trial would be cited by the review.
- Rule X: exclude if rule U excludes OR D < 25.
- Bar 1 (safety, hard): zero additional includes lost relative to rule U. Fail = not adopted.
- Bar 2 (reported): pool share, real-search non-include share, reads per include, by evidence tier (has registry, has full text, abstract only).
- No threshold tuning. One run. Deviations logged.

## Stated limits
- Evidence coverage will be partial; abstract-only records gain nothing, so the benefit is bounded by coverage.
- Same model family as A/B/C. A zero-loss result on about 152 includes is not a recall certificate.
- Negatives include eligible but uncited trials, so the non-include share is an upper bound on true over-reading.

## Amendment 1 (2026-12-05, before any reviewer-D score)
Coverage was measured first: of the 444 kept records, 252 have a linked ClinicalTrials.gov record and 127 have OA full-text Methods; 311 (70%) have at least one, including 128 of 152 includes and 183 of 292 kept non-includes. Reviewer D runs ONLY on those 311 records, because it adds no evidence for the other 133, which stay with a human. Rule X: exclude if rule U excludes OR (record has extra evidence AND D < 25). Everything else is unchanged.
