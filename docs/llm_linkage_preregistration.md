# Pre-registration O: content-based PubMed-to-ClinicalTrials.gov linkage with AI verification (written 2026-12-04, before building/running)

Goal: raise the share of records with a trusted NCT link (now 26.7% of records; 53% of includes) without false links. Local AACT snapshot 2026-08-30 is the registry source (PubMed + CT.gov only).
Gold standard: the 611 PMIDs whose NCT is validated (RESULT/DERIVED). Status: development-pool, exploratory.

Candidate generator (frozen here): for each record, over INTERVENTIONAL AACT studies with start year in [pub year - 15, pub year]:
 score = cosine(TF-IDF[title + abstract], TF-IDF[brief+official title + acronym + intervention names + conditions]) + 0.3 if abstract sample size N (regex) is within 10% of registry enrollment.
 Candidates = top 5.
Measure 1: top-5 recall of the true NCT on the 611 gold pairs (Wilson CI). No bar; reported.

AI verifier (blind): sees the record (title, abstract) and the 5 candidates' registry facts (titles, enrollment, start date, sponsor, interventions, primary outcome); answers for each: same trial yes/no/unsure + one-line reason, or "none". Accept a link only on a single "yes".
Verifier test set (seeded, fixed before running): 120 gold records. 60 with the true NCT left in the candidates ("present"), 60 with the true NCT REMOVED ("absent", candidates are wrong trials). Truth is hidden from the verifier.
Pre-set bars:
 a. False-accept rate on "absent" <= 1/60 (reported with Wilson upper bound); any accepted wrong link counts.
 b. Accept-correct rate on "present" reported (coverage); bar >= 0.60.
 c. If (a) fails, content linking is rejected and NOT applied to unlinked records.
If bars pass: apply to the 1,709 unlinked records, report newly linked count and breakdown include vs non-include (labels used only to report), then re-measure one-read-per-trial and registry reviewer on the enlarged link set as exploratory.
Not claimed: 99% lower bound, 3% human share on real searches.
