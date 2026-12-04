# Pre-registration N: ClinicalTrials.gov as a screening source (drafted 2026-12-04, NOT yet run)

Question: can structured CT.gov fields alone (no abstract) retrieve the trials a review included, with a workload small enough to cut human share?
Sources: ClinicalTrials.gov only for this arm (local universe data/raw/ctgov_cardio.jsonl, 34,515 cardiology-ancestor registrations; fields: conditions, interventions,
intervention_types, allocation, phases, start/completion, enrollment, has_results, masking, arm_groups, primary outcomes, eligibility, sponsor, pmids). PubMed/MEDLINE stays the second source. WHO ICTRP and ISRCTN are excluded.

Truth: NCTs of review-included trials that carry a VALIDATED link (RESULT/DERIVED reference type): about 100 NCTs in 16 reviews (outputs/structured_eval2.pkl, valid==True, label==1).
Caveat fixed now: truth is limited to included trials that have an NCT; a registry search cannot find trials that were never registered (pre-2005 trials, many non-US). Recall is therefore
reported for registered included trials only, and the share of included trials with a validated NCT is reported next to it (about 30% of records link).

Method (frozen before running):
1. Per review, a blind AI step writes a structured filter from the review's eligibility criteria ONLY (no included list, no abstracts seen): drug/intervention terms, condition terms,
   allowed allocation (RANDOMIZED), date window (start >= review window start), optional phase/masking. Filters are saved and hashed before scoring.
2. Apply the filter to the universe. Hits = candidate registrations.
3. Rule-based pre-filters (the only auto-exclusions): allocation != RANDOMIZED, intervention_type not in the review's allowed types, start before the window. Everything else is a candidate.
4. Reviewer R (criteria + registry fields, A-style 0-100 score) scores candidates; exclusion iff R < 25 AND the structured filter is negative on interventions OR conditions.
5. Candidates are de-duplicated against PubMed records by NCT/PMID so one trial is read once.

Pre-set measures (all with Wilson CIs, reported whatever they are):
 a. Registered-recall: fraction of the ~100 validated included NCTs retrieved by step 2, and surviving step 3-4.
 b. Workload: candidates read per review, and per included trial retrieved.
 c. Combined with PubMed arm: human share and recall of the union, vs PubMed arm alone (23.4% on real+GLP-1 pools).
Pass bars (fixed now): registered-recall after step 4 >= 0.99 with 95% lower bound reported (not required); candidates per review <= PubMed-arm reads for the same review in >= 12 of 16 reviews.
If recall < 0.95 the registry is reported as an adjunct only, not a screening source. Bars are not changed after seeing results.

Compliance: AI proposes, humans verify includes, disputes and an audit sample (RAISE; Cochrane/Campbell/JBI/CEE). Not claimed: 99% lower bound, 3% human share on real searches.
Memory note: universe is 164 MB jsonl; stream it, do not load all fields. Do not restart any killed background job without the user.
