"""PICO derivation + scope filter tests (written before implementation)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.pico import derive_pico_ctgov, in_scope_ctgov  # noqa: E402


def base(**kw):
    r = dict(
        nct_id="NCT00000001", title="Drug A vs placebo in heart failure", conditions=["Heart Failure"],
        allocation="RANDOMIZED", purpose="TREATMENT", cardio_ancestor=True,
        eligibility="Inclusion Criteria:\n- Age >= 18\n- LVEF < 40%\nExclusion Criteria:\n- Pregnancy",
        sex="ALL", min_age="18 Years", max_age=None,
        arm_groups=[
            dict(label="Drug A", type="EXPERIMENTAL", description="10 mg daily", interventions=["Drug: Drug A"]),
            dict(label="Placebo", type="PLACEBO_COMPARATOR", description="matching placebo", interventions=["Drug: Placebo"]),
        ],
        interventions=["Drug A", "Placebo"], intervention_types=["DRUG", "DRUG"],
        primary_outcome_detail=[dict(measure="CV death or HF hospitalisation", time="24 months")],
        pmids=[], status="COMPLETED",
    )
    r.update(kw)
    return r


def test_full_pico_present():
    p = derive_pico_ctgov(base())
    assert p["P"]["conditions"] == ["Heart Failure"] and "LVEF < 40%" in p["P"]["inclusion"]
    assert p["I"]["names"] == ["Drug A"] and p["I"]["types"] == ["DRUG"]
    assert p["C"]["kind"] == "placebo"
    assert p["O"]["primary"][0]["measure"].startswith("CV death")
    assert p["missing"] == []


def test_missing_elements_are_null_and_flagged_not_invented():
    p = derive_pico_ctgov(base(arm_groups=[], eligibility="", primary_outcome_detail=[]))
    assert p["C"]["kind"] is None and p["P"]["inclusion"] is None and p["O"]["primary"] == []
    assert set(p["missing"]) >= {"C", "O", "P_eligibility"}


def test_comparator_kinds():
    act = base(arm_groups=[dict(label="A", type="EXPERIMENTAL", description="", interventions=[]),
                           dict(label="B", type="ACTIVE_COMPARATOR", description="", interventions=[])])
    assert derive_pico_ctgov(act)["C"]["kind"] == "active"
    none = base(arm_groups=[dict(label="A", type="EXPERIMENTAL", description="", interventions=[]),
                            dict(label="B", type="NO_INTERVENTION", description="", interventions=[])])
    assert derive_pico_ctgov(none)["C"]["kind"] == "no_intervention"
    sham = base(arm_groups=[dict(label="A", type="EXPERIMENTAL", description="", interventions=[]),
                            dict(label="B", type="SHAM_COMPARATOR", description="", interventions=[])])
    assert derive_pico_ctgov(sham)["C"]["kind"] == "sham"


def test_scope_filter():
    assert in_scope_ctgov(base())
    assert not in_scope_ctgov(base(purpose="DIAGNOSTIC"))
    assert not in_scope_ctgov(base(purpose="SCREENING"))
    assert not in_scope_ctgov(base(purpose="HEALTH_SERVICES_RESEARCH"))
    assert not in_scope_ctgov(base(allocation="NON_RANDOMIZED"))
    assert not in_scope_ctgov(base(cardio_ancestor=False))
    assert in_scope_ctgov(base(purpose="PREVENTION"))
    assert in_scope_ctgov(base(purpose="SUPPORTIVE_CARE"))


def test_interventional_cardiology_subset_flag():
    arms = [dict(label="DES", type="EXPERIMENTAL", description="", interventions=["Device: Drug-eluting stent"]),
            dict(label="BMS", type="ACTIVE_COMPARATOR", description="", interventions=["Device: Bare-metal stent"])]
    dev = derive_pico_ctgov(base(intervention_types=["DEVICE", "DEVICE"], interventions=["Drug-eluting stent", "Bare-metal stent"], arm_groups=arms))
    assert dev["I"]["interventional_cardiology"] is True
    drug = derive_pico_ctgov(base())
    assert drug["I"]["interventional_cardiology"] is False


def test_no_intervention_means_out_of_scope():
    assert not in_scope_ctgov(base(interventions=[]))


def test_comparator_intervention_not_counted_as_I():
    p = derive_pico_ctgov(base())
    assert "Placebo" not in p["I"]["names"]
