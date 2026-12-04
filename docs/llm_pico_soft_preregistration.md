# Pre-registration S: softened PICO checklist rule (written 2026-12-04, before computing)

Why: pre-registration R's checklist lost 1/60 includes (GLP1 PMID 38785209, FLOW) because it treated Outcome as a hard element and judged "MACE is a secondary outcome" as "no". The outcome element is the one most often misjudged from an abstract (outcomes may be reported anywhere in a paper). 
Rule S (fixed now): a record is checklist-excludable only if Population, Intervention OR Design is answered 'no' WITH a quoted fact. Outcome and Comparator answers are IGNORED for exclusion (rank only). Unclear never excludes. Final: exclude if both-low OR rule S.
Data: the existing per-record checklist answers from R (264 kept records, five drug reviews); no new AI calls. 
Honest status: this is a post-hoc re-analysis of the same records that exposed the failure, so it is EXPLORATORY and cannot validate itself. No fresh pairs exist in our data (only two GLP-1 reviews). Only a fresh set of reviews can confirm it; until then the rule can rank reads, not exclude without human confirmation.
Bars (same as R, unchanged): includes lost = 0; pooled human-share reduction >= 30% vs both-low baseline. Report per review, and GLP1 (the review that motivated the change) separately from the other four.
