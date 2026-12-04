# Pre-registration R: explicit PICO checklist reviewer for narrow drug questions (written 2026-12-04, before building/running)

Question: the remaining human reads on drug reviews (median 21%) are on-topic trials the review did not include. Can an explicit, element-by-element PICO checklist remove a meaningful part of them without losing includes?
Scope (development pools, exploratory): the five drug reviews in outputs/structured_eval2.pkl: GLP1, PMC13418259 (GLP-1), PMC12662640 (SGLT2 vs MRA), PMC13219348 (finerenone/SGLT2/RAS), PMC13760232 (SGLT selectivity). Mavacamten: no review in our data, NOT covered.
Step 1 (blind to labels and included lists): one AI call per review turns the review's criteria text into a checklist: Population (must/must-not), Intervention (named drugs/classes), Comparator, Outcome (reported outcomes that qualify), Design (RCT only; exclude post hoc, observational, pooled analyses if the criteria say so). Saved and hashed before scoring.
Step 2: records that survive both-reviewers-low exclusion (A>=25 or B>=25) are scored by a checklist reviewer: for each of P/I/C/O/D answer yes / no / unclear, each 'no' with a quoted fact from the abstract. A record is checklist-excludable ONLY if at least one element is 'no' with a quote AND the element is a hard element in the checklist. Unclear never excludes.
Final rule: exclude if both-low OR checklist-excludable. Everything else goes to a human.
Measures (Wilson CIs): includes lost; human share (records kept, and reads after validated-NCT collapse) per review and pooled, versus the both-low baseline.
Bars (fixed now): includes lost = 0 (any loss reported with the record); human share reduction >= 30% relative to baseline pooled. If includes are lost, the checklist step is rejected as a safety-critical exclusion and can only be used to RANK reads.
Compliance: human verifies includes, disputes and an audit sample. Not claimed: 99% lower bound, 3% human share, fresh-pool validation.
