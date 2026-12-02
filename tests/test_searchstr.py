import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.searchstr import extract_pubmed_query, balanced  # noqa: E402

NUMBERED = ('Table 1 Search strategy on PubMed. Search Query #1 "Heart Failure, Diastolic"[Mesh] #2 "diastolic heart failure"[Title/Abstract] OR '
            '"heart failure preserved ejection fraction"[Title/Abstract] #3 #1 OR #2 #4 "Exercise"[MeSH Terms] #5 "Exercise"[Title/Abstract] OR '
            '"Walking"[Title/Abstract] #6 #4 OR #5 #7 #3 AND #6 Results were limited to humans.')
SINGLE = ('2.2 Literature search strategy. The search terms included: (“resistance training”[MeSH Terms] OR “resistance training”[All Fields]) AND '
          '(“blood vessels”[MeSH Terms] OR “vascular”[All Fields] OR “arterial stiffness”[All Fields]) AND randomized controlled trial[pt]. Two reviewers screened.')


def test_numbered_list_is_combined_into_one_boolean_query():
    q = extract_pubmed_query(NUMBERED)
    assert q is not None and balanced(q)
    assert '"Heart Failure, Diastolic"[Mesh]' in q and '"Walking"[Title/Abstract]' in q and " AND " in q
    assert "#" not in q


def test_single_boolean_string_with_smart_quotes_is_normalised():
    q = extract_pubmed_query(SINGLE)
    assert q is not None and balanced(q)
    assert "“" not in q and "”" not in q
    assert '"resistance training"[MeSH Terms]' in q and "arterial stiffness" in q


def test_prose_without_a_strategy_returns_none():
    assert extract_pubmed_query("We searched PubMed and Embase for randomized trials of exercise in heart failure.") is None
    assert extract_pubmed_query("") is None
    assert extract_pubmed_query('Only one tag "x"[tiab] here.') is None


def test_unbalanced_or_truncated_query_is_rejected():
    assert extract_pubmed_query('((("a"[tiab] OR "b"[tiab]) AND ("c"[tiab] OR "d"[tiab]) AND "e"[tiab]') is None
