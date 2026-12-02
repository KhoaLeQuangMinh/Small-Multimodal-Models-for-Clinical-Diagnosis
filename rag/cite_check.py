"""Check the citations in a reply (prompts/v2 format) against the numbered lines the model was shown.

A citation is [SOURCE->LINE: "exact words"]: SOURCE is CASE, T1, T2, ... or G1, ...; LINE is S#, I# (image) or K#.
Each citation is looked up at its address and the quote is compared with THAT line only:
  exact        the quote's words are in the line (ignoring case, punctuation, hyphens; "10^9" = "109"), and it does not
               drop a negation right before it ("fever" from "no fever")
  close        a near copy of the line: >= 80% of its content words (word stems) are in the line, the same numbers,
               and no negation lost or added
  wrong line   not in the named line, but exact or close in another line of the same source
  not in line / no such line / no such source / no address   (e.g. [T1], [G1], [CASE: "..."], [T1->S3] without a quote)
Real = exact or close. [OWN] is counted, not checked. A copy of the prompt at the start of a reply is ignored.
"""
import re

QUOTE_OVERLAP = 0.8
STOP = set("the a an of and or in on at to was were with for by from as is are be been had has have this that which "
           "his her he she it its their there who".split())
NEG = {"no", "not", "non", "without", "negative", "denied", "denies", "absent", "absence", "never", "none", "neither", "nor"}

CITE = re.compile(r'\[\s*(CASE|[TG]\d+)\s*->\s*([SIK]\d+)\s*:\s*["“]([^"”]*)["”]\s*\]')
LOOSE = re.compile(r"\[([^\[\]\n]{0,300}?)\]")
SOURCE = re.compile(r"\b(CASE|[TG]\d+)\b")


def strip_echo(reply):
    """drop a copy of the prompt at the start of a reply: it ends where the reasoning starts"""
    text = reply.split("</think>")[-1]
    if not text.lstrip()[:200].lower().startswith(("retrieved context:", "case:")):
        return text, False
    m = re.search(r"^\s*(Reasoning for the case:|R1\.|Final diagnosis:)", text, re.M | re.I)
    return (text[m.start():] if m else ""), True


def qnorm(x):
    x = re.sub(r"[-‐-―/]", " ", x.lower())
    x = re.sub(r"[,.;:()\[\]\"'‘’“”]", " ", x)
    return " ".join(x.split())


def words(x):
    x = re.sub(r"10\s*\^\s*(\d+)", r"10\1", x)  # "10^9" written by the model = "109" in a text whose superscript was lost
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", qnorm(x))


def stem(w):
    return w if re.search(r"\d", w) else w[:5]


def match_fragment(quote, line):
    """-> ("exact" | "close" | "negation differs" | "numbers differ" | "low overlap" | "empty", overlap)"""
    q, l = words(quote), words(line)
    if not q:
        return "empty", 0.0
    qs, ls = " ".join(q), " ".join(l)
    q_neg = bool(NEG & set(q))
    if qs in ls:
        before = ls[:ls.find(qs)].split()[-3:]
        return ("negation differs" if not q_neg and NEG & set(before) else "exact"), 1.0
    content = [w for w in q if w not in STOP] or q
    l_stems = {stem(w) for w in l}
    ov = sum(stem(w) in l_stems for w in content) / len(content)
    nums_ok = {w for w in q if re.search(r"\d", w)} <= set(l)
    first = next((i for i, w in enumerate(l) if w == content[0]), None)
    lost_neg = not q_neg and first is not None and bool(NEG & set(l[max(0, first - 3):first]))
    neg_ok = bool(NEG & set(l)) if q_neg else not lost_neg
    if ov >= QUOTE_OVERLAP and nums_ok and neg_ok:
        return "close", round(ov, 2)
    return ("numbers differ" if ov >= QUOTE_OVERLAP and not nums_ok else
            "negation differs" if ov >= QUOTE_OVERLAP else "low overlap"), round(ov, 2)


def match_line(quote, line):
    """a quote joined with "..." must have every piece in the same line"""
    frags = [f for f in re.split(r"\.\.\.|…", quote) if words(f)] or [quote]
    res = [match_fragment(f, line) for f in frags]
    bad = next((r for r in res if r[0] not in ("exact", "close")), None)
    if bad:
        return bad
    return ("exact" if all(r[0] == "exact" for r in res) else "close"), min(r[1] for r in res)


def check_one(src, addr, quote, units):
    if src not in units:
        return "no such source", 0.0, None
    lines = units[src]
    if addr not in lines:
        return "no such line", 0.0, None
    how, ov = match_line(quote, lines[addr])
    if how in ("exact", "close"):
        return how, ov, None
    for other, text in lines.items():
        if other != addr and match_line(quote, text)[0] in ("exact", "close"):
            return "wrong line", ov, other
    return ("not in line" if how == "low overlap" else how), ov, None


def check_reply(reply, units):
    """-> {"case": [checks], "rag": [checks], "own": n, "echo": bool}; a check is
    {"cite", "source", "line", "quote", "how", "real", "overlap", "found_in"}"""
    text, echo = strip_echo(reply)
    out = {"case": [], "rag": [], "own": len(re.findall(r"\[\s*OWN\s*\]", text)), "echo": echo}
    for m in CITE.finditer(text):
        src, addr, quote = m.groups()
        how, ov, other = check_one(src, addr, quote, units)
        out["case" if src == "CASE" else "rag"].append(
            {"cite": m.group(0)[:200], "source": src, "line": addr, "quote": quote, "how": how,
             "real": how in ("exact", "close"), "overlap": ov, "found_in": other})
    rest = CITE.sub(" ", text)
    for m in LOOSE.finditer(rest):  # citations not in the required form: counted, never real
        srcs = set(SOURCE.findall(m.group(1)))
        for kind in {"case" if s == "CASE" else "rag" for s in srcs}:
            out[kind].append({"cite": m.group(0)[:200], "source": ",".join(sorted(srcs)), "line": None, "quote": None,
                              "how": "no address", "real": False, "overlap": 0.0, "found_in": None})
    return out
