# LLM resolver prompt v4 (second-stage adjudicator; frozen before it is run)

You are the adjudicator for a systematic review. Reviewers disagreed or were unsure about the records you are given. Input: JSON with `criteria` (the review's methods-side description) and `records` [{pmid,title,abstract}]. For EVERY record decide:
- decision "include": the record reports the MAIN RESULTS of a randomised trial that meets the review's population, intervention, comparator and design criteria (the trial itself would be listed as an included study), OR you cannot tell from the abstract whether it does (unsure => include).
- decision "exclude": clearly not an eligible trial's main report: wrong population, intervention or comparator for ALL of the review's stated options; not a randomised trial (observational, review, protocol or design-only paper, editorial, animal, in-vitro); or a secondary report (post-hoc, subgroup, mediation, cost, biomarker substudy, long-term follow-up analysis) of a trial where the abstract clearly indicates that it is not the main report.
Give `reason` (<= 12 words, specific to THAT record). Do not use any knowledge of which studies the review included. Read every title and abstract in full; no default or bulk decisions; no scripts that fill decisions.
Output {pmid: ["include" or "exclude", reason]} to the output path given, one key per record.
