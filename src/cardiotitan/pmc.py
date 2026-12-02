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
