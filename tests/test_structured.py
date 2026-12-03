import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.structured import record_flags, registry_flags  # noqa: E402


def test_secondary_title_and_non_trial_type_flags():
    assert record_flags("Rationale and design of the XYZ trial", ["Journal Article"])["sec_title"]
    assert record_flags("Post hoc analysis of ABC", [])["sec_title"]
    assert record_flags("Effects of drug A on outcomes: a randomized trial", ["Randomized Controlled Trial"]) == dict(sec_title=False, non_trial_type=False)
    assert record_flags("x", ["Meta-Analysis"])["non_trial_type"]
    assert not record_flags("x", ["Comparative Study", "Randomized Controlled Trial"])["non_trial_type"]


def test_registry_flags_never_guess_missing():
    assert registry_flags(None) == dict(has_nct=False, randomized=None)
    assert registry_flags({"allocation": ""})["randomized"] is None
    assert registry_flags({"allocation": "RANDOMIZED"})["randomized"] is True
    assert registry_flags({"allocation": "NON_RANDOMIZED"})["randomized"] is False
