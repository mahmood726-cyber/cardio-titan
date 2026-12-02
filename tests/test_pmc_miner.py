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


JATS_TABLES = """<article><body><sec><title>Results</title>
<table-wrap><label>Table 1</label><caption><title>Characteristics of included studies</title></caption><table><tr><td>A <xref ref-type="bibr" rid="B1">1</xref></td></tr>
<tr><td>B <xref ref-type="bibr" rid="B2">2</xref></td></tr></table></table-wrap>
<table-wrap><label>Table 2</label><caption><title>Risk of bias summary</title></caption><table><tr><td>C <xref ref-type="bibr" rid="B3">3</xref></td></tr></table></table-wrap>
<table-wrap><label>Table 3</label><caption><title>Excluded trials and reasons</title></caption><table><tr><td>D <xref ref-type="bibr" rid="B4">4</xref></td></tr></table></table-wrap>
</sec></body><back><ref-list>
<ref id="B1"><pub-id pub-id-type="pmid">201</pub-id></ref><ref id="B2"><pub-id pub-id-type="pmid">202</pub-id></ref>
<ref id="B3"><pub-id pub-id-type="pmid">203</pub-id></ref><ref id="B4"><pub-id pub-id-type="pmid">204</pub-id></ref></ref-list></back></article>"""


def test_strict_extraction_uses_only_characteristics_tables():
    from cardiotitan.pmc import extract_strict
    r = extract_strict(JATS_TABLES)
    assert set(r["pmids"]) == {"201", "202"}
    assert r["basis"] == "characteristics_table"


def test_strict_extraction_returns_none_when_no_characteristics_table():
    from cardiotitan.pmc import extract_strict
    r = extract_strict(JATS_TABLES.replace("Characteristics of included studies", "Miscellaneous"))
    assert r["pmids"] == [] and r["basis"] == "none"


JATS_ELIG = """<article><body>
<sec><title>Methods</title>
 <sec><title>Eligibility criteria</title><p>We included randomized trials comparing SGLT2 inhibitors, GLP-1 receptor agonists or their combination with placebo or each other in adults with type 2 diabetes. Studies published 2015 to 2024.</p><p>Trials of fewer than 12 weeks were excluded.</p></sec>
 <sec><title>Data extraction</title><p>Two reviewers extracted data.</p></sec>
</sec>
<sec><title>Results</title><p>Eligibility was met by 40 trials.</p></sec>
</body></article>"""


def test_extract_eligibility_returns_only_the_criteria_section():
    from cardiotitan.pmc import extract_eligibility
    t = extract_eligibility(JATS_ELIG)
    assert "SGLT2 inhibitors" in t and "fewer than 12 weeks" in t
    assert "Two reviewers extracted data" not in t and "40 trials" not in t


def test_extract_eligibility_empty_when_absent_or_malformed():
    from cardiotitan.pmc import extract_eligibility
    assert extract_eligibility("") == ""
    assert extract_eligibility("<article><body><sec>") == ""
    assert extract_eligibility("<article><body><sec><title>Results</title><p>x</p></sec></body></article>") == ""


JATS_ELIG_LEAK = """<article><body>
<sec><title>Methods</title><sec><title>Eligibility criteria</title><p>Adults with heart failure; RCTs only.</p></sec></sec>
<sec><title>Results</title>
 <sec><title>Study selection</title><p>Of 376 documents, 20 documents were deemed suitable for inclusion.</p></sec>
 <sec><title>Inclusion of studies</title><p>We included 20 trials.</p></sec>
</sec>
<sec><title>Discussion</title><sec><title>Eligibility considerations</title><p>Future work.</p></sec></sec>
</body></article>"""


def test_eligibility_never_taken_from_results_or_discussion():
    from cardiotitan.pmc import extract_eligibility
    t = extract_eligibility(JATS_ELIG_LEAK)
    assert "Adults with heart failure" in t
    assert "376 documents" not in t and "We included 20 trials" not in t and "Future work" not in t
