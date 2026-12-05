# Gap-closing plan from the 2026-12-05 survey (GitHub, methods, QA/reporting)

Status: survey only. No item below has been tested here. Claims marked "not verified" could not be confirmed against the source by the survey agents. Repo metadata was read from the GitHub API on 2026-12-05.

## Our measured gaps
1. A both-low exclusion keeps every include on fresh sets but leaves a human reading about 27-33% of hits.
2. Stop-after-K rules and per-review active learning on A/B scores fail on large crowded searches (recall 62-84%).
3. Recall is measured, never certified. No audit of unread or AI-excluded records. No per-review pilot. No reporting template. No head-to-head with human dual screening.

## What to copy (ranked by value per effort)

| # | Idea | Source | Closes | Needs humans? | AI cost |
|---|---|---|---|---|---|
| 1 | Fill the position-statement reporting items (tool, version, dates, purpose, stages, justification, validation, interests, limitations) plus PRISMA 2020 item 8 and the "excluded by automation" box | Flemyng et al. 2025, Environ Evid 14:20, doi 10.1186/s13750-025-00374-5 (Table 1) | reporting | no | none |
| 2 | Certified stopping: hypergeometric test on a random sample of the unread pool, stop when p < 0.05 for recall below the target | Callaghan and Muller-Hansen 2020, Syst Rev 9:273; code `pik-ecs/buscar` (MIT, `pip install buscarpy`) | certification, audit, stop rule | a random audit sample | none to simulate |
| 3 | Trial-family grouping: propagate a parent trial's score to its secondary analyses via shared NCT | Smalheiser and Holt, JAMIA 2022, doi 10.1093/jamia/ocab290 (known pairs: median rank 1, 91% in top 10) | rescue low-scored includes | no | none |
| 4 | Citation proximity to confirmed includes (direct citation, bibliographic coupling, co-citation) via OpenAlex | Sjogarde et al. 2024 (arXiv 2403.09295); BibliZap 2026 (PMC13311337: sensitivity 75% to 97% with citation ranking) | rescue low-scored includes | seed includes from top-ranked records | none |
| 5 | Third independent ranker: MedCPT cross-encoder fused by rank with A and B | `ncbi/MedCPT` (licence NOASSERTION, recheck) | rescue low-scored includes | no | local CPU/GPU |
| 6 | Benchmark published stopping rules (Knee, Quant, CHM, AutoStop, Target) on our pools | `eugene-yang/tarexp` (Apache-2.0), `dli1/auto-stop-tar` (MIT), `ReemBinHezam/TAR_Stopping_CP_CLF` (no licence, learn-from) | stop rule | no | none |
| 7 | Per-criterion LLM questions (outcome and subgroup level) on the low stratum, plus full text where open | Cao et al., Ann Intern Med 2025, doi 10.7326/ANNALS-24-02189 (prompt tuning moved sensitivity from 49% to 97.7%) | rescue low-scored includes | no | yes |
| 8 | Per-review calibration: two humans screen 300-500 random records, fix the threshold before running the rest | EPPI-Reviewer stopping-criteria manual | pilot, certification | yes | none |
| 9 | Head-to-head with human dual screening on 3-5 completed cardiology reviews, margin set in advance | Gartlehner 2020 (single reviewer misses about 13%, dual 3%); Waffenschmidt 2019; otto-SR preprint | evidence of equivalence | yes | yes |

## Cautions from the survey
- No source measures recovery of low-scored includes inside crowded drug-class pools; transfer to our case is extrapolated.
- The unread-tail audit is expensive when includes are few: zero relevant records in a random sample of n supports recall >= 95% at 95% confidence only if n >= about 57 x (unread records) / (includes found). Sample by score stratum and report the upper bound.
- Hypergeometric certification, unlike stop-after-K, has a stated error rate; where the ranking is poor it keeps reading instead of losing includes quietly.
- Cochrane's Handbook says safe stopping rules still need development; tools that auto-exclude are not recommended (as cited by a 2026 JMLA study; Handbook text not checked here). Rapid Reviews MG: no step should be fully automated.
- Licensing: `AIscreenR` is GPL-3.0 (do not vendor into MIT code); several research repos have no licence.
- Not found: public code for otto-SR; conformal-prediction LLM screening code. PRISMA-trAIce item list could not be read; PRISMA Executive members do not endorse it.
