"""Universe table builders: registry rows (CT.gov, structured PICO) + PubMed-only trial rows (PICO left null, never invented)."""
from .pico import derive_pico_ctgov, in_scope_ctgov

RCT_TYPES = {"Randomized Controlled Trial", "Controlled Clinical Trial"}


def ctgov_rows(records):
    out = []
    for r in records:
        if not in_scope_ctgov(r):
            continue
        p = derive_pico_ctgov(r)
        out.append(dict(
            key=r["nct_id"], source="ctgov", nct_id=r["nct_id"], pmid=None, title=r.get("title"), year=(r.get("start") or "")[:4] or None,
            status=r.get("status"), purpose=r.get("purpose"),
            P_conditions=p["P"]["conditions"], P_inclusion=p["P"]["inclusion"], P_exclusion=p["P"]["exclusion"],
            P_sex=p["P"]["sex"], P_min_age=p["P"]["min_age"], P_max_age=p["P"]["max_age"],
            I_names=p["I"]["names"], I_types=p["I"]["types"], I_interventional_cardiology=p["I"]["interventional_cardiology"],
            C_kind=p["C"]["kind"], C_arms=p["C"]["arms"], O_primary=p["O"]["primary"], O_secondary=p["O"]["secondary"],
            pico_missing=p["missing"], pmids_registry=list(r.get("pmids") or []),
        ))
    return out


def pubmed_only_rows(papers, registry_rows):
    linked_pmids = {p for r in registry_rows for p in r["pmids_registry"]}
    reg_ncts = {r["nct_id"] for r in registry_rows}
    out = []
    for a in papers:
        if not (set(a.get("ptypes", [])) & RCT_TYPES):
            continue
        if a["pmid"] in linked_pmids or (set(a.get("nct", [])) & reg_ncts):
            continue
        out.append(dict(
            key="PMID" + a["pmid"], source="pubmed", nct_id=(a["nct"][0] if a.get("nct") else None), pmid=a["pmid"], title=a["title"],
            year=a.get("year") or None, status=None, purpose=None, P_conditions=None, P_inclusion=None, P_exclusion=None, P_sex=None,
            P_min_age=None, P_max_age=None, I_names=None, I_types=None, I_interventional_cardiology=None, C_kind=None, C_arms=None,
            O_primary=None, O_secondary=None, pico_missing=["P", "I", "C", "O"], pmids_registry=[],
        ))
    return out


def link_stats(registry_rows, papers):
    pm = {a["pmid"] for a in papers}
    paper_ncts = {n for a in papers for n in a.get("nct", [])}  # O(N) set, not O(registry x papers)
    n_with = sum(1 for r in registry_rows if r["pmids_registry"] or r["nct_id"] in paper_ncts)
    return dict(registry_total=len(registry_rows), registry_with_pubmed=n_with, pubmed_total=len(pm))
