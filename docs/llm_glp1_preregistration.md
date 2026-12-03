# Pre-registration F: GLP-1 CVOT evidence pack (external project) - written before any record is screened

Date: 2026-12-03. Purpose: an out-of-project test. The pool is the 403 unique PubMed (Ovid MEDLINE) records of the GLP-1 / cardiovascular-outcomes search that the separate glp1-cvot-repro project ran on 2026-11-27 (its `search_medline_ovid_records.csv`; abstracts fetched from PubMed by PMID).
Positives: the primary publications of the pooled trials that have a PMID in that project's `k11_inputs.csv` (ELIXA, LEADER, SUSTAIN-6, EXSCEL, HARMONY, REWIND, PIONEER-6, AMPLITUDE-O, FLOW 38785209); SOUL and SURPASS-CVOT have no PMID in that file and are NOT labelled (not guessed). All other records are negatives (unlabelled eligible reports count against specificity).
Criteria text: the project's own PICO and rules 1-5 (adults with type 2 diabetes at cardiovascular risk; GLP-1 receptor agonist vs placebo; randomised placebo-controlled; >= 1,000 participants and >= 12 months; MACE hazard ratio). Fixed here, not changed after results.
Screener: frozen prompt v1 + execution rules, Sonnet, one reader, no knowledge of labels. Exclude if score < 25 (primary) and < 20 (budget operating point); both fixed now.
Primary outputs: recall of the 9 positives at <25 and <20, number of records scoring >= 25 / >= 20 (human reads), per-positive scores.
Caveats in advance: only 9 positives (a 100% result has a Wilson lower bound ~70%); the search was written after the trials were known (this tests the screener, not the search); small single review; unlabelled eligible trials count as negatives.
Not allowed after seeing results: changing criteria, prompt, thresholds or records, and re-running.
