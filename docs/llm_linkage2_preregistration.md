# Pre-registration Q: content linkage v2, two-verifier agreement on FRESH gold pairs (written 2026-12-04, before building/running)

Follows pre-registration O (failed bar a: 2/60 false accepts; generator top-5 recall 0.568). Amendment of design, not of bars: bars stay (false accept <= 1/60; correct-accept on present >= 0.60).
Generator v2 (frozen): v1 plus registry conditions text in the registry bundle, and top-10 candidates (top-10 recall on the 611 gold pairs is reported; no bar).
The 120 records used in test O are EXCLUDED; the generator was tuned on all 611 so top-10 recall is a development figure.
Verifier test set (seeded, fresh): 60 gold records with the true NCT among the 10 candidates + 60 gold records with the true NCT removed (candidates = the next 10 wrong trials, first 8 shown), drawn from the 491 not used in O.
Two independent verifier runs on every record (separate subagents; the second sees the candidates in REVERSED order). A link is accepted ONLY if both pick the same candidate (same NCT). Truth hidden.
Pre-set bars (fixed now): a. false accepts on "absent" <= 1/60 (Wilson upper bound reported); b. correct accepted links on "present" >= 0.60 (CI reported). If a fails, content linking is dropped for good; if both pass, the rule is applied to unlinked records ONLY as a candidate link needing human confirmation for any link used to EXCLUDE a record (never auto-exclude on a content link).
Not claimed: 99% lower bound, 3% human share on real searches.

Amendment 1 (2026-12-04, before any run): the local AACT snapshot has no conditions.txt. Generator v2 therefore uses design_groups (arm-group titles + descriptions) in place of conditions text; top-10 unchanged. Bars, test design and rules unchanged.

Application note (2026-12-04, after bars were met): rule applied to the unlinked records that would still reach a human (not both-reviewers-low): 342 records (unique PMIDs deduplicated). Same two-verifier agreement rule (forward / reversed order), JSONL inputs of ~57 records. Accepted links are CANDIDATE links; any exclusion that depends on one needs human confirmation. Results exploratory.
