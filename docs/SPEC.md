# CardioTitan - spec (v0.1, 2026-12-01)

## Goal (user-defined, fixed)
A TITAN-SR-style title/abstract (and registry-record) screening model for
**cardiology RCTs only**, searched ONLY in **PubMed/MEDLINE, ClinicalTrials.gov, ISRCTN**
(no Embase, no other sources). Target: model screens ~99% of records; humans ~1%,
with recall of truly includable trials >= 99% (per review, not pooled).

Operational definition (measured, never assumed):
- `recall`   = fraction of review-included trials the model does not auto-exclude. Target >= 0.99 per review (report CI + worst review).
- `human_fraction` = (records sent to humans + audit sample) / all records. Target <= 0.01.
- Both measured on held-out REVIEWS (split by review, no trial overlap across the split).
If the data say 1% is not reachable, the report states the achieved human_fraction
at recall >= 0.99; it does not relabel the target.

User restatement (2026-12-01): "like TITAN-SR except pass Cochrane criteria with 99% AI / 1% human in cardiology RCTs only; TITAN-SR needs ~10% human."
Interpretation (assumption, recorded): "Cochrane criteria" = Cochrane's machine-screening bar of recall >= 99% of eligible
RCTs (the threshold used for the Cochrane RCT Classifier) validated on held-out reviews, plus Cochrane eligibility text as model input.
This is the bar encoded in tests/test_blinded_acceptance.py; it is not relaxed anywhere.

User amendment (2026-12-01): "I will accept 97 percent" -> interpreted as >=97% AI-screened, i.e. human_fraction <= 3%.
Recall >= 0.99 is NOT relaxed (assumption; user to correct if "97" meant recall). 1% human remains a reported stretch target.
Scope amendment: sources "mainly PubMed and CT.gov"; ISRCTN kept as a minor third source. Deliverable includes a stored
universe table of every cardiology RCT with PICO (CT.gov structured; PubMed abstract-extracted), built from open meta-analyses + registries.

## Non-goals
Full-text screening, extraction, RoB, non-cardiology topics, any source beyond the three.

## Reference: TITAN-SR (Pitre, Zeraatkar, ..., Guyatt)
PubMedBERT + BioLinkBERT ensemble; criteria + title/abstract input; FN penalised 10x;
762,934 pairs / 19,787 reviews; ~90% specificity at 99% recall (median). Details
NOT verified from the paper (PubMed cookie-gate, SSRN 403) - snippet-level only.

## Portfolio recon (rules.md)
`find-related-repos.py "cardiology RCT screening classifier"` -> 0 matches (manifest scored 7 projects; index may be sparse).
Reuse: `Pairwise70` (included-study lists), `allsearch`, `aact-kit`.
Rejected: `evidence-inference/root_backup/asreview_pairwise70_*.csv` - negatives are
`synthetic_excluded` with fake titles, positives have no abstracts, groundtruth rows mislinked. NOT usable.

## Data plan (static vs dynamic)
| Item | Status |
|---|---|
| Positives: included trials of cardiology Cochrane reviews (Pairwise70 .rda study labels) | static on disk; PMID resolution = dynamic (PubMed), must be verified |
| Negatives: PubMed RCT records matching the review's topic but not included | dynamic; **noisy** (some are truly relevant). Understates specificity => conservative |
| Extra gold: open SYNERGY/ASReview cardio reviews with real screened-out labels | dynamic download (CC0) |
| Registry records (CT.gov v2 API, ISRCTN API) | dynamic; screened on structured fields; link to PMIDs via NCT/ISRCTN id (incomplete; linkage rate reported) |
| Model | CPU-only box (no GPU): frozen-encoder + calibrated heads first; fine-tune only if budget allows |

## Evaluation contract
Leave-reviews-out CV; threshold chosen on validation reviews only; report per-review recall,
specificity@recall>=0.99, human_fraction, vs baselines (TF-IDF LR, BM25, TITAN-style published numbers).
Seeds pinned. Identifiers (PMID/NCT/ISRCTN/DOI) are typed fields, validated against source.
