# How CardioTitan compares (honest, 2026-12-03)

**Workflow evaluated:** AI first pass auto-excludes records scoring below 25; a human second reviewer screens only the records the AI passes.
All CardioTitan numbers are from the one pre-registered sealed run (24 cardiology reviews, 1,034 sampled records, 252 included trials). Caveats at the bottom.

| System / setting | Recall (sensitivity) | Specificity / workload | Notes & source |
|---|---|---|---|
| **CardioTitan Claude screener, 1st pass + human on AI-includes** | **96.8%** pooled (8/252 missed); true value plausibly 96.8-98.4% | **69.6%** of negatives excluded; **~15%** of all records reach a human (projected at real pool sizes) | proxy pools, noisy labels; goal of 99% not met |
| CardioTitan lexical + MedCPT model | 100% but only because it excludes ~nothing | 0.02% excluded | not useful alone |
| TITAN-SR (BERT ensemble) | ~99% (threshold choice) | **median specificity ~90.2% at 99% recall** over 3,434 test reviews; AUC 0.976 (unverified, snippet-level) | [PubMed 42767575](https://pubmed.ncbi.nlm.nih.gov/42767575/); different, larger, real search pools, general medicine |
| Single human reviewer | **86.6%** (13% missed) in a crowd RCT; ~9-11% missed retrospectively; pooled median 5% missed (range 0-58%) | ~100% of records screened by that person | [Gartlehner 2020 via RTI](https://www.rti.org/publication/single-reviewer-abstract-screening-missed-13-percent-relevant-studies), [Waffenschmidt 2019](https://link.springer.com/article/10.1186/s12874-019-0782-0) |
| Dual human reviewers | 97.5% (3% missed) | 2x reviewer time | same sources |
| LLM / LLM-ensemble screeners (literature) | most >95%, "none consistently reach 99%" | ensembles raise sensitivity but add false positives | [LLM ensembles, PMC12012331](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12012331/), [Optimal LLMs, PMC12657656](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12657656/), [review, SciTePress 2025](https://scitepress.org/publishedPapers/2025/135629/pdf/index.html) |
| Hybrid ML/LLM and small trained LM (literature) | 95.3% (hybrid); >95% avg (small LM) | 95% / >70% specificity | [TUM thesis](https://www.cs.cit.tum.de/fileadmin/w00cfj/sebis/_my_direct_uploads/260128_Salonico_Thesis.pdf), [dataset paper PMC12527522](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12527522/) |

## Reading it
- **Against humans:** a first-pass recall of 96.8% sits above single-reviewer screening (86.6%, or 91-95% in other studies) and just under dual screening (97.5%), while the second reviewer only reads about 15% of the records. That is the defensible claim. It is *not* "99% screened by AI".
- **Against TITAN-SR:** on its own published numbers (about 90% specificity at 99% recall) TITAN-SR is better than CardioTitan (about 70% specificity at 96.8% recall). The two are not directly comparable (different pools, labels, and reviews), but nothing here shows CardioTitan beats it.
- **Against other LLM screeners:** CardioTitan is in the same class (recall mid-90s). It did not reach the 99% that the literature says is rarely met.
- **What is distinctive:** cardiology-only scope, a stored universe of 24,898 CT.gov interventional RCTs with PICO, and a pre-registered, leakage-guarded evaluation.

## Caveats
1. Negatives are topical PubMed pools, not real search results; they contain unlabeled eligible trials, so specificity is a lower bound.
2. Positives came from meta-analysis tables and author-year matches. Of the 8 "missed" includes, 4 are confirmed in their review's own characteristics table (real misses); 3 belong to reviews with no such table (unverified); 1 is a Cochrane author-year match.
3. Human share is projected, not measured on real search results. The sealed set is 24 reviews / 13 clusters, below the pre-registered bar of 30. The Cohen gold pools were never scored.
4. Human miss rates come from other review types and reviewers; they are context, not a head-to-head with CardioTitan.
5. The TITAN-SR figures are from snippets and are unverified.

## Human-time budget: can total human work be under one hour?
Assumptions: 2% of records are includes (Cochrane-typical 1-3%); a human decision on an AI-passed record takes 20-60 s with the AI score/reason shown;
human reads every AI-passed record plus a 0.2% audit sample. Specificity/recall are the pooled sealed-run values at each score threshold.

| AI excludes if score < | Recall | Specificity | Human reads | Largest search that fits in 1 h (20 s / 30 s / 60 s per record) |
|---|---|---|---|---|
| 25 (pre-registered) | 96.8% | 69.6% | 32% of records | 563 / 375 / 188 records |
| 40 | 94.0% | 80.9% | 21% | 867 / 578 / 289 |
| 50 | 88.1% | 87.0% | 15% | 1,221 / 814 / 407 |
| 70 | 78.2% | 94.5% | 7% | 2,517 / 1,678 / 839 |
| 90 | 48.8% | 98.1% | 3% | 5,890 / 3,927 / 1,963 |

- A 3,000-record search fits in one hour at 20 s/record only if specificity is >= ~96% at ~97% recall. CardioTitan has 70%.
- At the pre-registered threshold a 1,000-record search costs ~1.8-2.7 human hours, 5,000 records ~9-13 hours.
- The "projected human share ~15%" in the sealed report was computed at the corpus's own (mostly small) pool sizes; the table above assumes a uniform 2% include rate and
  gives ~32%. Real workload lies between, and depends on the review.
- Raising the threshold cuts human time but loses recall quickly (88% at threshold 50): there is no setting that gives both < 1 hour and high recall for a typical search.

## RAISE (Cochrane / Campbell / JBI / CEE) - what it implies for this tool
Sources: [joint position statement (v2.1, 2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12594113/); [Cochrane Rapid Reviews Methods Group](https://pmc.ncbi.nlm.nih.gov/articles/PMC12644243).
I could not open RAISE papers 2 and 3 (building/evaluating and selecting/using tools), so item-level checklists below are NOT verified against them.
- AI must be used with **human oversight** and the researcher stays accountable; any AI use that makes or suggests judgments must be **reported in full**.
  The Rapid Reviews Methods Group says no step should be *fully automated* by AI. Acceptable validation standards for screening tools are still described as open.
- Therefore a design with **no human** (pure 99%-AI screening) does not fit current RAISE/Cochrane positions, whatever its accuracy.
- Where CardioTitan stands: human second review of AI-passed records (oversight: yes); full reporting via the pre-registration and sealed-run report (transparency: yes);
  validation on held-out reviews (partial: 24 reviews, proxy negatives, no real search pools, no clinician adjudication); a 0.2% audit sample is too small to validate misses.
- A cited review of AI screening reported incorrect inclusion decisions of 0-29% (median 10%); CardioTitan's measured miss rate (3.2% of includes) is within that range.

## Target implied by the user's search sizes (user, 2026-12-03: cardiology searches run 100-5,000 records, usually ~1,000; total human work < 1 hour)
Human budget = 3,600 s / (20-30 s per record) = 120-180 records. For a typical 1,000-record search (~20 includes):

| Search size | Records a human may read | Specificity needed at ~97% recall |
|---|---|---|
| 100 | all of them | no AI needed within one hour |
| 1,000 (typical) | 120-180 (12-18%) | **~84-90%** (CardioTitan now: 70%) |
| 5,000 | 120-180 (2.4-3.6%) | **~97%** |

So the v2 screener's concrete bar for the typical case is specificity >= ~84% (20 s/record) to ~90% (30 s/record) while keeping recall near 97%.

## Sealed run on realistic search-like pools (pre-registered B; run once; 2026-12-03)
24 sealed reviews, 2,682 records (267 includes, 2,415 negatives), Claude (Sonnet) screener, prompt v1, AI excludes if score < 25. Pools = broad MeSH-OR + RCT-filter PubMed search (random 150-record sample, verified positives guaranteed present).

| Metric | Result |
|---|---|
| Recall (pooled) | **97.75%** (95% CI 95.2-99.0%); 6 of 267 includes missed; macro 98.2%; 20 of 24 reviews >= 95% |
| Specificity (pooled) | **99.1%** (95% CI 98.6-99.4%) |
| Human reads per 1,000-record search (2% includes, +0.2% audit) | **~30 records**: 10 min at 20 s, 15 min at 30 s, 30 min at 60 s per record |
| Per-review spread of human reads per 1,000 | median 30, IQR 22-33, max 63 |
| One-hour goal (recall >= 97% and <= 60 min at 20 s) | **met** |
| 99%-recall goal | **not met** (97.75%; the CI upper bound just reaches 99.0%) |

Caveats that matter:
1. **The pools may be easier than a librarian-built search.** A broad OR of three MeSH terms returns thousands of loosely related records; a random 150-record sample is mostly off-topic, which is easy to exclude.
   On the earlier tight *topical* pools the same screener excluded only 70% of negatives (recall 96.8%). A real focused search sits somewhere between, so ~30 human reads per 1,000 is optimistic;
   the 4-review dev run on the same construction gave ~148 reads per 1,000 (49 min at 20 s), driven by one broad Cochrane review (statins for VTE) that excluded only 54% of negatives.
2. **Criteria-text bug (disclosed):** in 17 of 24 sealed reviews (and 2 of 4 dev reviews) the criteria shown to the screener still contained the review's Results (effect sizes, trial counts), because the
   builder only stripped *labeled* sections and many PMC abstracts are single-line HTML. It leaks aggregate findings, not which trials were included. Fixed afterwards in `cardiotitan/criteria.py` (0 of 88 reviews now show effect sizes); effect on the result not yet quantified.
3. Negatives include unlabeled eligible trials (specificity is a lower bound); positives carry some label noise (4 of 6 misses are confirmed real misses in their review's own table, e.g. colchicine and network-meta nodes).
4. 24 reviews (13 independent clusters), 267 includes: wide uncertainty; sealed set below the pre-registered bar of 30 reviews; the same sealed reviews were already used once (topical-pool run), so this is a second look disclosed as such.
5. Human time per record (20-60 s) and the 2% include rate are assumptions, not measurements.

### Integrity checks on the sealed realistic run (post-hoc, 2026-12-03)
1. **Bulk labelling.** In 36 of 77 batches >=60% of records share one identical score and reason (e.g. score 1, "not af exercise rehabilitation"): 1,097 of 2,682 records (41%), consistent with agents assigning one label to obviously
   off-topic records instead of writing 40 separate judgments. Agents reported reading every abstract, which I cannot verify. Where this matters: it sits almost entirely on negatives (1,096 of 1,097); only 1 of 267 includes is
   bulk-labelled (a missed one), and all 261 caught includes carry specific per-record reasons. Specificity on only the 1,319 individually-judged negatives is **98.3%** (22 passed to a human), which gives **~38 human reads per 1,000**
   (about 13 min at 20 s per record), not 30. Use 38.
2. **Criteria leakage (Results text in the criteria of 17/24 sealed reviews)** had no material effect: on the 5 reviews of a fixed-rule sensitivity sample whose agent did not default scores (572 records, 43 includes),
   leaky vs clean criteria gave identical recall (97.7%, 1/43 missed both) and specificity 99.4% vs 99.2%. Three of the 8 sampled reviews were unusable because their agent filled unscored records with a default score of 2.
3. **Process lesson:** parallel screening agents sometimes defaulted or bulk-labelled records. Future runs should require a distinct, non-empty reason per record and reject outputs where >60% of a batch shares one (score, reason).

## Fresh-review A/B test (pre-registration C; run once; 2026-12-03)
20 reviews never screened before (2,328 records, 179 includes); reviewer A = frozen v1 prompt, reviewer B = recall-oriented v3 prompt, identical inputs; exclude if score < 25; union = exclude only if both exclude.
Quality check passed (no batch >7% identical reasons; per-record reasons required).

| | Recall (95% CI), all labels | Missed | Specificity | Human reads / 1,000 records |
|---|---|---|---|---|
| A | **91.6%** (86.6-94.9) | 15 | 98.4% | ~36 (12 min @20 s) |
| B | 92.7% (88.0-95.7) | 13 | 98.0% | ~41 |
| A or B | 92.7% | 13 | 97.8% | ~42 (14 min @20 s) |

**Pre-registered success (union recall >= 99% AND <= 60 min @20 s): NOT met** (recall 92.7%; time is fine). B agrees with A on 99.2% of decisions, so the second reviewer rescued only 2 of 15 misses.

**Why recall looks lower here, and what it does and does not show (post-hoc):** 9 of the 13 union misses are in one Cochrane review (CD005566) and are *not corticosteroid trials* (e.g. high-MUFA diet and cholesterol, ephedrine in caesarean anaesthesia,
telmisartan P-wave dispersion, pacemaker fallback algorithm): the author-year label resolver matched the wrong papers, i.e. label errors. One more miss is a deep-learning aneurysm-reading study cited in a PMC table. Stratifying by how positives were labelled:

| Positives labelled by | Includes | A recall | A-or-B recall |
|---|---|---|---|
| PMC characteristics tables (independent of the screener), fresh | 137 | 97.1% (92.7-98.9) | 97.8% (93.8-99.3) |
| PMC characteristics tables, sealed run | 212 | 98.6% (95.9-99.5) | n/a |
| **PMC-table-verified, pooled (37 reviews)** | **349** | **98.0% (95.9-99.0)** | |
| Cochrane author-year resolver, fresh | 42 | 73.8% | 76.2% |
| Cochrane author-year resolver, sealed | 55 | 96.4% | n/a |

Specificity on the pooled PMC-verified pools: 98.65%. Conclusions: (1) the best defensible recall estimate is ~98% (CI 95.9-99.0%), not 99%; (2) the Cochrane resolver labels are unreliable and should not be used as ground truth without a stricter match;
(3) the recall-oriented second reviewer adds ~0.7 point (1 of 137 includes), which is not distinguishable from zero; (4) the remaining real misses are trials whose eligibility rests on context outside the abstract-level criteria
(acute colchicine studies, secondary analyses of HF trials, an open-label extension).
The stratification was defined after seeing the misses and is exploratory; the pre-registered primary result is the first table.

### Step 1 follow-up: strict Cochrane label rule (post-hoc, screener-independent; scripts/25)
Keep a Cochrane (author-year) positive only if its resolver match score >= 7.5 (exact year + first author + RCT type + >= 1 shared MeSH). Dropped 12 of 97 Cochrane positives (11 in CD005566); the rule is conservative and also dropped a few genuine corticosteroid trials.
Re-scored (existing screener outputs, no new LLM calls): sealed A recall 98.5% (96.2-99.4), fresh A 95.8% (91.7-98.0), fresh B 97.0% (93.2-98.7), fresh A-or-B 97.0%, **pooled 44 reviews, 434 includes, A: 97.5% (95.5-98.6)**, specificity ~98.4-99.2%.

## New table-verified PMC reviews (pre-registration D; reviewer A only; run once; 2026-12-03)
25 never-screened PMC meta-analyses; positives = PubMed-tagged trials cited in each review's "characteristics of included studies" table (screener-independent; need not be in my RCT universe); 2,853 records, 320 includes, 2,533 negatives
(broad MeSH-OR + RCT-filter search samples, review-cited PMIDs excluded). Quality check passed (no bulk-labelled batches).

| | Result |
|---|---|
| Recall | **99.06%** (95% CI 97.3-99.7%); 3 of 320 missed (POINT clopidogrel+aspirin in minor stroke; New Nordic Diet weight/BP; interval cycling in older adults) |
| Specificity | 98.9% (CI 98.5-99.3%) |
| Human reads per 1,000 records (2% includes, +0.2% audit) | ~32 = 11 min @20 s, 16 min @30 s |
| Reviews with recall >= 95% | 22 of 25 |

**Pooled with every earlier strict-verified run** (sealed realistic + fresh A + this run; 754 includes, 14 missed): recall **98.1% (95% CI 96.9-98.9%)**. The lower bound is below 99%, so **99% recall is still not supported**, although one run (this one) reached it.
The spread across runs (95.8% to 99.1%) is wider than the within-run intervals suggest, i.e. performance depends on the review mix. Pools remain broad-search samples, which are probably easier than a librarian-built search (see caveat 1 above).

## Validation on the authors' REAL PubMed searches (pre-registration E; run once; 2026-12-03) - SUPERSEDES the broad-pool workload estimates above
7 PMC meta-analyses whose full text prints an extractable PubMed strategy; real result sets of 256 to 8,369 records (search recall of the review's table-verified trials 0.77-1.00). Reviewer A, exclude if score < 25; random sample of 100-200 records per real result set.

| Measure | Result |
|---|---|
| Recall on retrieved includes | **98.8%** (95% CI 93.5-99.8%); 1 of 83 missed (an EEG-oscillation anesthesia paper in a cardiac-surgery delirium review) |
| Specificity on real-search negatives | **84.4%** (CI 81.9-86.6%), per review 66.9% to 94.7% |
| Projected human work at each review's ACTUAL search size, 20 s per record | 10, 33, 57, 70, 131, 154, 180 min (median **70 min**); **3 of 7 searches fit one hour** (2 of 7 at 30 s) |

Corrections this implies:
- The earlier "~30-42 human reads per 1,000 records (12-15 min)" came from broad MeSH-OR sample pools, which are far easier than real searches (specificity ~98-99% there vs ~84% here). **For real searches the realistic figure is ~175 reads per 1,000
  records at the pre-registered threshold (~58 min at 20 s, ~88 min at 30 s)**, with large variation by review (67-95% specificity).
- The one-hour budget is therefore met only for smaller or easier searches (about <=800-1,000 records at 20 s per record), not generally; searches of several thousand records need roughly 2-3 hours at the current operating point.
- Exploratory (same 83 includes, descriptive only, not a tuned choice): threshold < 15 / 25 / 35 / 50 / 65 / 80 gives recall 100 / 98.8 / 97.6 / 94.0 / 89.2 / 85.5 % and specificity 78.2 / 84.4 / 90.0 / 94.8 / 97.2 / 98.7 %,
  i.e. ~236 / 175 / 119 / 72 / 47 / 32 human reads per 1,000 records. Every reduction in human time costs recall; there is no setting that meets both 99% recall and one hour on a 1,000-record real search.
- Compared with TITAN-SR's reported ~90% specificity at 99% recall (unverified, different pools), CardioTitan on real searches sits at ~84% specificity at ~98.8% recall (wide CI): same class, not better.
Caveats: 7 reviews; some of their trials were screened in earlier runs (negatives differ); unlabeled eligible trials count as negatives; time per record is an assumption; 1 miss in 83 gives a wide recall interval.

## Two-hour human budget (user, 2026-12-03: "two hours is still fine") - budgeted screening policy
The screener scores every record of a search, so the number of records passing any threshold is known without labels. **Budgeted screening**: pick the LOWEST threshold (= highest recall) whose pass count fits the reading budget
(`cardiotitan.operating.choose_budget_threshold`; budget = minutes x 60 / seconds-per-record). Recall by threshold, PMC table-verified positives pooled over all realistic runs (752 includes; thresholds read off the pooled curve AFTER seeing it, so optimistic):

| Exclude if score < | Recall, all runs | Real-search recall (83 includes) | Median human min on the 7 real searches @20 s | Real searches fitting 2 h @20 s / @30 s |
|---|---|---|---|---|
| 10 | 99.5% (4/752 missed) | 100% | 161 | 3/7 / 2/7 |
| 15 | 99.3% (5/752) | 100% | 116 | 4/7 / 3/7 |
| **20** | **99.1% (7/752)** | 100% | 86 | 4/7 / 3/7 |
| 25 | 98.5% (11/752) | 98.8% | 70 | 4/7 / 4/7 |
| 30 | 98.3% (13/752) | 98.8% | 50 | 6/7 / 5/7 |
| 35 | 97.3% (20/752) | 97.6% | 45 | 6/7 / 6/7 |

Held-out check of the choice itself (threshold fixed on sealed + fresh runs, evaluated on the new-PMC + real-search runs, `scripts/32_threshold_transfer.py`): the 99%-on-dev rule picks score < 5 (dev recall 99.4%), which gives test recall 100% (0 of 403)
but a median of 227 min on real searches, i.e. it is too expensive; at score < 20 dev recall was 98.6% and test recall 99.5% (2 of 403 missed).
What the two-hour budget buys: threshold ~20 (recall ~99.1%, 95% CI roughly 98.1-99.5%) for searches up to about 2,000 records at 20 s per record (about 1,400 at 30 s); larger searches (3,000-8,000 records) need threshold 30-35 (recall ~97-98%).
Per-search specificity varies from 67% to 95%, so the budget rule (not a fixed threshold) should be used. Still not demonstrated: a 99% lower confidence bound.

## Human adjudication of the 18 screener "misses" (one reader, blind)

The 18 positives scored < 25 across the realistic runs (11 from PMC characteristics tables, 7 from Cochrane author-year matches) were shown, with the review criteria and without scores or labels, to one human reader (Y/N/U). An earlier export with every row marked Y was discarded as unusable. An AI reader judged the same 18 independently of the key.

| | Result |
|---|---|
| Judged not eligible (N) | 17 of 18 (all 7 Cochrane, 10 of 11 PMC) |
| Judged eligible (Y) | 1 of 18 (PMID 24664189, score 20) |
| Human vs AI reader | agreed on 17 of 18 |

Two recall figures follow and should not be mixed: against the review authors' own inclusion list recall is ~98.5% at score < 25 (11/752 missed); against the reader's eligibility judgement from the abstract it is ~99.9% (1/752 missed). The gap is trials the authors included for reasons not visible in the abstract, or label error (Cochrane resolver errors were already known for CD005566), or criteria text truncated to 1,800 characters in the sheet. One reader, 18 trials: this supports but does not prove 99% recall, and says nothing about specificity (the 70 high-scored "negatives" are adjudicated separately). The first export of all-Y answers and the AI reader's answers are local-only (outputs/ is gitignored).

## External test on the GLP-1 CVOT project's own MEDLINE search (pre-registration F, `docs/llm_glp1_preregistration.md`)

Pool: the 403 unique records of the separate glp1-cvot-repro project's Ovid MEDLINE search (2026-11-27). Positives: 9 primary reports of its pooled trials that have a PMID in its inputs file (ELIXA, LEADER, SUSTAIN-6, EXSCEL, HARMONY, REWIND, PIONEER-6, AMPLITUDE-O, FLOW); SOUL and SURPASS-CVOT have no PMID there and are unlabelled. Criteria text = that project's own PICO and eligibility rules, fixed before screening. Frozen v1 prompt, one Sonnet reader, thresholds fixed in advance. No distinct-reason or bulk-score problems (all 403 reasons distinct).

| Exclude if score < | Positives missed | Recall (95% Wilson) | Records passed (human reads) | Specificity |
|---|---|---|---|---|
| 25 | 0 / 9 | 100% (70-100%) | 130 / 403 | 69.3% |
| 20 | 0 / 9 | 100% (70-100%) | 145 / 403 | 65.5% |

Lowest positive score: FLOW 70 (a kidney trial with MACE secondary); the other eight scored 95-97. Reading 130 records is about 43 min at 20 s per record. Specificity is lower than on the authors' searches because this pool is topical: most negatives are secondary analyses, post-hoc reports and design papers of the same trials, which the screener passes to full text by design (and unlabelled eligible reports count as negatives). Limits: only 9 positives (a 9/9 result cannot support a 99% lower bound), one review, the search was written after the trials were known (this tests the screener, not the search), one reader. It is consistent with, and does not add much beyond, the pooled results above.

## External test on 10 recent topic meta-analyses (pre-registration G, `docs/llm_topics_preregistration.md`)

Reviews (2024-2026, open access, positives from characteristics tables verified as PubMed trials): 2 SGLT2/finerenone, 3 PCSK9/inclisiran/LDL, 5 colchicine (2 of them stroke). TAVI: no qualifying RCT meta-analysis was found (they pool observational comparisons), so TAVI is not tested. 1,060 records, 116 positives, all 1,060 reasons distinct (no bulk scoring). Frozen v1 prompt, one Sonnet reader, thresholds fixed beforehand.

| Exclude if score < | Missed | Recall (95% Wilson) | Passed | Specificity |
|---|---|---|---|---|
| 25 | 1 / 116 | 99.1% (95.3-99.8%) | 126 / 1,060 | 98.8% |
| 20 | 1 / 116 | 99.1% (95.3-99.8%) | 128 / 1,060 | 98.6% |

The single miss (score 15) is PMID 32245746, dapagliflozin and left-ventricular remodelling, cited by the SGLT2/finerenone/RAS network meta-analysis PMC13219348; the screener read it as outside that review's population. Next-lowest positives scored 30-45. Specificity is optimistic: these are broad topical pools (none of the reviews printed an extractable PubMed strategy), so do not use it to size human workload. Adding these 116 to the earlier 752 PMC-verified positives gives roughly 98.6% recall at < 25 (12/868 missed) and 99.1% at < 20 (8/868), unchanged in substance. A 99% lower confidence bound is still not demonstrated.

## Human share versus recall (all runs pooled; target stated by the user: at most 3% of the work left to humans)

877 PMC-table-verified positive rows over 10,233 scored records (sealed, fresh, pmc_strict, real-search, GLP-1, topic runs); the "realistic" columns use only the authors' real searches and the GLP-1 search (92 positives, 1,315 negatives). Human share = records at or above the threshold per 100 screened, at 2% prevalence (human reading everything the screener passes).

| Exclude if score < | Recall, all runs | Recall, realistic | Human share (realistic) |
|---|---|---|---|
| 20 | 99.1% | 100% (0/92) | 25.0% |
| 25 | 98.6% | 98.9% | 21.7% |
| 30 | 98.4% | 98.9% | 17.9% |
| 35 | 97.5% | 97.8% | 15.1% |
| 50 | 90.8% | 94.6% | 8.2% |
| 70 | 79.5% | 90.2% | 3.8% |
| 80 | 73.2% | 85.9% | 2.9% |

Reading: with one AI score and a human reading everything above a cut, a 3% human share costs 14-27% recall; ~99% recall needs a 20-25% share. The 3% target is not met by this design; closing the gap needs the 25-70 score band (about 18% of records, holding ~20% of the includes) to be resolved without a human, which has NOT been tested. Filter check: all 707 distinct positive PMIDs are retrieved by the Cochrane sensitivity-maximising MEDLINE RCT filter (with NOT animals-only), but positives were selected as PubMed-tagged trials, so this is circular and not a sensitivity estimate (published sensitivity ~0.96, Cochrane Handbook ch. 4; JMLA 2020).

## Two reviewers + adjudicator (pre-registration H, `docs/llm_dual_preregistration.md`): result

Pools: 7 real-search reviews + the GLP-1 MEDLINE search (1,407 records, 92 table-verified positives). Reviewer A (v1) and reviewer B (v3) scored every record blind; records with A < 25 and B < 25 were excluded, A >= 70 and B >= 70 were AI-included (human verifies), the other 357 went to the adjudicator (v4, blind to scores). Routing: 942 excluded (0 positives), 108 AI-included (83 positives), 357 disputed (9 positives). Adjudicator: 6 of 9 disputed positives kept, 3 excluded; of 348 disputed negatives it passed 21.

| Scheme | Positives missed | Recall | Human share (2% prevalence + 0.2% audit) |
|---|---|---|---|
| A < 25 alone | 1 / 92 | 98.9% | 21.7% |
| B < 25 alone | 0 / 92 | 100% | 28.4% |
| A or B >= 25 (all disputed to a human) | 0 / 92 | 100% | 30.0% |
| **Two reviewers + adjudicator (pre-registered)** | **3 / 92** | **96.7% (95% CI 90.8-98.9%)** | **5.6%** |

Pre-registered pass bar: recall >= 98% AND human share <= 8%. Share passed; **recall failed (96.7%)**, so the scheme did not pass, and the user's 3% target was not met (5.6%). The 3 adjudicator misses (PMIDs 34711976 [A 35, B 90], 39921932 [A 22, B 50], 34184544 [A 30, B 45]) were all disputed positives the adjudicator excluded; one had reviewer B at 90. Deviation to report: one adjudicator reader applied one review's own broader design criteria (observational accepted) instead of the prompt's randomised-only wording on two batches. Not run post hoc (would need a new pre-registration and fresh pools): routing disputed records with B >= 70 to humans, or treating adjudicator uncertainty as human.

## Rule v2 on fresh pools (pre-registration I, `docs/llm_dual2_preregistration.md`): result

Fresh pools = the 10 topic meta-analysis pools of run G (1,060 records, 116 positives; broad topical pools, easier than real searches). Reviewer B and the adjudicator blind, rule v2 as pre-registered (disputed with max(A,B) >= 70 -> human; other disputed -> adjudicator).

| | Missed | Recall (95% Wilson) | Human share (2% prevalence + 0.2% audit) |
|---|---|---|---|
| **Rule v2 (pre-registered)** | **7 / 116** | **93.97% (88.1-97.0%)** | **2.6%** |
| Post hoc: rule v2 on the earlier real-search + GLP-1 pools | 2 / 92 | 97.8% (92.4-99.4%) | 15.4% |

Pass bar (recall >= 98% AND share <= 8%): **not met** - recall fails; the share (2.6%) meets even the user's 3% target on these easy pools, but with recall 94% that is not a usable result. Six of the seven misses were disputed positives the adjudicator excluded (it excluded 6 of 12 disputed positives); one was excluded by both reviewers (A 15, B 24). The adjudicator stage is the failing component in both experiments (3/9 then 6/12 disputed positives wrongly excluded). Deviations to report: two reviewer-B readers saw abstracts truncated to ~800-1,700 characters and part of the criteria text in some batches instead of full text. Conclusion: no AI-only adjudication of disputed records; the safe configuration found is both-reviewers-low exclusion with everything else to a human: recall 100% (0/92) on real-search + GLP-1 pools at ~30% human share, and 99.1% (1/116) on the fresh broad pools at about 4% human share (post hoc computation from the same scores). The 3% target is reachable only on easy broad pools, not on real searches.

## Exploratory (post hoc, same pools): structured-field auto-exclusion on top of the both-low rule

On the 465 records a human would read under both-reviewers-low exclusion (real-search + GLP-1 pools, 92 positives): auto-excluding records whose PubMed publication type is review/meta-analysis/editorial/letter/comment/observational/protocol (26 of 373 negatives, 0 of 92 positives) or whose title signals a design paper or secondary report (rationale and design, protocol, post hoc, subgroup, sub-analysis, extension, cost-effectiveness; 97 of 373 negatives, 1 of 92 positives: a sub-analysis cited by a review) cut the human share from 30.0% to 22.2% at recall 98.9% (1 of 92 missed). Rules were written before looking but evaluated on these same pools, so this is exploratory, not a result; it needs its own pre-registration and fresh pools. Not yet tested: grouping reports by NCT number into studies (Cochrane works at study level) and using ClinicalTrials.gov reference types (result / derived / background) to pick the main report.

## Exploratory (development pools, `scripts/35_structured_eval.py`): structured fields and study-level linking

Pools: real-search + GLP-1 (92 positives) and the fresh topic pools (116 positives); 2,467 records, 680 with an NCT number (496 distinct, all found in the ClinicalTrials.gov API). Human share = records read per 100 at 2% prevalence + 0.2% audit, on top of both-reviewers-low exclusion (S0).

| Scheme | real + GLP-1 (missed, share) | fresh topics (missed, share) |
|---|---|---|
| S0 both-low exclusion | 0/92, 30.0% | 1/116, 4.1% |
| S1 + publication-type/title auto-exclude | 1/92, 22.2% | **9/116**, 3.6% |
| S2 + CT.gov allocation not randomised | 1/92, 21.9% | 10/116, 3.6% |
| Study-level collapse (one read per NCT group, no S1/S2 rules; approximate) | 0/92, ~23.6% | 1/116, ~3.0% |

Findings: (1) The publication-type/title rule (S1) did NOT generalise: it looked safe on the first pools (1/92) but excluded 8 more positives on the fresh topic pools (reviews do cite post-hoc/extension reports), so it is rejected. (2) The registry allocation flag adds almost nothing (1 of 111 positives with an NCT is not "randomised"; 11 of 569 negatives with an NCT). (3) Collapsing records that share an NCT number into one study read costs no recall (a study counts as found if any of its reports is read) and cuts reads by about 21-26%; only 27% of records carry an NCT, so better linking (CT.gov linked-publication lists, DOI, trial acronyms in titles) could cut more. The collapse share is approximate (reads ratio applied to the share). All of this was seen on development pools and needs a fresh pre-registered test. ClinicalTrials.gov reference types are not a main-report marker (LEADER lists six 'RESULT' papers).

Study-level linking, strengthened (exploratory, development pools): adding the ClinicalTrials.gov linked-publication lists (reverse PMID to NCT map from the local CT.gov file, 77,229 PMIDs) raises records with an NCT from 680 to 758 (positives 111 to 144) and gives reads 0.77x (real + GLP-1) and 0.72x (fresh topics) of the both-low human set at no recall cost: human share ~23.1% (real + GLP-1) and ~2.9% (fresh topics). A title-acronym linking key looked better (0.71x) but is not trusted: it can merge unrelated records and credit a positive through a negative's group, so it is not used. Takeaway: study-level collapse is worth about 25% fewer reads; on real searches the share stays ~23%, far from 3%, because most remaining reads are on-topic non-included reports. The untested levers are the post-2010 drug-name search (narrower pools) and registry PICO matching.

## Registry-enriched reviewer C (pre-registration L, `docs/llm_registry_preregistration.md`): development result

303 records the both-low rule sends to a human that link to an NCT (302 scored after de-duplication; 143 positives). Reviewer C saw title, abstract and a ClinicalTrials.gov block (conditions, interventions, arms, primary outcomes, enrolment, allocation, masking). Rule: exclude iff C < 25.

| Pool | Records | Removed by C < 25 | Positives lost |
|---|---|---|---|
| Real search + GLP-1 | 199 (47 positives) | 43 (21.6%) | 0 / 47 |
| Fresh topic pools | 103 (96 positives) | 7 (6.8%) | 0 / 96 |

Pre-registered bar (0 additional positives lost among the 47 linked real-search/GLP-1 positives and >= 20% of linked human-set records removed): met (0/47; 21.6%). These 43 records are 9.2% of the 465 records a human reads on these pools, so the real-search/GLP-1 human share falls from 30.0% to about 27% from this lever alone (it overlaps with study-level collapse, so the two do not simply add). Development pools only (A, B and structure results were already seen), so this justifies a fresh test, not a claim. Data-quality finding: both readers reported that several registry blocks described a DIFFERENT trial from the abstract (for example LEADER's design paper and old statin trials linked to unrelated NCTs). The record-to-NCT links come from any NCT string in the article text and from the ClinicalTrials.gov linked-publication lists (which include BACKGROUND citations), so linking needs identity validation (the NCT must be the study's own registration: PubMed secondary-source ID or a CT.gov reference typed RESULT/DERIVED whose trial matches). This also means the study-level collapse figures above may be optimistic until links are validated.

## Link validation (exploratory): which record-to-NCT links are the study's own

Using ClinicalTrials.gov's own reference list for each linked NCT (type RESULT / DERIVED / BACKGROUND; `scripts` inline analysis on `outputs/structured_eval2.pkl`): of 2,467 records, 758 link to an NCT. Links found only through the CT.gov linked-publication lists were 64% BACKGROUND (50 of 78) - i.e. a trial's cited background paper, not the trial itself - so that source is unreliable. Links from the article text were 575 DERIVED + 56 RESULT, 13 BACKGROUND, 36 not listed. Restricting study-level collapse to validated links (RESULT or DERIVED) keeps the gain: reads 0.78x (real + GLP-1) and 0.74x (fresh topics), recall unchanged, human share 30.0% -> 23.4% and 4.1% -> 3.0%. Registry reviewer C on validated links only: removes 37 of 179 (20.7%) real-search/GLP-1 records and 6 of 76 topic records with 0 positives lost; on unvalidated links 6 of 20 and 1 of 27 (0 lost). So the registry lever survives validation.

## M. Inclusion-list prior, leave-one-review-out (pre-registration M; development pools, exploratory; 2026-12-04)
- Drug-review mining (20/topic, 2019+) finished: only 2 eligible reviews (PMC13810379, PMC13818809). Test K stays underpowered; filters not loosened.
- 2,467 records, 18 reviews, 208 positives. Prior = PMID or validated NCT is a positive in another review.
- Enrichment: positives 40.0% with the prior (60/150, CI 0.325-0.480) vs 6.4% without (148/2317, CI 0.055-0.075).
- Safety value: the both-low rule misses 1 positive; it carries no prior, so 0 rescued. Cost 11 extra reads (0.45%). Verdict by pre-set bars: NOT useful as a safety net.
- Combined (both-low + prior rescue + one read per validated NCT): 475 reads = 19.3% of records, recall 0.9952 (CI 0.973-0.999), 1 miss in 208.
- Reading: the prior is a strong ranking signal (6x enrichment) but did not rescue the one miss. Not a route to 3% human share; 99% lower bound still not shown.

## N. ClinicalTrials.gov as a screening source (pre-registration N; development pools; run 2026-12-04)
- Filters written blind from criteria only (16 reviews; sha256 b9a16cc6fa5a9ee0 prefix), applied to the local universe (34,515 randomized cardiology registrations), steps 2-3 only (reviewer R not run: bar already failed).
- Registered-recall at retrieval: 69/96 validated included NCTs = 0.719 (Wilson CI 0.622-0.799). Pre-set bar >=0.95 for a screening source: NOT met -> registry is an ADJUNCT only.
- Misses: 25 distinct NCTs; 16 are not in the local universe at all (its cardiology-ancestor filter), 9 are in it but the AI filter missed them (device/procedure/behavioural types mostly). So ~81% of truth is even present locally.
- Candidates per review 27-481 (median ~85-100); workload bar not evaluated. Only registered trials count; ~30% of records link.
- Reading: the registry cannot replace the PubMed search. It is useful for per-trial context (registry reviewer C, one read per trial), not as a source.

## O. Raising NCT link coverage with a local AACT snapshot (exploratory, 2026-12-04)
- Local AACT 2026-08-30 (study_references, studies). Linking our 2,364 PMIDs through RESULT/DERIVED references: 623 linked vs 611 already validated -> no real gain; reference lists are exhausted. Includes linked 93/176 (53%), non-includes 532/2192 (24%).
- Content matching (TF-IDF of PubMed title vs registry brief/official title/acronym, 458,526 interventional studies), checked on the 611 known pairs: top-1 correct 27%; true NCT in top-20 only 53%; precision at similarity >=0.7 is 78% (8% of pairs). Title-only matching is NOT safe for linking.
- Next (needs pre-registration): abstract-derived fields (sample size, drugs, sponsor, dates) to generate and verify candidates; accept only verified links.

## P. Content-based NCT linkage with AI verification (pre-registration O; development pools; 2026-12-04)
- Candidate generator (abstract+title TF-IDF vs registry title/interventions, sample-size match, year window; top-5): true NCT in top-5 for 347/611 gold pairs = 0.568 (CI 0.528-0.607).
- Blind verifier, 120 gold records (60 true NCT present, 60 absent): present: 57/60 correct (0.95, CI 0.863-0.983), 1 wrong link, 2 none. Absent: 2/60 false accepts (0.033, CI 0.009-0.114).
- Pre-set bar (a) false-accept <= 1/60: NOT met (2/60). By rule (c), content linking is REJECTED and not applied to the 1,709 unlinked records. Bar (b) coverage >=0.60 on present: met (0.95).
- Reading: the verifier is accurate when the right trial is offered, but accepts a wrong trial about 1 time in 30 when it is not, and the generator offers the true trial only 57% of the time, so the usable gain is at most ~half of the unlinked includes. Verifier reasons were generic (self-reported), a further reason for caution.
- Bars were not changed after the run. A stricter two-verifier agreement rule could be tested as a NEW pre-registration on fresh gold pairs.

## Q. Content linkage v2, two-verifier agreement on fresh gold pairs (pre-registration Q; development pools; 2026-12-04)
- Generator v2 (arm-group text instead of the unavailable conditions table, top-10; Amendment 1): true NCT in top-10 for 357/611 = 0.584 (CI 0.545-0.623), barely above v1 (0.568). The generator, not the verifier, is the ceiling.
- Fresh 120 gold records (none from test O): present 60, absent 60; two independent verifiers (forward / reversed candidate order); a link counts only when both pick the same NCT.
- Present: agreed-correct 53/60 = 0.88 (CI 0.778-0.942), agreed-wrong 0, not accepted 7. Absent: agreed false accepts 1/60 (Wilson upper 0.089). Single verifiers: forward 57/60 correct, 1/60 false; reverse 54/60 correct, 1/60 false.
- Pre-set bars: (a) false accepts <= 1/60: MET (1/60, borderline; upper bound 8.9%); (b) correct >= 0.60: MET (0.88).
- Deviations: forward-0 verifier read a condensed dump; reverse-1 verifier read a flattened copy (both only because the input file was too big for the Read tool). Verifiers counted a paper's secondary/sub-analysis as matching the parent trial's registration (same convention as RESULT/DERIVED links).
- Consequence under the pre-set rule: content links are CANDIDATE links; any record excluded on registry data via a content link needs human confirmation. Expected reach is about 0.58 x 0.88 = ~51% of linkable unlinked trials.

## R. Linking the 342 + PICO checklist reviewer on the five drug reviews (pre-registrations Q application note and R; development pools; 2026-12-04)
Linking the unlinked records that still reach a human: 323 unique PMIDs, two verifiers (forward/reverse), both-agree rule. Forward picks 57, reverse picks 54, AGREED links 53 (16%). These are CANDIDATE links; none is used to exclude without human confirmation. Several accepted matches are reviews/commentaries/secondary analyses matched to a parent trial (flagged by the verifiers). Verifier deviations: one forward-2 id missing (treated as no link), generic reasons in two batches.
Reads (one per trial; validated + new links), both-low baseline: all pools 19.2% -> 17.8% of records; real+glp1 26.3% -> 24.2%; topics 10.4% -> 9.9%; five drug reviews 18.5% -> 14.7%.
PICO checklist reviewer (checklists written blind, sha256 e466ad79eb791804; two checklists rest on criteria text that was cut off mid-sentence): scored the 264 kept records of the five drug reviews. 87 were checklist-excludable (3 "no" answers had unverifiable quotes and were treated as unclear). Pre-set bars: includes lost = 0 -> NOT MET (1 of 60: GLP1 PMID 38785209, FLOW semaglutide kidney trial, judged 'outcome = no' because the primary outcome was kidney events although MACE is reported). Share reduction >= 30% -> met (pooled 16.9% -> 10.7%, relative cut 37%; GLP1 16.6% -> 6.2%, PMC13418259 19.4% -> 10.7%, SGLT2/finerenone reviews unchanged 21.0%/17.4%).
Rule applied: the checklist step is REJECTED as an exclusion; it may only RANK reads. Reading: hard 'outcome' requirements are unsafe because a qualifying outcome is often secondary; design-only hard elements (SGLT2/finerenone reviews) removed nothing.
Mavacamten: no review in our data; not covered.

## S. Softened PICO rule (pre-registration S; post-hoc re-analysis of R's answers; exploratory; 2026-12-04)
Rule S: checklist-excludable only if Population, Intervention or Design is 'no' with a verified quote (Outcome and Comparator ignored). No new AI calls; same 264 kept records. Re-computing R from the saved answers with quote verification gives 86 excluded / 1 include lost (matches the earlier 87/1).
Rule S: 52 of 264 excluded (19.7% of kept records; GLP1 41, PMC13418259 9, PMC13760232 2, SGLT2-vs-MRA 0, finerenone 0), includes lost 0 of 60. Bars: 0 lost MET (but 0/60 has an upper 95% bound of ~6%); >= 30% reduction NOT MET (19.7%).
Reading: dropping the outcome and comparator elements removes the FLOW loss but also removes most of the gain; the checklist's value came from the elements most likely to be misjudged. It is tuned on the same records that exposed the failure, so it is not validation, and there are no fresh GLP-1 reviews in our data to test it on. Status: rank-only; human-confirmed exclusion at most.

## T. Literature/repo survey and elusion-test audit cost (2026-12-04; no new AI calls; exploratory)
Survey (search summaries only; papers/repos not independently verified): published LLM-screening work reaches ~95% recall with human share ~40-60% (four-LLM ensemble + SAFE stopping rule: >=95% recall, ~56% screened); statistical stopping rules (Callaghan & Mueller-Hansen) saved ~17% on average; a 15-method/81-dataset evaluation (Repke 2026, cited by recallcert) found almost all stopping methods not fit for purpose. No published system was found that certifies recall at a ~3% human share. Open repos: screenllm (MIT), AISysRev, AiReview, OLIVER, ASReview, recallcert. recallcert is "all rights reserved" (no code reuse); its SYNERGY benchmark (26 reviews, 2,834 includes) has no cardiology interventional-RCT reviews (nearest: HRT 2002, CHD-dementia cohort), so it cannot serve as a fresh cardiology test set.
Elusion test (exact hypergeometric, alpha 0.05, zero misses found in a random audit sample of the both-low exclusions), computed on our pools: five drug reviews (581 excluded, 61 includes): 99% recall needs 552 audited (95% of excluded; zero misses allowed), 95% recall needs 306 (53%). All 18 reviews (1,869 excluded, 208 includes, 1 include lost to both-low overall): 95% recall needs 445 (24%), 99% recall needs 1,180 (63%).
Conclusion: a random-audit certificate is not practical at 99% recall for small reviews; the usable route is a pooled recall bound from a frozen rule validated on fresh reviews (zero lost needs ~299 includes for 99% recall at 95% confidence, ~459 at 99% confidence), plus a per-review audit as a safety net, not a guarantee. Observed pooled both-low loss 1/208 (this rule was chosen on these data, so optimistic).

## V. Learned ranking with CT.gov structured features; the human-share floor (script 39; development pools; exploratory; no AI calls; 2026-12-04)
Leave-one-review-out gradient boosting on the 598 records kept by both-low (207 includes): threshold set from the other reviews' cross-fitted scores (lowest training include). Droppable records with includes lost: A/B only 157 (26.3% of kept) / 1 lost; A/B + prior 152 / 1; A/B + prior + CT.gov features (enrollment, year, placebo/active arm, primary-outcome keywords, phase, arms) 158 / 1. Structured CT.gov features add nothing over the two AI scores (only 303 of 598 kept records have an NCT, 143 of 207 includes).
Floor: includes themselves are a large share of each pool (all 8.4%, five drug reviews 7.2%, real+glp1 6.5%, topics 10.9%), so a 3% human share is arithmetically impossible on these pools. Reads per include (before collapse): all 2.9, five drug 4.3, real+glp1 5.1, topics 1.1. The target must be restated on real-search prevalence (includes are about 1-2% of a real search) and as non-include reads per include.

## U. Fresh-review validation of the frozen rule (pre-registration U + Amendment 1; 14 fresh reviews; AI-written PubMed searches; scripts 40-41; 2026-12-04)
Setup: 14 mined, never-used drug reviews (selection frozen before scoring); one blind AI searcher query per review (+ Cochrane RCT filter, 2016+ window); pools = retrieved table-verified trials (cap 40) + random sample of other hits (cap 100/review) = 885 records, 155 includes. Reviewers A (v1) and B (v3), exclude iff both < 25. Search recall by review 0.18-1.00 (three reviews below 0.9: lipid-adjacent, 0.27 / 0.18 / 0.73 -> end-to-end recall would be lower; recall below is conditional on retrieval).
Recall: 152/155 = 0.981; one-sided 95% lower bound 0.951 (Clopper-Pearson). Bar for a 99% claim (lower bound >= 99%): NOT MET; not claimed. All 3 lost includes are in one review (PMC12642075, semaglutide adverse effects, A 3-12, B 8-20), reported, rule not changed. A alone 0.871, B alone 0.981.
Human share (rule applied to the pools): pool share 50.2% of records; non-include reads 33.0% of the pool. Extrapolated to each real search (negative pass rate x non-cited hits): 19,329 hits -> ~6,195 reads = 32.1% share; non-include reads 31.3% of hits; ~41 reads per include. By review the non-include share ranges 7.7% (SGLT2 functional capacity) to 81% (finerenone vs SGLT2 NMA). Target (non-include reads 3-5%): NOT MET on 13 of 14 reviews.
Reading: the frozen both-low rule is much weaker on these fresh reviews than on the earlier development pools (5-24%): the fresh reviews are broad (adverse-effect, biomarker, regimen-duration questions) so many retrieved trials are on-topic for the screeners but not cited. Negatives include eligible-but-uncited trials, so non-include reads are an upper bound on true over-reading. Caveats: single model family for searcher/A/B; development of the rule used earlier pools only; 155 includes < 299 needed for a 99% claim.
Deviations: reviewer A agents read some large single-line inputs in pieces (later batches used one-record-per-line files); one B agent omitted records in two batches and corrected them before the check; pool cap 100 (not 150).

## W. Stronger third reviewer on the borderline band (pre-registration W, FAILED its safety bar)

Pre-registered in `docs/llm_third_reviewer_preregistration.md` before any reviewer-C score existed. Rule W: on kept records with max(A,B) < 60 (186 records, 33 includes), also exclude if an Opus reviewer C scores < 25. Bar 1: zero additional includes lost.

| | Rule U | Rule W |
|---|---|---|
| Includes lost | 3 of 155 | 5 of 155 (2 more) |
| Pool share sent to a human | 50.2% | 34.6% |
| Real-search share | 32.1% | 15.1% |
| Real-search non-include share | 31.3% | 14.3% |
| Reads per include | about 41 | 19.5 |

- Reviewer C excluded 138 of the 186 band records, including 2 includes (PMC12377639 / PMID 37821166 with A 45, B 40, C 20; PMC12642075 / PMID 30565096 with A 8, B 30, C 15).
- **Bar 1 failed.** Rule W is not adopted. No threshold was tuned afterwards. Recall under W would be 150/155 = 96.8%.
- The benefit is real but not enough: non-include share falls from 31% to 14%, still far above the 3-5% target. The 80+ score band holds 91 non-includes that no scorer separated.
- Same model family as A and B; errors may be correlated.
- Files: `scripts/42_third_reviewer_report.py`, `outputs/w_report.json` (local).

## X. Full-evidence reviewer D: abstract + ClinicalTrials.gov record + open-access full-text Methods (pre-registration X, FAILED its safety bar)

Pre-registered in `docs/llm_full_evidence_preregistration.md` (Amendment 1 written before any D score). Evidence came from Europe PMC (PMCID, OA flag, NCT links), the ClinicalTrials.gov v2 API (design, arms, eligibility, primary outcomes) and PMC OA full-text Methods. Unpaywall was not used because it requires a contact email.

Coverage of the 885 pool records: 278 of 807 unique PMIDs link to an NCT, 286 are OA, 373 have a PMCID. Of the 444 records kept by rule U, 311 (70%) have registry or full-text evidence, including 128 of 152 includes. Reviewer D (Opus) scored those 311.

| | Rule U | Rule X |
|---|---|---|
| Includes lost | 3 of 155 | 4 of 155 (1 more) |
| Pool share sent to a human | 50.2% | 42.8% |
| Real-search share | 32.1% | 24.2% |
| Real-search non-include share | 31.3% | 23.4% |
| Reads per include | about 41 | 31.0 |

- D excluded 65 of 311 records, 1 of them an include. **Bar 1 failed**; X is not adopted. No tuning followed.
- The extra include lost is PMC12642075 / PMID 30565096, a phase 1 pharmacokinetic study in healthy volunteers that the broad semaglutide adverse-effects review cited. Reviewer C (section W) rejected the same record. The reviewers read it as off-population; the review's actual rule was looser than its stated criteria. This is a criteria-conditioning failure, not a weak-model failure.
- Extra evidence helped less than C on throughput (C: 14.3% non-include share, D: 23.4%), because D covers only 70% of kept records and was told not to score low when unsure.
- Files: `scripts/43_fetch_evidence.py`, `scripts/44_full_evidence_report.py`.

## Y. Reviewer E conditioned on each review's own eligibility criteria (pre-registration Y, FAILED its safety bar)

Pre-registered in `docs/llm_review_criteria_preregistration.md` and pushed before any E score existed. Reviewer E (Opus) saw the review's own Methods eligibility text (12 of 14 reviews; two fell back to abstract-derived criteria), plus abstract and registry/OA-Methods evidence, on all 444 records kept by rule U.

| | Rule U | Rule Y (as run) |
|---|---|---|
| Includes lost | 3 of 155 | 5 of 155 (2 more) |
| Pool share sent to a human | 50.2% | 35.9% |
| Real-search share | 32.1% | 13.4% |
| Real-search non-include share | 31.3% | 12.6% |
| Reads per include | about 41 | 17.2 |

- E excluded 126 of 444, 2 of them includes. **Bar 1 failed**; Y is not adopted and nothing was tuned afterwards.
- **Deviation (transcription error):** in batch 5 the agent swapped the score and reason of two records. The STEP 8 semaglutide-versus-liraglutide trial (PMID 35015037, review PMC12642075) received 20 with a stent reason; a stent record received 75 with a semaglutide reason. Corrected, STEP 8 scores 75 and is not lost, so the include loss is 1 more (4 of 155), not 2, and shares change by about one record. Bar 1 fails either way. Alignment of reasons to titles was checked on batch 5 and on the lost records only, not on every batch.
- The genuine loss (PMC12377639, PMID 37821166) is a clopidogrel-versus-aspirin monotherapy comparison cited by a review of P2Y12 monotherapy versus DAPT. Reviewer C lost the same record. The review's own eligibility text does not rescue it.
- Throughput is the best of the four attempts (non-include share 12.6%, 17.2 reads per include) but still 4 times the 3-5% target.
- Files: `scripts/45_review_eligibility.py`, `scripts/46_review_criteria_report.py`.

## Overall status of the screening-rule search (U, W, X, Y)

Every rule that cuts reads below the frozen two-reviewer baseline loses 1-2 further includes of 155 on these fresh reviews; the lost trials are ones the review cited despite wording that excludes them. No tested rule meets both targets (99% recall lower bound, 3-5% non-include reads).

## Z. Oracle bound and human-in-the-loop stopping (EXPLORATORY, K chosen after seeing these data)

Prompted by a literature survey (CAL/ASReview, Repke 2026 stopping-rule benchmark, Bron et al. LLM-seeded CAL, e-discovery elusion sampling). Finding from the survey: no published method certifies >=95% recall per review at under 10% human reading; sub-10% figures come from oracle-stopped active learning. Zero-label LLM screeners land at about 30-60% kept, so the frozen rule's 32% is in line with the field.

On the 14 fresh pools (19,329 real hits, 155 includes; negatives are a random sample of the other hits, weighted to real-search scale), reading in A+B score order (script `47_oracle_bound.py`):

| Reading policy | Recall | Share of hits read by a human |
|---|---|---|
| Oracle stop, all 155 includes | 100% | 7.6% |
| Oracle stop, 3 misses | 98.1% | 4.1% |
| Static threshold A+B >= 30 (about the frozen rule) | 98.7% | 32.8% |
| Human reads in A+B order, stop after 75 consecutive non-includes | 98.7% (2 lost) | 10.6% |
| Same, stop after 100 consecutive non-includes | 99.4% (1 lost) | 12.4% |

- The ranking is good; the stopping rule is what costs reads. A static threshold cannot adapt per review, whereas a human reading in rank order and stopping after a run of non-includes can.
- Bootstrap over the 14 reviews: K=75 gives median recall 98.7% (5th percentile 97.3%) and share 6.6%-19.6% (5th-95th); K=100 gives median recall 99.4% (5th percentile 98.6%) and share 7.3%-23.9%.
- The pooled share is dominated by large searches. The 6,753-hit review reads 2.7%; reviews with 45-330 hits read 38-100% because the stop needs about K non-includes whatever the search size.
- **Caveats:** K was picked after seeing these pools, so this is exploratory, not a result. Recall is measured, not certified. Weighted negatives are coarse (up to about 80 real hits per sampled negative), so stopping points are estimated with noise. A heuristic stop cannot be certified.
- Next step: a pre-registered confirmatory test with K frozen in advance on new reviews (including mavacamten).

## AA. Confirmatory test of the score-order stop rule on new reviews (pre-registration AA: Bar 1 PASSED, Bar 2 FAILED)

Pre-registered in `docs/llm_stopping_rule_preregistration.md` (K = 75 fixed before mining; Amendments 1 and 2 written before any score existed). New reviews from a new interventional/device topic list plus mavacamten/aficamten, none scored in any earlier run. Same A (v1) and B (v3) reviewers; pool cap raised to 150.

Selection left only 6 reviews (3 mavacamten/aficamten myosin-inhibitor reviews, 2 drug-coated balloon reviews, 1 femoropopliteal paclitaxel-device review): 579 records, 67 includes, 2,095 real hits, search recall 1.0 on all six. Amendment 1 (redefine "used" as "actually scored") changed nothing; the other TAVI/imaging reviews had really been scored before.

| Policy (read in A+B order) | Recall | Includes lost | Share of hits read | Reads per include |
|---|---|---|---|---|
| Stop after 75 consecutive non-includes (primary) | 100% (67/67) | 0 | 39.7% | 12.4 |
| Stop after 100 (secondary) | 100% | 0 | 47.0% | 14.7 |

- **Bar 1 (recall >= 0.98): passed**, 0 of 67 lost. One-sided 95% lower bound on recall for 0 of 67 is about 0.956, so this supports roughly 96% recall, not 99%. The earlier 14 reviews gave 98.7% at K = 75 (exploratory).
- **Bar 2 (share <= 10% of hits): failed**, 39.7% (bootstrap 5th-95th percentile 32.4-48.3%). This was mechanical: searches of 241-579 hits cannot go below about 75/hits. Per review, reads after the last include were 76.0-76.9, exactly the stop rule's fixed cost.
- **Reads per include is the size-robust number: 12.4 here against about 13 on the earlier 14 reviews** (10.6% of 19,329 hits for 155 includes). So the cost per include is about 12-13 reads in both sets; the share depends on search size. Small searches are cheap to read in full anyway.
- Pooled share on this set is dominated by small searches, so this test cannot confirm or refute the 10.6% figure at large scale; it does support the reads-per-include figure.
- **Deviations:** reviewer B batch 2 omitted one record (PMID 30522667); it was scored in a one-record follow-up with the identical B prompt (score 20) and merged. Only 6 reviews qualified, so the test is small; recall is measured, not certified.
- Files: `scripts/48_make_ab_batches.py`, `scripts/49_stop_rule_report.py`; `scripts/40_fresh_pools.py` parametrised (`--reviews`, `--tag`).

## AB. Large searches (pre-registration AB: underpowered by its own rule, descriptive only; the stop rule is NOT safe here)

Pre-registered in `docs/llm_large_search_preregistration.md`. 26 eligible never-scored reviews were mined; only 4 reached the pre-registered 2,000 hits (PMC12515520: 2,484; PMC12577940: 3,502; PMC12588854: 4,346; PMC12727544: 6,054). Fewer than 5, so by the pre-registered rule no pass/fail claim is made (Amendment 1, written before scoring). The four were scored anyway: 354 records, 32 includes, 16,386 hits. Same A and B reviewers, K unchanged.

| Policy | Recall | Includes lost | Share of hits read | Reads per include |
|---|---|---|---|---|
| Stop after 75 consecutive non-includes | 62.5% | 12 of 32 | 2.7% (replicated estimate 2.3%) | 22 |
| Stop after 100 | 71.9% | 9 of 32 | 4.7% | 33 |
| Stop after 150 / 300 / 600 (replicated estimate) | 76% / 84% / 84% | 7.6 / 5 / 5 | 6% / 12% / 20% | 42 / 75 / 120 |
| Stop after 1,000 (replicated estimate) | 99.8% | 0.1 | 43% | 222 |
| Frozen both-low rule (A<25 and B<25 excluded) | 100% | 0 of 32 | 27.5% (27.3% non-includes) | 16,386 hits x 0.275 / 32 = about 140 |

- **The stop rule fails on large searches.** In every case the loss is not a ranking failure of the top includes (median A+B of includes is 113-193; the both-low rule loses none) but crowding: these reviews sit inside very large drug classes (SGLT2, GLP-1), so hundreds of on-topic non-includes outrank some includes. One review (PMC12577940) has 1 of 6 includes found even at K = 600; its includes score low.
- **Checked as an estimator artifact and ruled out.** With sampled negatives weighing 26-83 real hits each, a single negative can form a block longer than K. A replicated-population simulation (script 50: each sampled negative replicated by its weight, tied scores interleaved at random, 60-100 draws) gives the same recall (62.5% at K = 75), so the finding is not a weighting artifact. The same estimator reproduces the earlier 67/67 on the 6-review set.
- **What this does to earlier claims:** the 10.6% share at 98.7% recall (section Z) came from a set with only two large searches and from a K chosen post hoc; the 100% recall on 6 small searches (section AA) is real but those searches were small. Neither generalises to large searches. The only rule that kept every include on every fresh set so far is the static both-low exclusion, at about 27-33% of hits read.
- **Deviations:** (1) reviewer B batches 3-5 were first scored by an agent that printed abstracts truncated to 600-1,100 characters and left helper scripts in the folder; those outputs were discarded (kept as `*_truncated_read.json`) and the three batches were re-run with an explicit full-read instruction before any result was inspected. (2) In earlier sets (U, AA) agents were not asked to disclose whether they read abstracts in full; no such disclosure exists for them, so that risk is unquantified there. (3) Only 4 of 26 searches reached 2,000 hits, so n is tiny (32 includes).
- **Files:** `scripts/50_stop_rule_replicated.py`; pools `pools_ab.parquet` (all 26) and `pools_ab4.parquet` (the 4 scored).

## AC. Continuous active learning on the scored pools (pre-registration AC: FAILED; CAL adds nothing)

Pre-registered in `docs/llm_active_learning_preregistration.md` before any result: development on pools_u + pools_u2 (20 reviews, 222 includes, 21,312 hits), a single test on pools_ab4 (4 large-search reviews, 32 includes). Simulation only, no new AI scoring (`scripts/51_active_learning_sim.py`; replicated-population estimator, 20 draws). Rankers: S = static A+B, C = per-review logistic regression on [A, B, TF-IDF] retrained every 25 reads once 20 labels with 3 includes exist. Stop after K consecutive non-includes, K in {75, 150, 300, 600}.

Development (recall / share of hits read):

| K | Static S | CAL C |
|---|---|---|
| 75 | 98.7% / 12.4% | 97.7% / 11.5% |
| 150 | 99.3% / 19.3% | 99.3% / 19.0% |
| 300 | 99.6% / 29.5% | 99.9% / 30.4% |
| 600 | 100% / 44.0% | 100% / 42.7% |

- **Selection rule (lowest share with recall >= 0.98):** static S at K = 75 (CAL at K = 75 was below 0.98). So the chosen policy is the same static rule that already failed on large searches.
- **Test, chosen policy S, K = 75:** recall 62.5% (20 of 32), share 2.3%. **Both bars not met (recall bar failed).** CAL gave the identical 62.5% / 2.3% at K = 75 and at every K within 0.5 percentage points; recall on the large searches only recovers with K = 300 (84%) at 12% of hits, and not beyond K = 600 (84%, 20%).
- **Conclusion:** retraining a per-review model on the human's reads did not move recall or workload on these data. The failures on large searches come from includes that the A+B scores rank low (one review has 5 of 6 includes below hundreds of non-includes), which a model trained on a few dozen labels and the same two scores cannot fix.
- **Caveats:** the simulated model sees only distinct labelled records (replicated negatives are identical), which understates what a real model sees; test n = 32 includes; the development set is mostly small searches. A model trained with richer features (dense biomedical embeddings, per-review fine-tuning) was not tested.

## AD. Previous-meta-analysis window (pre-registration AD: Bar 1 FAILED, Bar 2 passed)

Pre-registered in `docs/llm_update_window_preregistration.md` (Amendment 1, at the user's direction: the cutoff is the previous review's **search date**, extracted from its cached full text). Script `scripts/52_update_window.py`; no AI scoring. Of 24 targets (pools u, u2, ab4), 15 had a previous review in our mined open-access corpus (at least 2 shared included PMIDs, review year not later than the target's); the search date was extracted for all 15 (0 fallbacks) after fixing a date-parsing bug in my first implementation (wrong capture group for "Month DD, YYYY" and "Month YYYY", and no dd/mm/yyyy), which I corrected before any result was written up.

For the 153 includes in those 15 targets: 60 (39%) are in the previous review's list; 29 (19%) are new and published on or after the search year; **64 (42%) predate the search and are not in the previous review**. Recoverable (covered or new) share: **58.2%** against the bar of 98% (**Bar 1 failed**). Hits published on or after the search year: **34.9%** of all hits in those targets (Bar 2, at most 50%, **passed**).

- **The idea works for shrinking the search, not for excluding the rest:** reading only post-cutoff records would cut hits by about two thirds, but would lose 42% of includes if the earlier review's list were all you had for older trials.
- **Reason:** the "previous review" here is the best-overlapping review in our corpus, not necessarily an earlier version on the same question. Differences in scope (adverse effects vs efficacy, liver outcomes vs cardiovascular events) leave older includes outside the prior list. Where the prior is close (the DAPT-duration reviews share 80%+ of their trials), 75-100% of includes were recoverable (exploratory, post hoc).
- **Not tested:** a genuine living/updated review of the same question. Only 20 of 425 mined reviews have "update" in the title, and none of the 24 scored targets is one.
- **Practical use:** treat the window as a priority order (screen post-cutoff records first and read the previous list's trials as known includes), not as a hard exclusion of older records.
