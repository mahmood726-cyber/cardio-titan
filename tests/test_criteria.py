import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.criteria import abstract_methods, build_criteria  # noqa: E402

T = dict(title="Statins for VTE", abstract="BACKGROUND: VTE is common.\nOBJECTIVES: To assess statins.\nMETHODS: RCTs in adults.\nRESULTS: 12 trials, RR 0.8.\nCONCLUSIONS: Statins reduce VTE.")


def test_abstract_methods_drops_results_and_conclusions():
    a = abstract_methods(T)
    assert "To assess statins" in a and "RCTs in adults" in a
    assert "RR 0.8" not in a and "Statins reduce VTE" not in a


def test_build_criteria_appends_eligibility_and_marks_it():
    c = build_criteria(T, "Adults with no prior VTE; trials of at least 12 weeks; published 2010-2024.")
    assert c.startswith("REVIEW TITLE: Statins for VTE")
    assert "ELIGIBILITY CRITERIA (from the review's methods):" in c
    assert "published 2010-2024" in c


def test_build_criteria_without_eligibility_equals_abstract_only():
    c = build_criteria(T, "")
    assert "ELIGIBILITY CRITERIA" not in c and "To assess statins" in c


def test_html_single_line_pmc_abstract_has_results_stripped():
    t = dict(title="Exercise for AF", abstract="<h4>Background</h4>AF is common.<h4>Methods</h4>We searched PubMed for RCTs in adults.<h4>Results</h4>Ten RCTs (n=1013) met criteria; RR 0.8.<h4>Conclusions</h4>Exercise helps.")
    a = abstract_methods(t)
    assert "We searched PubMed" in a and "AF is common" in a
    assert "Ten RCTs" not in a and "RR 0.8" not in a and "Exercise helps" not in a


def test_unstructured_abstract_drops_effect_size_sentences():
    t = dict(title="Colchicine for MACE", abstract="We searched PubMed and Embase for randomized trials of colchicine in coronary disease. "
             "Colchicine significantly reduced MACE, HR 0.79 (95% CI 0.67-0.94, p = 0.006). Subgroup analysis showed benefit (RR 0.75; 95% CI 0.62-0.89). "
             "Eligible participants were adults with stable coronary disease.")
    a = abstract_methods(t)
    assert "We searched PubMed" in a and "Eligible participants were adults" in a
    assert "HR 0.79" not in a and "RR 0.75" not in a and "95% CI" not in a
