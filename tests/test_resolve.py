"""Tests for study-label -> PMID resolution. Written before the implementation.
Pure-function tests use synthetic dicts shaped like pubmed.parse_articles output."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.resolve import parse_label, score_candidate, choose  # noqa: E402


def rec(pmid, first, year, title="A randomized trial", ptypes=("Randomized Controlled Trial",), mesh=("Hypertension",), authors=None, abstract=""):
    return dict(pmid=pmid, title=title, abstract=abstract, year=str(year), ptypes=list(ptypes),
                mesh=list(mesh), authors=authors or [(first, "A")])


def test_parse_plain_surname_year():
    p = parse_label("Carter 1970")
    assert p["kind"] == "surname" and p["name"] == "carter" and p["year"] == 1970


def test_parse_suffix_letters_and_accents():
    assert parse_label("Smith 2005a")["year"] == 2005
    assert parse_label("Müller 2001")["name"] == "muller"
    assert parse_label("van der Berg 2001")["name"] == "van der berg"


def test_parse_acronym():
    p = parse_label("HYVET 2008")
    assert p["kind"] == "acronym" and p["name"] == "hyvet" and p["year"] == 2008
    assert parse_label("MRC-O 1992")["kind"] == "acronym"
    assert parse_label("SHEP-P 1989")["kind"] == "acronym"


def test_parse_garbage_fails_closed():
    assert parse_label("") is None
    assert parse_label("no year here") is None
    assert parse_label(None) is None


def test_matching_author_year_scores_high_and_wrong_year_rejected():
    rv = ["Hypertension"]
    good = score_candidate(parse_label("Carter 1970"), rec("1", "Carter", 1970), rv)
    off1 = score_candidate(parse_label("Carter 1970"), rec("2", "Carter", 1971), rv)
    far = score_candidate(parse_label("Carter 1970"), rec("3", "Carter", 1985), rv)
    wrong_author = score_candidate(parse_label("Carter 1970"), rec("4", "Smith", 1970), rv)
    assert good > off1 > far
    assert good > wrong_author + 2
    assert far < 0


def test_acronym_must_appear_in_text():
    rv = ["Hypertension"]
    hit = score_candidate(parse_label("HYVET 2008"), rec("1", "Beckett", 2008, title="Treatment of hypertension in patients 80 years or older (HYVET)"), rv)
    miss = score_candidate(parse_label("HYVET 2008"), rec("2", "Beckett", 2008, title="Something unrelated"), rv)
    assert hit > miss + 4


def test_choose_requires_margin_and_threshold():
    rv = ["Hypertension"]
    lab = parse_label("Carter 1970")
    only = [rec("1", "Carter", 1970)]
    assert choose(lab, only, rv)["pmid"] == "1"
    # two equally good candidates -> ambiguous, no silent pick
    two = [rec("1", "Carter", 1970), rec("2", "Carter", 1970)]
    r = choose(lab, two, rv)
    assert r["pmid"] is None and r["status"] == "ambiguous" and set(r["uncertain"]) == {"1", "2"}
    # nothing plausible -> unresolved, never invent
    r = choose(lab, [rec("9", "Zed", 1999)], rv)
    assert r["pmid"] is None and r["status"] == "unresolved"
    assert choose(lab, [], rv)["status"] == "unresolved"
