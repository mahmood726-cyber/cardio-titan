# Pre-registration AD: previous-meta-analysis window (update-review idea), written before any result

Date: 2026-12-05. Idea: when an earlier meta-analysis exists on the same question, its included trials are already known and new includes are mostly published after its search, so screening can concentrate on records after the earlier review's date.

## Data (existing, no new AI scoring)
- Target reviews: the 24 reviews in pools_u (14), pools_u2 (6) and pools_ab4 (4).
- Candidate previous reviews: every review in data/processed/pmc_reviews*.json, u_reviews.json, u2_reviews.json, ab_reviews.json (open-access, mined earlier), deduplicated by review id.

## Definitions (frozen now)
- Previous review of a target: among other candidate reviews with review year <= the target's year and at least 2 included PMIDs in common with the target's table-verified included list, the one with the most shared PMIDs; ties go to the later year. Targets with none have "no previous review in corpus" and are reported separately.
- Cutoff year = previous review's publication year minus 1 (search dates are not in the mined data; this is conservative).
- For each target include in the pool: covered if its PMID is in the previous review's included list; new-after-cutoff if not covered and published in or after the cutoff year; missed-before-cutoff if neither.
- Hits after cutoff: sampled negatives weighted to real-search scale, share published in or after the cutoff year.

## Bars (fixed now)
- Bar 1: among targets with a previous review, at least 98% of pooled includes are covered or new-after-cutoff (so a window-restricted screen plus the previous list loses at most 2%).
- Bar 2: hits after the cutoff are at most 50% of all hits in those targets (the window at least halves the reading).
- Both bars are reported pooled and per review; nothing is relaxed afterwards.

## Stated limits
- The previous reviews come from our own mined open-access corpus, so many targets will have none; the idea may be stronger in practice than measurable here.
- A previous review may itself be incomplete or have a narrower question; trials it did not include but which predate it are "missed-before-cutoff" and would be lost by the window.
- Publication year is a coarse proxy for the search date.
