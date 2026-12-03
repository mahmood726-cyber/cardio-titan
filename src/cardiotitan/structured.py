"""Structured-field signals that need no abstract reading: publication-type and title flags (not an included primary RCT report) and
ClinicalTrials.gov registry fields keyed by NCT number. Pure functions; no network here."""
import re

SECONDARY_TITLE = re.compile(
    r"rationale and design|design and rationale|study design|study protocol|trial protocol|\bprotocol\b|baseline characteristics|post[- ]?hoc|sub-?group|"
    r"secondary analys|sub-?analys|pooled analys|exploratory analys|long-term follow|extension study|cost[- ]effective|prespecified analys|\bsubstudy\b|sub-study", re.I)
NON_TRIAL_PTYPES = {"Review", "Systematic Review", "Meta-Analysis", "Editorial", "Letter", "Comment", "Observational Study", "Clinical Trial Protocol", "Case Reports",
                    "News", "Published Erratum", "Retraction of Publication", "Practice Guideline", "Guideline"}


def record_flags(title, ptypes):
    """-> dict(sec_title, non_trial_type). ptypes: iterable of PubMed publication types."""
    pt = set(ptypes or [])
    return dict(sec_title=bool(SECONDARY_TITLE.search(title or "")), non_trial_type=bool(pt & NON_TRIAL_PTYPES))


def registry_flags(info):
    """info: dict with allocation, purpose (strings) from ClinicalTrials.gov or None when the record has no NCT.
    -> dict(has_nct, randomized (True/False/None), interventional_treatment). Missing info is None, never guessed."""
    if not info:
        return dict(has_nct=False, randomized=None)
    alloc = info.get("allocation")
    return dict(has_nct=True, randomized=None if alloc in (None, "") else alloc == "RANDOMIZED")
