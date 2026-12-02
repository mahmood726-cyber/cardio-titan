# Pre-registration E: reviewer A on REAL author search results (written before any record is screened)

Date: 2026-12-03. Purpose: test the workload claim on the authors' ACTUAL PubMed strategies instead of my broad MeSH-OR proxy pools, answering "are the pools too easy?".
Reviews: PMC meta-analyses whose full text prints a PubMed strategy that cardiotitan.searchstr extracts (balanced, >= 4 field tags), with >= 5 table-verified PubMed-tagged trials, whose real search
(date limited to last included-trial year + 1) returns 100-20,000 hits and retrieves >= 60% of those trials (fail-closed against partial/wrong extractions). 7 reviews qualify (survey: outputs/real_search_survey.csv).
Pools: positives retrieved by the real search (cap 40) + a random sample of the remaining real hits (cap 200 records per review in total), excluding the review's own cited PMIDs from negatives.
Screener: reviewer A (frozen v1 prompt + execution rules), Sonnet, build_criteria text, exclude if score < 25.
Primary outputs: (a) specificity on real-search negatives (pooled, per review, Wilson CI); (b) recall on the retrieved positives; (c) **projected human reads and minutes for each review's ACTUAL search size**
(hits x pass-rate, with the sample's pass-rate applied to the unsampled hits; 20/30/60 s per record, +0.2% audit) and whether each fits one hour.
Caveats stated in advance: some reviews were screened in earlier broad-pool runs (their positives overlap; negatives differ); only 7 reviews; unlabeled eligible trials count as negatives; time per record is an assumption.
Not allowed after seeing results: changing prompt, threshold, extraction rules or sampling and re-running.
