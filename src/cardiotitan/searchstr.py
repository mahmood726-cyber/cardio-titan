"""Extract an executable PubMed query from a review's full text (numbered '#1 ... #n' tables or a single boolean string). Fail closed: None if unsure."""
import re

TAG = re.compile(r'\[(MeSH( Terms)?|Mesh|tiab|Title/Abstract|All Fields|ti|ab|tw|pt|Majr|MeSH Major Topic|Text Word)\]', re.I)
MAX_EXPANDED = 20000
SMART = {"“": '"', "”": '"', "„": '"', "″": '"', "‘": "'", "’": "'", " ": " "}


def _norm(t):
    for k, v in SMART.items():
        t = t.replace(k, v)
    return re.sub(r"\s+", " ", t)


def balanced(q):
    d = 0
    inq = False
    for ch in q:
        if ch == '"':
            inq = not inq
        elif not inq:
            d += ch == "("
            d -= ch == ")"
            if d < 0:
                return False
    return d == 0 and not inq


def _numbered(t):
    """Definitions appear in order #1, #2, ... and a definition may only reference EARLIER numbers, so the first '#(n+1)' after '#n' starts the next definition."""
    m1 = re.search(r"#1\b", t)
    if not m1:
        return None
    defs, pos, n = {}, m1.end(), 1
    while True:
        nxt = re.search(rf"#{n + 1}\b", t[pos:])
        if not nxt:
            body = t[pos:]
            body = re.split(r"\s+(?:Results|Filters|Limits|Search date|Date|Notes?|Abbreviations)\b", body, maxsplit=1)[0]
            defs[n] = body.strip()
            break
        defs[n] = t[pos:pos + nxt.start()].strip()
        pos += nxt.end()
        n += 1
        if n > 60:
            return None
    if len(defs) < 3 or any(not v for v in defs.values()):
        return None

    memo = {}

    def expand(k, depth=0):
        # A line may reference only LOWER-numbered lines (never itself or a later one); memoised and size-capped so a self-referential or
        # exponentially fanning table cannot exhaust memory (a MemoryError was seen on a real review table).
        if depth > 15 or k not in defs:
            return None
        if k in memo:
            return memo[k]
        def rep(m):
            j = int(m.group(1))
            sub = expand(j, depth + 1) if j < k else None
            return "(" + sub + ")" if sub else m.group(0)
        out = re.sub(r"#(\d{1,2})\b", rep, defs[k])
        if len(out) > MAX_EXPANDED:
            out = None
        memo[k] = out
        return out

    q = expand(max(defs))
    return q.strip() if q else None


def _boolean_run(t):
    best = None
    for m in re.finditer(r"\(", t):
        i, d, inq = m.start(), 0, False
        for j in range(i, min(len(t), i + 9000)):
            ch = t[j]
            if ch == '"':
                inq = not inq
            elif not inq:
                d += ch == "("
                d -= ch == ")"
                if d == 0:
                    cand = t[i:j + 1]
                    # greedily extend with ' AND|OR|NOT (' groups / bare terms
                    k = j + 1
                    while True:
                        m2 = re.match(r"\s+(AND|OR|NOT)\s+(\(|\"?[\w\-\* ]{2,60}\"?(\[[^\]]+\])?)", t[k:])
                        if not m2:
                            break
                        if m2.group(2) == "(":
                            dd, jj, inq2 = 0, k + m2.end() - 1, False
                            while jj < len(t) and jj < k + 9000:
                                c2 = t[jj]
                                if c2 == '"':
                                    inq2 = not inq2
                                elif not inq2:
                                    dd += c2 == "("
                                    dd -= c2 == ")"
                                    if dd == 0:
                                        break
                                jj += 1
                            if dd != 0:
                                break
                            k = jj + 1
                        else:
                            k += m2.end()
                    cand = t[i:k]
                    before = t[max(0, i - 300):i]
                    if before.count("(") > before.count(")"):   # candidate sits inside a larger, unclosed group: partial match -> reject
                        break
                    if len(TAG.findall(cand)) >= 4 and (best is None or len(cand) > len(best)):
                        best = cand
                    break
    return best.strip() if best else None


def extract_pubmed_query(text):
    if not text or not text.strip():
        return None
    t = _norm(re.sub(r"<[^>]+>", " ", text))
    q = None
    if len(re.findall(r"#\d{1,2}\b", t)) >= 3 and TAG.search(t):
        q = _numbered(t[max(0, TAG.search(t).start() - 400):])
    if not q or len(TAG.findall(q)) < 4 or not balanced(q):
        q = _boolean_run(t)
    if not q or len(TAG.findall(q)) < 4 or not balanced(q) or len(q) > 12000:
        return None
    return q
