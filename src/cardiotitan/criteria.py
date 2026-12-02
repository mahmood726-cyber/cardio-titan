"""Assemble the criteria text shown to the screener: the review's methods-side abstract (results/conclusions stripped)
plus, when available, the review's own full-text eligibility section."""
import re

KEEP = re.compile(r"^(background|objectives?|aims?|purposes?|introduction|context|design|methods?|eligibility|selection criteria|"
                  r"study selection|data sources?|search methods?|criteria|population|participants?)\b", re.I)
DROP = re.compile(r"^(results?|main results?|conclusions?|authors'? conclusions?|findings|interpretation|discussion)\b", re.I)

# a sentence reporting an effect size / interval / p-value is a result, never a criterion
STAT = re.compile(r"(\b(RR|OR|HR|MD|SMD|WMD|IRR)\b\s*[=:(]?\s*-?\d|95\s*%\s*(CI|confidence)|\bp\s*[<=>]\s*0?\.\d|\bI2\s*=)", re.I)


def _drop_stat_sentences(text):
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z(])", text)
    return " ".join(x for x in sents if not STAT.search(x))


def abstract_methods(t):
    ab = t.get("abstract") or ""
    ab = re.sub(r"<h\d[^>]*>\s*([^<]{2,40}?)\s*</h\d>", lambda m: "\n" + m.group(1).strip() + ": ", ab, flags=re.I)  # headings -> labeled lines
    ab = re.sub(r"<[^>]+>", " ", ab)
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
    return _drop_stat_sentences("\n".join(keep))[:2200]


def build_criteria(t, eligibility=""):
    out = f"REVIEW TITLE: {t['title']}\n{abstract_methods(t)}"
    if eligibility and eligibility.strip():
        out += "\n\nELIGIBILITY CRITERIA (from the review's methods):\n" + eligibility.strip()
    return out
