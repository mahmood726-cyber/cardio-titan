"""Tests for included-trial extraction from PMC JATS (written before the implementation)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.pmc import extract_included  # noqa: E402

JATS = """<article><body>
<sec><title>Introduction</title><p>Prior work <xref ref-type="bibr" rid="B1">1</xref> showed benefit.</p></sec>
<sec><title>Results</title>
 <sec><title>Study selection</title><p>We included <xref ref-type="bibr" rid="B2">2</xref>, <xref ref-type="bibr" rid="B3">3</xref>.</p></sec>
 <p>Consistent with <xref ref-type="bibr" rid="B9">9</xref> (a background study).</p>
 <table-wrap><table><tr><td>Smith <xref ref-type="bibr" rid="B2">2</xref></td></tr>
 <tr><td>Jones <xref ref-type="bibr" rid="B3">3</xref></td></tr><tr><td>Lee <xref ref-type="bibr" rid="B4">4</xref></td></tr>
 <tr><td>Kim <xref ref-type="bibr" rid="B5">5</xref></td></tr><tr><td>Roy <xref ref-type="bibr" rid="B6">6</xref></td></tr></table></table-wrap>
</sec>
<sec><title>Discussion</title><p><xref ref-type="bibr" rid="B7">7</xref></p></sec>
</body><back><ref-list>
<ref id="B1"><pub-id pub-id-type="pmid">101</pub-id></ref><ref id="B2"><pub-id pub-id-type="pmid">102</pub-id></ref>
<ref id="B3"><pub-id pub-id-type="pmid">103</pub-id></ref><ref id="B4"><pub-id pub-id-type="pmid">104</pub-id></ref>
<ref id="B5"><pub-id pub-id-type="pmid">105</pub-id></ref><ref id="B6"><pub-id pub-id-type="pmid">106</pub-id></ref>
<ref id="B7"><pub-id pub-id-type="pmid">107</pub-id></ref><ref id="B9"><pub-id pub-id-type="pmid">109</pub-id></ref>
</ref-list></back></article>"""


def test_tables_preferred_and_background_excluded():
    r = extract_included(JATS)
    assert r["basis"] == "table"
    assert set(r["pmids"]) == {"102", "103", "104", "105", "106"}
    assert "101" not in r["pmids"] and "107" not in r["pmids"] and "109" not in r["pmids"]


def test_fall_back_to_selection_sections_when_few_table_refs():
    small = JATS.replace('<tr><td>Lee <xref ref-type="bibr" rid="B4">4</xref></td></tr>', "")
    r = extract_included(small)
    assert r["basis"] in ("table", "section")
    assert "101" not in r["pmids"] and "107" not in r["pmids"]


def test_malformed_returns_empty_not_raise():
    r = extract_included("<article><body><sec>")
    assert r["pmids"] == [] and r["basis"] == "none"
    assert extract_included("")["pmids"] == []


def test_refs_without_pmid_are_dropped_not_invented():
    x = JATS.replace('<ref id="B3"><pub-id pub-id-type="pmid">103</pub-id></ref>', '<ref id="B3"></ref>')
    assert "103" not in extract_included(x)["pmids"]
