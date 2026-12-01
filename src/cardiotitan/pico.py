"""PICO derivation for registry records (CT.gov). Missing elements stay None/[] and are flagged in
`missing`; nothing is inferred or invented. `in_scope_ctgov` = interventional cardiology RCT scope
(treatment/prevention/supportive care; randomized; cardiovascular condition ancestry)."""
import re

IN_SCOPE_PURPOSE = {"TREATMENT", "PREVENTION", "SUPPORTIVE_CARE"}
COMPARATOR = {"PLACEBO_COMPARATOR": "placebo", "ACTIVE_COMPARATOR": "active",
              "NO_INTERVENTION": "no_intervention", "SHAM_COMPARATOR": "sham"}
IC_TYPES = {"DEVICE", "PROCEDURE", "RADIATION"}
IC_WORDS = re.compile(r"\b(stent|angioplasty|pci|ablation|catheter|tavi|tavr|valve|pacemaker|defibrillator|icd|crt|"
                      r"bypass|cabg|balloon|occlusion|closure|implant|thrombectomy|atherectomy|revasculari[sz]ation)\b", re.I)


def in_scope_ctgov(r):
    """Randomized, cardiovascular, treatment/prevention/supportive-care trial that tests >=1 intervention.
    Diagnostic-accuracy (DTA), screening and health-services designs are out of scope by user rule."""
    return (r.get("allocation") == "RANDOMIZED" and bool(r.get("cardio_ancestor"))
            and r.get("purpose") in IN_SCOPE_PURPOSE and bool(r.get("interventions")))


def _strip_prefix(n):
    return re.sub(r"^(Drug|Device|Procedure|Biological|Behavioral|Dietary Supplement|Radiation|Genetic|Combination Product|Diagnostic Test|Other)\s*:\s*", "", n or "").strip()


def _experimental_interventions(arms, names, types):
    """Names/types of interventions attached to EXPERIMENTAL arms; fallback to all if arm linkage absent."""
    exp = []
    for a in arms:
        if a.get("type") == "EXPERIMENTAL":
            exp += a.get("interventions") or []
    if not exp:
        return names, types
    en = []
    for x in exp:
        n = _strip_prefix(x)
        if n and n not in en:
            en.append(n)
    et = [t for n, t in zip(names, types) if n in en] or list(types)
    return en, et


def _split_elig(txt):
    if not txt or not txt.strip():
        return None, None
    m = re.split(r"(?i)exclusion criteria\s*:?", txt, maxsplit=1)
    inc = re.sub(r"(?i)inclusion criteria\s*:?", "", m[0]).strip() or None
    exc = m[1].strip() if len(m) > 1 and m[1].strip() else None
    return inc, exc


def derive_pico_ctgov(r):
    missing = []
    inc, exc = _split_elig(r.get("eligibility"))
    if inc is None:
        missing.append("P_eligibility")
    conds = list(r.get("conditions") or [])
    if not conds:
        missing.append("P_conditions")
    arms = r.get("arm_groups") or []
    kinds = [COMPARATOR[a["type"]] for a in arms if a.get("type") in COMPARATOR]
    ckind = kinds[0] if kinds else None
    if ckind is None:
        missing.append("C")
    all_names = list(r.get("interventions") or [])
    all_types = list(r.get("intervention_types") or [])
    names, types = _experimental_interventions(arms, all_names, all_types)
    if not names:
        missing.append("I")
    prim = [dict(measure=o.get("measure"), time=o.get("time")) for o in (r.get("primary_outcome_detail") or []) if o.get("measure")]
    if not prim:
        missing.append("O")
    ic = bool(set(types) & IC_TYPES) or any(IC_WORDS.search(n or "") for n in names)
    return dict(
        nct_id=r.get("nct_id"),
        P=dict(conditions=conds, inclusion=inc, exclusion=exc, sex=r.get("sex"), min_age=r.get("min_age"), max_age=r.get("max_age")),
        I=dict(names=names, types=types, arms=[a.get("label") for a in arms if a.get("type") == "EXPERIMENTAL"],
               interventional_cardiology=ic),
        C=dict(kind=ckind, arms=[a.get("label") for a in arms if a.get("type") in COMPARATOR]),
        O=dict(primary=prim, secondary=list(r.get("secondary_outcomes") or [])),
        missing=missing,
    )
