"""Extract a meta-analysis's INCLUDED trials from PMC JATS XML.
Signal: references cited inside tables (study-characteristics tables) > references cited in
study-selection/characteristics sections. Background/intro/discussion citations are never taken.
Refs without a PMID are dropped (never invented)."""
import re
import xml.etree.ElementTree as ET

SEL = re.compile(r"(study selection|selection of studies|characteristics of (the )?(included )?(studies|trials)|"
                 r"included (studies|trials)|description of (the )?(included )?(studies|trials)|study characteristics|"
                 r"trial characteristics|search results|literature search)", re.I)
MIN_TABLE_REFS = 5


def _xrefs(el):
    return {x.get("rid") for x in el.iter("xref") if x.get("ref-type") == "bibr" and x.get("rid")}


def extract_included(xml_text):
    out = dict(pmids=[], basis="none", n_refs=0)
    if not xml_text or not xml_text.strip():
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    rid2pmid = {}
    for ref in root.iter("ref"):
        rid = ref.get("id")
        for pid in ref.iter("pub-id"):
            if pid.get("pub-id-type") == "pmid" and (pid.text or "").strip().isdigit():
                rid2pmid[rid] = pid.text.strip()
    out["n_refs"] = len(rid2pmid)
    body = root.find("body")
    if body is None:
        return out
    table_ids = set()
    for tw in body.iter("table-wrap"):
        table_ids |= _xrefs(tw)
    sec_ids = set()
    for sec in body.iter("sec"):
        t = sec.find("title")
        if t is not None and SEL.search("".join(t.itertext())):
            sec_ids |= _xrefs(sec)
    tab = sorted({rid2pmid[r] for r in table_ids if r in rid2pmid})
    sec = sorted({rid2pmid[r] for r in (table_ids | sec_ids) if r in rid2pmid})
    if len(tab) >= MIN_TABLE_REFS:
        out.update(pmids=tab, basis="table")
    elif sec:
        out.update(pmids=sec, basis="section")
    return out


CHAR_TABLE = re.compile(r"(characteristic|included (studies|trials)|summary of (the )?(included )?(studies|trials)|"
                        r"baseline|study and patient|trial and patient|studies? (included|details))", re.I)
NOT_CHAR = re.compile(r"(exclud|risk of bias|quality|certainty|grade|sensitivity|subgroup|heterogeneity)", re.I)


def extract_strict(xml_text):
    """Stricter included-trial extraction: ONLY references cited in tables whose label/caption says 'characteristics of included
    studies' (or equivalent). Cleaner positives than extract_included (which accepts any table); may return nothing."""
    out = dict(pmids=[], basis="none", n_refs=0)
    if not xml_text or not xml_text.strip():
        return out
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return out
    rid2pmid = {}
    for ref in root.iter("ref"):
        for pid in ref.iter("pub-id"):
            if pid.get("pub-id-type") == "pmid" and (pid.text or "").strip().isdigit():
                rid2pmid[ref.get("id")] = pid.text.strip()
    out["n_refs"] = len(rid2pmid)
    body = root.find("body")
    if body is None:
        return out
    ids = set()
    for tw in body.iter("table-wrap"):
        cap = tw.find("caption")
        head = (tw.findtext("label") or "") + " " + ("".join(cap.itertext()) if cap is not None else "")
        if CHAR_TABLE.search(head) and not NOT_CHAR.search(head):
            ids |= _xrefs(tw)
    pm = sorted({rid2pmid[r] for r in ids if r in rid2pmid})
    if pm:
        out.update(pmids=pm, basis="characteristics_table")
    return out


ELIG_TITLE = re.compile(r"(eligib|inclusion criteria|exclusion criteria|selection criteria|criteria for (considering|including)|"
                        r"types of (studies|participants|interventions))", re.I)
BAD_ANCESTOR = re.compile(r"(result|discussion|conclusion|finding|abstract)", re.I)


def extract_eligibility(xml_text, max_chars=3500):
    """Text of the review's own eligibility/inclusion-criteria section(s) from PMC JATS. Methods side only:
    any section with a Results/Discussion/Conclusion ancestor is skipped (it would describe outcomes, not criteria)."""
    if not xml_text or not xml_text.strip():
        return ""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return ""
    body = root.find("body")
    if body is None:
        return ""
    parent = {c: p for p in body.iter() for c in p}
    parts = []
    for sec in body.iter("sec"):
        t = sec.find("title")
        if t is None or not ELIG_TITLE.search("".join(t.itertext())):
            continue
        anc, bad, node = sec, False, sec
        while node in parent:
            node = parent[node]
            if node.tag == "sec":
                at = node.find("title")
                if at is not None and BAD_ANCESTOR.search("".join(at.itertext())):
                    bad = True
                    break
        if bad or BAD_ANCESTOR.search("".join(t.itertext())):
            continue
        txt = " ".join("".join(p.itertext()).strip() for p in sec.findall("p"))
        if txt.strip():
            parts.append(re.sub(r"\s+", " ", txt))
    return " ".join(parts)[:max_chars]
