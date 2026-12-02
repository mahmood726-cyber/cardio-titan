import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.realistic import build_query, lexical_scores, keep_mask  # noqa: E402
import numpy as np  # noqa: E402


def test_query_uses_non_generic_mesh_or_group_with_rct_filter():
    q = build_query(["Humans", "Heart Failure", "Randomized Controlled Trials as Topic", "Exercise Therapy", "Aged", "Quality of Life", "Stroke Volume", "Biomarkers"], 2019)
    assert '"Heart Failure"[MeSH Terms]' in q and '"Exercise Therapy"[MeSH Terms]' in q
    assert "Humans" not in q and "Aged" not in q and "Randomized Controlled Trials as Topic" not in q
    assert q.count("[MeSH Terms]") == 3                      # at most 3 topical terms
    assert '"randomized controlled trial"[pt]' in q and " OR " in q
    assert build_query(["Humans", "Aged"], 2019) is None      # nothing topical -> refuse to invent a query


def test_lexical_scores_rank_topical_above_offtopic():
    crit = "Exercise training in heart failure"
    docs = [dict(title="Exercise training improves heart failure outcomes", abstract="", mesh='["Heart Failure"]'),
            dict(title="Antibiotic duration in otitis media", abstract="children ear infection", mesh='["Otitis Media"]')]
    s = lexical_scores(crit, ["Heart Failure"], docs)
    assert s[0] > s[1]


def test_keep_mask_keeps_requested_fraction_and_top_ranked():
    s = np.array([0.9, 0.1, 0.5, 0.3, 0.7, 0.2, 0.8, 0.4, 0.6, 0.0])
    m = keep_mask(s, 0.3)
    assert m.sum() == 3 and set(np.flatnonzero(m)) == {0, 6, 4}
    assert keep_mask(s, 1.0).all()
