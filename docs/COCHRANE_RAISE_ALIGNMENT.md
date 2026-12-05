# Alignment with the Cochrane/Campbell/JBI/CEE AI position statement and RAISE (honest status, 2026-12-05)

Source read: "Position statement on artificial intelligence (AI) use in evidence synthesis across Cochrane, the Campbell Collaboration, JBI and the Collaboration for Environmental Evidence 2025" (11 Nov 2025, doi 10.1002/14651858.ED000178). RAISE 1-3 (OSF, doi 10.17605/OSF.IO/FWAUD; version 2.1 was in development in Sept 2025): **the RAISE text itself could not be read in this session, so no item-by-item RAISE check has been done.** Nobody certifies a tool as "Cochrane compliant"; the statement puts responsibility on the review authors. This table says what this project supports and what it does not.

| Expectation (from the statement) | Status here | Gap |
|---|---|---|
| Author accountable for methods and findings, including the decision to use AI | By design a human review team is accountable; the AI only ranks, scores and suggests | No deployed workflow or sign-off template exists yet |
| AI used with human oversight | Humans read every record the rule sends them and resolve disputes (docs/DESIGN_human_in_the_loop.md) | Under the stop-after-K rule, records below the stop are never read by a human. An audit sample of that unread tail is not implemented |
| Justify that the tool is sound and appropriate for this synthesis | Pre-registered, bar-checked validation on 20 held-out cardiology reviews (docs/COMPARISON.md); failures reported | Recall is measured, not certified: lower bound about 0.95-0.96 on the latest test; no per-review pilot or calibration step |
| Pilot or calibrate within the review when uncertain | Not implemented | A per-review pilot (human labels a small sample, check scores) is the missing piece |
| Declare AI that makes or suggests eligibility judgements | Prompts frozen and published (docs/llm_screen_prompt.md, _v3.md), code public | No reporting template; exact model identifiers and run dates are in transcripts, not in a per-run report |
| Report tool, version, date, purpose, stages, justification, validation, interests, funding, limitations, biases | Limitations and failed attempts are documented in COMPARISON.md | Interests/funding statement and per-run tool/version table are missing |
| Share prompts, outputs, data, code where practical | Code, prompts, pre-registrations public; large evidence caches local only | Output scores not archived in the repo |
| Ethics, legal, privacy | Open-access sources only, no patient data, no personal contact details sent to services; Unpaywall not used for that reason | None identified |
| Statement frames AI as a possible second reviewer; single-reviewer abstract screening carries an estimated 13% risk of falsely excluding a relevant study | Our design uses AI as extra reviewers and keeps a human on every kept record | Our recall (about 96-99% measured) has not been compared head to head with human dual screening on these reviews |
| No recall threshold is set by the statement | We pre-registered 98-99% | Not a requirement, but our own bar is not met with certainty |

Bottom line: aligned in design on accountability, human oversight, transparency of prompts and code, and privacy; not yet demonstrated on validation depth, an audit of AI-excluded or unread records, a per-review pilot, and a formal reporting template. "Compliant" should not be claimed.
