"""Regression: a numbered search table whose lines cite themselves or fan out exponentially must not exhaust memory (seen on a real review)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.searchstr import extract_pubmed_query  # noqa: E402


def test_fanning_table_returns_none_quickly():
    t = "#1 a[tiab] #2 #1 OR #1 #3 #2 OR #2 " + " ".join(f"#{k} #{k-1} OR #{k-1}" for k in range(4, 40))
    assert extract_pubmed_query(t) is None


def test_self_reference_is_not_expanded():
    t = "#1 a[tiab] #2 b[tiab] OR #2 #3 c[tiab] #4 #1 AND #3"
    q = extract_pubmed_query(t)
    assert q is None or "#2" not in q.replace("(", "").replace(")", "").split("b[tiab] OR")[0]


def test_normal_table_still_expands():
    t = "#1 a[tiab] OR b[mesh] #2 c[tiab] #3 d[tiab] #4 #1 AND #2 AND #3"
    q = extract_pubmed_query(t)
    assert q is not None and "a[tiab]" in q and "#" not in q
