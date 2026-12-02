# LLM screener prompt v2 (develop on TRAIN reviews only; freeze before any sealed run)

Identical to docs/llm_screen_prompt.md (v1) with two additions:
1. The `criteria` may now end with an "ELIGIBILITY CRITERIA (from the review's methods)" section copied from the review's own full text. Treat it as authoritative:
   it can list interventions, comparators, populations, designs, date ranges or network-meta-analysis nodes that the abstract omits. Include a record if it fits ANY listed
   intervention/comparator node, not only the one in the title.
2. The publication year of each record is NOT provided. Do not exclude a record on date unless the abstract itself clearly shows it is outside the stated range.
Everything else (full-abstract reading, score >= 30 when unsure, output format {pmid: [score, reason]}) is unchanged.
