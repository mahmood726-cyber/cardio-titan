"""Universe table: one row per cardiology interventional RCT, PICO + cross-source links. Written before implementation."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.universe import ctgov_rows, pubmed_only_rows, link_stats  # noqa: E402


def ct(nct, pmids=(), purpose="TREATMENT", cardio=True, interventions=("Drug A",)):
    if not interventions:  # a registry record with no interventions at all
        return dict(nct_id=nct, title=f"Trial {nct}", conditions=["Heart Failure"], allocation="RANDOMIZED", purpose=purpose,
                    cardio_ancestor=cardio, eligibility="", arm_groups=[], interventions=[], intervention_types=[],
                    primary_outcome_detail=[], secondary_outcomes=[], pmids=list(pmids), status="COMPLETED", start="2015-01")
    return dict(nct_id=nct, title=f"Trial {nct}", conditions=["Heart Failure"], allocation="RANDOMIZED", purpose=purpose,
                cardio_ancestor=cardio, eligibility="Inclusion Criteria:\n- Adults", sex="ALL", min_age="18 Years", max_age=None,
                arm_groups=[dict(label="A", type="EXPERIMENTAL", description="", interventions=[f"Drug: {i}" for i in interventions]),
                            dict(label="P", type="PLACEBO_COMPARATOR", description="", interventions=["Drug: Placebo"])],
                interventions=list(interventions) + ["Placebo"], intervention_types=["DRUG"] * (len(interventions) + 1),
                primary_outcome_detail=[dict(measure="Death", time="1y")], secondary_outcomes=[], pmids=list(pmids),
                status="COMPLETED", start="2015-01", has_results=False)


def pm(pmid, nct=(), ptypes=("Randomized Controlled Trial",)):
    return dict(pmid=pmid, title=f"Paper {pmid}", abstract="x", year="2018", ptypes=list(ptypes), mesh=["Heart Failure"], nct=list(nct), authors=[("A", "B")])


def test_ctgov_rows_only_in_scope_with_pico_columns():
    rows = ctgov_rows([ct("NCT1"), ct("NCT2", purpose="DIAGNOSTIC"), ct("NCT3", cardio=False), ct("NCT4", interventions=())])
    ids = [r["nct_id"] for r in rows]
    assert ids == ["NCT1"]
    r = rows[0]
    for col in ("P_conditions", "P_inclusion", "I_names", "C_kind", "O_primary", "pico_missing", "pmids_registry"):
        assert col in r
    assert r["I_names"] == ["Drug A"] and r["C_kind"] == "placebo"


def test_pubmed_rows_link_to_registry_both_directions():
    reg = ctgov_rows([ct("NCT1", pmids=["10"]), ct("NCT5")])
    papers = [pm("10"), pm("11", nct=["NCT5"]), pm("12"), pm("13", ptypes=("Review",))]
    rows = pubmed_only_rows(papers, reg)
    byp = {r["pmid"]: r for r in rows}
    assert "10" not in byp and "11" not in byp          # linked to a registry row -> not a PubMed-only row
    assert "12" in byp                                  # unlinked RCT paper stays, PICO fields null (never invented)
    assert byp["12"]["P_conditions"] is None and byp["12"]["I_names"] is None
    assert "13" not in byp                              # not an RCT publication type
    st = link_stats(reg, papers)
    assert st["registry_with_pubmed"] == 2 and st["registry_total"] == 2
