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
