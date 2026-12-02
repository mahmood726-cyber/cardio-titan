# Pre-registration D: reviewer A on NEW table-verified PMC meta-analyses (written before any record is screened)

Date: 2026-12-03. Purpose: narrow the recall confidence interval (pooled so far 434 includes, recall 97.5%, CI 95.5-98.6%) with labels that do not depend on the screener or on my Cochrane resolver.
Reviews: PMC meta-analyses never screened in any earlier run, with >= 5 positives cited in a "characteristics of included studies" table (extract_strict), where >= 60% of cited PMIDs are PubMed-tagged trials
and >= 5 such trials exist (positives need NOT be in my RCT universe). 25 reviews, 2,853 records, 320 includes (scripts/26_build_pmc_strict_pools.py --n-reviews 30 --cap 150 --seed 0; 5 requested reviews were skipped for lack of topical MeSH).
Negatives: random sample of a broad MeSH-OR + RCT-filter PubMed search, excluding every PMID the review cites anywhere.
Screener: reviewer A only (frozen v1 prompt + execution rules: per-record reason, no defaults), Sonnet, criteria = cardiotitan.criteria.build_criteria, exclude if score < 25. (B added ~0.7 points on 137 includes; not worth doubling cost.)
Reported whatever happens: pooled and per-review recall and specificity with Wilson CIs; misses with titles; pooled estimate with all earlier strict-verified runs; human reads per 1,000 records.
Success framing (no goal is claimed in advance): the result either supports or does not support "recall >= 99%" via the lower CI bound. Not allowed after seeing results: changing prompt, threshold or pools and re-running these reviews.
