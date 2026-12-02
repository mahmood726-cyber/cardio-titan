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
