"""Offline corpus-building tests (written before implementation)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.corpus import build_index, candidates_for, topical_pool, label_review, label_review_pmids, cluster_reviews  # noqa: E402
from cardiotitan.resolve import parse_label  # noqa: E402


def R(pmid, first, year, title="Randomized trial", mesh=("Hypertension",), ptypes=("Randomized Controlled Trial",), abstract=""):
    return dict(pmid=pmid, title=title, abstract=abstract, year=str(year), ptypes=list(ptypes), mesh=list(mesh),
                authors=[(first, "A")], nct=[], isrctn=[], doi="")


def test_index_finds_author_year_within_one_year():
    idx = build_index([R("1", "Carter", 1970), R("2", "Carter", 1985), R("3", "Smith", 1970)])
    c = candidates_for(parse_label("Carter 1970"), idx)
    assert {r["pmid"] for r in c} == {"1"}
    c2 = candidates_for(parse_label("Carter 1971"), idx)
    assert {r["pmid"] for r in c2} == {"1"}


def test_index_acronym_search_in_title_and_abstract():
    idx = build_index([R("1", "Beckett", 2008, title="Treatment of hypertension in the very elderly (HYVET)"), R("2", "X", 2008)])
    c = candidates_for(parse_label("HYVET 2008"), idx)
    assert {r["pmid"] for r in c} == {"1"}


def test_topical_pool_excludes_positives_uncertain_and_future():
    recs = [R(str(i), "A", 2000 + (i % 30), mesh=("Hypertension", "Antihypertensive Agents")) for i in range(100)]
    pool = topical_pool(recs, terms=["hypertension", "antihypertensive agents"], max_year=2010,
                        exclude={"5", "6"}, cap=1000, seed=1)
    ids = {r["pmid"] for r in pool}
    assert "5" not in ids and "6" not in ids
    assert all(int(r["year"]) <= 2010 for r in pool)
    assert len(pool) > 0


def test_label_review_shapes_and_fail_closed():
    recs = [R("1", "Carter", 1970), R("2", "Jones", 1980), R("3", "Other", 1975, mesh=("Hypertension",))]
    idx = build_index(recs)
    rev = dict(review_id="CD000028_pub4", review_year="2020", review_mesh=["Hypertension"],
               studies=[dict(label="Carter 1970", year=1970), dict(label="Nobody 1999", year=1999)])
    out = label_review(rev, idx, recs, cap=100, seed=0)
    assert out["positives"] == ["1"]
    assert out["stats"]["unresolved"] == 1
    assert "1" not in {r["pmid"] for r in out["negatives"]}
    # a review with zero resolved positives yields no negatives (cannot define a topical pool)
    rev2 = dict(rev, studies=[dict(label="Nobody 1999", year=1999)])
    out2 = label_review(rev2, idx, recs, cap=100, seed=0)
    assert out2["positives"] == [] and out2["negatives"] == []


def test_label_review_pmids_requires_universe_membership():
    recs = [R(str(i), "A", 2005, mesh=("Hypertension", "Antihypertensive Agents")) for i in range(1, 60)]
    rev = dict(review_id="PMC1", review_year="2015", review_mesh=["Hypertension"], pmids=["1", "2", "3", "4", "5", "6", "999999"])
    out = label_review_pmids(rev, recs, cap=100, seed=0)
    assert out["positives"] == ["1", "2", "3", "4", "5", "6"]
    assert out["stats"]["not_in_universe"] == 1
    assert not ({"1", "2", "3", "4", "5", "6"} & {r["pmid"] for r in out["negatives"]})


def test_cluster_reviews_groups_overlapping_and_keeps_distinct_apart():
    pos = {"A": {"1", "2", "3", "4", "5"}, "B": {"3", "4", "5", "6", "7"}, "C": {"100", "101", "102", "103", "104"},
           "CD1_pub1": {"200", "201", "202", "203", "204"}}
    cl = cluster_reviews(pos)
    assert cl["A"] == cl["B"]
    assert cl["C"] != cl["A"]
    assert cl["CD1_pub1"] not in (cl["A"], cl["C"])


def test_label_review_reports_match_scores_for_each_positive():
    recs = [R("1", "Carter", 1970), R("2", "Jones", 1980)]
    idx = build_index(recs)
    rev = dict(review_id="CD1_pub1", review_year="2020", review_mesh=["Hypertension"], studies=[dict(label="Carter 1970", year=1970)])
    out = label_review(rev, idx, recs, cap=10, seed=0)
    assert set(out["scores"]) == {"1"} and out["scores"]["1"] >= 5.0
    # exact-year + first author + RCT + MeSH overlap is the strongest possible match for this fixture
    assert out["scores"]["1"] >= 7.0
