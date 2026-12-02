"""Assemble the criteria text shown to the screener: the review's methods-side abstract (results/conclusions stripped)
plus, when available, the review's own full-text eligibility section."""
import re

KEEP = re.compile(r"^(background|objectives?|aims?|purposes?|introduction|context|design|methods?|eligibility|selection criteria|"
                  r"study selection|data sources?|search methods?|criteria|population|participants?)\b", re.I)
DROP = re.compile(r"^(results?|main results?|conclusions?|authors'? conclusions?|findings|interpretation|discussion)\b", re.I)


def abstract_methods(t):
    ab = re.sub(r"<[^>]+>", " ", t.get("abstract") or "")
    parts = [p for p in re.split(r"\n+", ab) if p.strip()]
    keep = []
    labeled = any(re.match(r"^[A-Z][A-Za-z' /&-]{2,40}:", p) for p in parts)
    for p in parts:
        m = re.match(r"^([A-Z][A-Za-z' /&-]{2,40}):\s*(.*)$", p)
        if m:
            if DROP.match(m.group(1)):
                continue
            if KEEP.match(m.group(1)):
                keep.append(p)
        elif not labeled:
            keep.append(p)
    return "\n".join(keep)[:2200]


def build_criteria(t, eligibility=""):
    out = f"REVIEW TITLE: {t['title']}\n{abstract_methods(t)}"
    if eligibility and eligibility.strip():
        out += "\n\nELIGIBILITY CRITERIA (from the review's methods):\n" + eligibility.strip()
    return out
