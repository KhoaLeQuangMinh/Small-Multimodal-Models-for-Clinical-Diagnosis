"""Score a RAG run against its no-RAG twin, following docs/RAG_METRIC.md.

    python rag/score_rag.py --rag val_rag_v1_q25 --norag val_norag_q25 --retrieval runs/val_rag_v1/retrieval.jsonl

Both runs are folders in runs/ with cases.jsonl and outputs/outputs_P*.jsonl, on the SAME cases.

Q1  Is the model + RAG diagnosing well?   macro-F1 (main), micro-F1 (= top-1), top-1, top-3, format failures,
                                          and the copy-T1 baseline (answer = diagnosis of the top retrieved patient).
Q2  Is the RAG retrieving relevant items? Hit@k, MRR, Precision@k, patient match@k for the patient branch
                                          (textbook branch: N/A in v1). Relevant = shares a gold disease with the case.
Q3  Does the model use the retrieved items?
      avg real citation  per reply, the share of its citations that are real, averaged over replies that cite
                       anything (the table number; not dominated by one looping reply). Pooled: all citations together.
      citations real   every [T#] exists in the context; every S# / C# cited with a T# exists in that patient's
                       numbered text / shown captions; every [CASE: "..."] quote is in the case (ignoring case, hyphens
                       and punctuation); any [G#] is invented (no notes in v1). A copy of the prompt at the start of a
                       reply is not counted.
      avg citation from RAG  per reply: ([T#] + [G#] citations) / ([T#] + [G#] + [OWN] citations), averaged over replies
                       with at least one of these (each bracket citing T#/G# counts once; a copied prompt is ignored)
      answer change    vs no RAG: changed, help (wrong -> right), harm (right -> wrong)
      copy rate        final answer = T1's diagnosis (and = any retrieved diagnosis), next to how often the no-RAG
                       answer already equals T1's diagnosis (the baseline for copying), overall and split by whether
                       retrieval found the right disease in the top k

A prediction is correct if it matches a gold disease: the main label(s), or the secondary label(s) when there is no
main (same rule and same answer parser as exp1/score.py). Writes runs/<rag>/rag_scored_<P>.jsonl (one line per case:
case_id, setup, retrieved items, parsed output, citation checks) and prints the tables.
"""
import argparse, collections, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp1"))
from score import parse, macro_f1, norm  # noqa: E402  (same answer parsing and macro-F1 as the no-RAG scorer)
sys.path.insert(0, os.path.join(ROOT, "rewrite"))
from check_rewrite import sentences  # noqa: E402
from build_rag_requests import BM25  # noqa: E402

# [CASE: "..."] quote check: BM25 finds the closest case sentence (or two neighbouring sentences); the quote is real if
# >= QUOTE_OVERLAP of its content words are in that unit, its numbers all appear there, and no negation is lost or added.
QUOTE_OVERLAP = 0.8
STOP = set("the a an of and or in on at to was were with for by from as is are be been had has have this that which "
           "his her he she it its their there who".split())
NEG = {"no", "not", "non", "without", "negative", "denied", "denies", "absent", "absence", "never", "none", "neither", "nor"}

TAG = re.compile(r"\[(?!\s*CASE:)([^\[\]]*\b[TG]\d+\b[^\[\]]*)\]")  # a bracket citing T# or G# (not inside [CASE: "..."])
CASE_Q = re.compile(r'\[CASE:\s*"([^"]*)"\]')


def load(run, p):
    return {o["case_id"]: o for o in map(json.loads, open(os.path.join(ROOT, "runs", run, "outputs", f"outputs_{p}.jsonl")))}


def strip_echo(reply):
    """drop a copy of the prompt at the start of a reply ("Retrieved context: ... Case: ..."): only the model's own
    reasoning is scored. The copy ends where the reasoning starts ("Key findings:", or the first "F1." line)."""
    text = reply.split("</think>")[-1]
    head = text.lstrip()[:200].lower()
    if not head.startswith(("retrieved context:", "case:")):
        return text, False
    m = re.search(r"^\s*(Key findings:|F1\.)", text, re.M | re.I)
    return (text[m.start():] if m else ""), True


def reasoning_lines(reply):
    text, _ = strip_echo(reply)
    return [l for l in text.splitlines() if l.strip() and not l.lower().startswith(("final diagnosis:", "top 3:"))]


def qnorm(x):
    """compare quotes word for word, ignoring case, hyphens/dashes and punctuation"""
    x = re.sub(r"[-\u2010-\u2015/]", " ", x.lower())
    x = re.sub(r"[,.;:()\[\]\"'\u2018\u2019\u201c\u201d]", " ", x)
    return " ".join(x.split())


def citations(reply, case_text, retrieved, n_sent, n_caps=None):
    """check every cited item in the model's own reasoning (a copied prompt is ignored); returns counts and bad ones"""
    reply, _ = strip_echo(reply)
    n_caps = n_caps or {}
    ok = bad = 0
    bad_list = []
    for inner in TAG.findall(reply):
        for kind, num in re.findall(r"\b([TG])(\d+)\b", inner):
            num = int(num)
            if kind == "T" and 1 <= num <= len(retrieved):
                ok += 1
                cid = retrieved[num - 1]["case_id"]
                for kind2, limit in (("S", n_sent.get(cid, 0)), ("C", n_caps.get(cid, 0))):
                    for a, b in re.findall(rf"\b{kind2}(\d+)(?:\s*[-–]\s*{kind2}?(\d+))?", inner):
                        for x in range(int(a), int(b or a) + 1):
                            if 1 <= x <= limit:
                                ok += 1
                            else:
                                bad += 1
                                bad_list.append(f"T{num}:{kind2}{x}")
            else:
                bad += 1
                bad_list.append(f"{kind}{num}")
    checks = [check_quote(q, case_text) for q in CASE_Q.findall(reply)]
    return {"items_ok": ok, "items_bad": bad, "bad": bad_list, "case_quotes": len(checks),
            "case_quotes_ok": sum(c["real"] for c in checks), "case_quotes_exact": sum(c["how"] == "exact" for c in checks),
            "case_quote_checks": checks}


def words(x):
    x = re.sub(r"10\s*\^\s*(\d+)", r"10\1", x)  # "10^9" in a quote = "109" in case text whose superscript was flattened
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", qnorm(x))


def stem(w):
    """crude stem so word forms match (intubation / intubated, ventilation / ventilated); numbers stay whole"""
    return w if re.search(r"\d", w) else w[:5]


def check_quote(quote, case_text):
    """is a [CASE: "..."] quote really in the case? Quotes that join fragments with "..." are checked fragment by
    fragment (all must pass). A fragment passes if it is exact (after normalising), or a close paraphrase of one sentence
    or two neighbouring sentences: content-word overlap >= QUOTE_OVERLAP (word stems), the same numbers, and no negation
    lost or added."""
    frags = [f for f in re.split(r"\.\.\.|\u2026", quote) if qnorm(f)]
    if len(frags) <= 1:
        return check_fragment(quote, case_text)
    parts = [check_fragment(f, case_text) for f in frags]
    real = all(p["real"] for p in parts)
    bad = next((p for p in parts if not p["real"]), parts[0])
    how = ("exact" if all(p["how"] == "exact" for p in parts) else "paraphrase") if real else bad["how"]
    return {"quote": quote, "real": real, "how": how, "overlap": min(p["overlap"] for p in parts),
            "unit": bad.get("unit"), "unit_text": bad.get("unit_text", "")}


def check_fragment(quote, case_text):
    qn = qnorm(quote)
    if not qn:
        return {"quote": quote, "real": False, "how": "empty", "overlap": 0.0}
    sents = sentences(case_text)
    qn = " ".join(words(quote))
    cn = " | ".join(" ".join(words(x)) for x in sents)  # "|" keeps sentence ends, so the negation window stays in one sentence
    if qn in cn:
        # exact words, but a quote must not drop a negation right before it ("fever" from "no fever")
        before = cn[:cn.find(qn)].split("|")[-1].split()[-3:]
        if not (NEG & set(words(quote))) and NEG & set(before):
            return {"quote": quote, "real": False, "how": "negation differs", "overlap": 1.0}
        return {"quote": quote, "real": True, "how": "exact", "overlap": 1.0}
    units = {f"S{i}": s for i, s in enumerate(sents, 1)}
    units.update({f"S{i}-S{i + 1}": sents[i - 1] + " " + sents[i] for i in range(1, len(sents))})
    q_words = [w for w in words(quote) if w not in STOP]
    best = {"overlap": 0.0, "unit": None}
    for _, u in BM25(units).rank(quote)[:3] if q_words else []:
        u_stems = {stem(w) for w in words(units[u])}
        ov = sum(stem(w) in u_stems for w in q_words) / len(q_words)
        if ov > best["overlap"]:
            best = {"overlap": ov, "unit": u}
    if best["unit"] is None:
        return {"quote": quote, "real": False, "how": "not found", "overlap": 0.0}
    u_words = words(units[best["unit"]])
    nums_ok = {w for w in words(quote) if re.search(r"\d", w)} <= set(u_words)
    q_neg = bool(NEG & set(words(quote)))
    # negation the quote dropped: a negation word right before (within 3 words) the first quote word in the unit
    first = next((i for i, w in enumerate(u_words) if q_words and w == q_words[0]), None)
    lost_neg = (not q_neg) and first is not None and bool(NEG & set(u_words[max(0, first - 3):first]))
    neg_ok = (q_neg == bool(NEG & set(u_words))) if q_neg else not lost_neg
    real = best["overlap"] >= QUOTE_OVERLAP and nums_ok and neg_ok
    how = "paraphrase" if real else ("numbers differ" if not nums_ok else "negation differs" if not neg_ok else "low overlap")
    return {"quote": quote, "real": real, "how": how, "overlap": round(best["overlap"], 2), "unit": best["unit"],
            "unit_text": units[best["unit"]][:300]}


def rag_share(reply):
    """citation counts in the model's own reasoning: (number of [T#]/[G#] citations, number of [OWN] citations)"""
    text, _ = strip_echo(reply)
    tg = sum(len(re.findall(r"\b[TG]\d+\b", inner)) and 1 for inner in TAG.findall(text))
    own = len(re.findall(r"\[OWN\]", text))
    return tg, own


def reliance(reply):
    rag = own = 0
    for l in reasoning_lines(reply):
        has_rag, has_own = bool(TAG.search(l)), "[OWN]" in l
        rag += has_rag
        own += has_own and not has_rag
    return rag, own


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rag", required=True)
    ap.add_argument("--norag", required=True)
    ap.add_argument("--retrieval", required=True)
    ap.add_argument("--prompts", nargs="+", default=["P0", "P1", "P2"])
    a = ap.parse_args()

    cases = {c["case_id"]: c for c in map(json.loads, open(os.path.join(ROOT, "runs", a.rag, "cases.jsonl")))}
    retr = {x["case_id"]: x for x in map(json.loads, open(a.retrieval))}
    lib = {x["case_id"]: x for x in map(json.loads, open(os.path.join(ROOT, "data", "rag_library_v1.jsonl")))}
    n_sent = {c: x["meta"]["n_sentences"] for c, x in lib.items()}
    n_caps = {c: x["meta"].get("n_captions", 0) for c, x in lib.items()}
    names = {norm(d).lower(): d for c in cases.values() for d in c["main"] + c["secondary"]}
    names.update({norm(d).lower(): d for x in lib.values() for d in x["gold"]})
    gold = {c: (x["main"] or x["secondary"]) for c, x in cases.items()}
    assert set(cases) == set(retr), "cases and retrieval do not match"
    k = max(len(x["retrieved"]) for x in retr.values())
    rel = {c: [bool(set(y["gold"]) & set(gold[c])) for y in retr[c]["retrieved"]] for c in cases}

    # Q2: retrieval (does not depend on the model)
    n = len(cases)
    print(f"RAG run {a.rag} vs no-RAG {a.norag} | {n} cases | k={k}\n")
    print("Q2  RETRIEVAL (patient branch; textbook branch N/A in v1)")
    for kk in range(1, k + 1):
        hit = sum(any(r[:kk]) for r in rel.values()) / n
        prec = sum(sum(r[:kk]) / kk for r in rel.values()) / n
        print(f"    Hit@{kk} {hit:.2f} | Precision@{kk} = patient match@{kk} {prec:.2f}")
    mrr = sum(next((1 / (i + 1) for i, x in enumerate(r) if x), 0) for r in rel.values()) / n
    print(f"    MRR@{k} {mrr:.2f}")
    copy_t1 = sum(rel[c][0] for c in cases) / n
    print(f"    copy-T1 baseline (answer = T1's diagnosis): top-1 {copy_t1:.2f}\n")

    print("Q1  DIAGNOSIS        no RAG -> RAG")
    print(f"    {'prompt':6s}{'macro-F1':>16s}{'top-1 (=micro-F1)':>22s}{'top-3':>14s}{'format fail':>16s}")
    q3 = {}
    for p in a.prompts:
        rows = {}
        for setup, run in [("norag", a.norag), ("rag", a.rag)]:
            out = load(run, p)
            rs = []
            for c in sorted(cases):
                final, top3, problem = parse(out[c]["reply"], names)
                rs.append({"case_id": c, "gold": gold[c], "final": final, "top3": top3, "problem": problem,
                           "correct": final in gold[c], "top3_ok": any(x in gold[c] for x in top3),
                           "out_tokens": out[c]["out_tokens"], "finish_reason": out[c]["finish_reason"],
                           "reply": out[c]["reply"]})
            rows[setup] = rs
        classes = sorted({g for c in cases for g in gold[c][:1]})
        m = {s: (macro_f1(rows[s], classes), sum(r["correct"] for r in rows[s]) / n,
                 sum(r["top3_ok"] for r in rows[s]) / n, sum(bool(r["problem"]) for r in rows[s]) / n) for s in rows}
        print(f"    {p:6s}{m['norag'][0]:9.3f} -> {m['rag'][0]:.3f}{m['norag'][1]:12.3f} -> {m['rag'][1]:.3f}"
              f"{m['norag'][2]:8.3f} -> {m['rag'][2]:.3f}{m['norag'][3]:9.0%} -> {m['rag'][3]:.0%}")

        # Q3 per prompt, and the per-case file
        nr = {r["case_id"]: r for r in rows["norag"]}
        stats = collections.Counter()
        with open(os.path.join(ROOT, "runs", a.rag, f"rag_scored_{p}.jsonl"), "w", encoding="utf-8") as fh:
            for r in rows["rag"]:
                c = r["case_id"]
                ret = retr[c]["retrieved"]
                cit = citations(r["reply"], cases[c]["case_prompt"], ret, n_sent, n_caps)
                stats["echo"] += strip_echo(r["reply"])[1]
                rr, own = reliance(r["reply"])
                tg, own_c = rag_share(r["reply"])
                if tg + own_c:
                    stats["from_rag_sum"] += tg / (tg + own_c)
                    stats["from_rag_n"] += 1
                t1 = set(ret[0]["gold"])
                anyret = set(g for y in ret for g in y["gold"])
                hit = any(rel[c])
                stats["items_ok"] += cit["items_ok"]; stats["items_bad"] += cit["items_bad"]
                if cit["items_ok"] + cit["items_bad"]:
                    stats["avg_real_sum"] += cit["items_ok"] / (cit["items_ok"] + cit["items_bad"])
                    stats["avg_real_n"] += 1
                stats["q"] += cit["case_quotes"]; stats["q_ok"] += cit["case_quotes_ok"]; stats["q_exact"] += cit["case_quotes_exact"]
                if cit["case_quotes"]:
                    stats["case_real_sum"] += cit["case_quotes_ok"] / cit["case_quotes"]
                    stats["case_real_n"] += 1
                stats["rag_steps"] += rr; stats["own_steps"] += own
                stats["changed"] += r["final"] != nr[c]["final"]
                stats["help"] += r["correct"] and not nr[c]["correct"]
                stats["harm"] += nr[c]["correct"] and not r["correct"]
                stats["copy_t1"] += r["final"] in t1
                stats["norag_eq_t1"] += nr[c]["final"] in t1
                stats["copy_any"] += r["final"] in anyret
                stats["hit" if hit else "miss"] += 1
                stats["copy_t1_" + ("hit" if hit else "miss")] += r["final"] in t1
                stats["correct_" + ("hit" if hit else "miss")] += r["correct"]
                fh.write(json.dumps({"case_id": c, "setup": a.rag, "prompt": p, "gold": gold[c],
                                     "retrieved": ret, "final": r["final"], "top3": r["top3"], "problem": r["problem"],
                                     "correct": r["correct"], "top3_ok": r["top3_ok"],
                                     "norag_final": nr[c]["final"], "norag_correct": nr[c]["correct"],
                                     "citations": cit, "reliance": {"rag_steps": rr, "own_steps": own},
                                     "out_tokens": r["out_tokens"], "finish_reason": r["finish_reason"]},
                                    ensure_ascii=False) + "\n")
        q3[p] = stats

    print("\nQ3  USE OF RETRIEVED PATIENTS")
    print(f"    {'prompt':6s}{'avg real citation from RAG':>28s}{'avg real citation from CASE':>29s}"
          f"{'avg citation from RAG (T+G)/(T+G+OWN)':>40s}")
    for p, s in q3.items():
        rel_share = s["from_rag_sum"] / s["from_rag_n"] if s["from_rag_n"] else float("nan")
        rag_avg = f"{s['avg_real_sum'] / s['avg_real_n']:.0%} (n={s['avg_real_n']})" if s["avg_real_n"] else "none"
        case_avg = f"{s['case_real_sum'] / s['case_real_n']:.0%} (n={s['case_real_n']})" if s["case_real_n"] else "none"
        print(f"    {p:6s}{rag_avg:>28s}{case_avg:>29s}{rel_share:>40.0%}")
    for p, s in q3.items():
        tot = s["items_ok"] + s["items_bad"]
        print(f"    {p} pooled: RAG citations real {s['items_ok']}/{tot} | CASE quotes real {s['q_ok']}/{s['q']} "
              f"({s['q_exact']} exact, {s['q_ok'] - s['q_exact']} accepted as close paraphrases)")
    print(f"\n    {'prompt':6s}{'changed':>9s}{'help':>6s}{'harm':>6s}{'= T1 (no RAG)':>15s}{'copy T1':>9s}{'copy any':>10s}"
          f"{'| retrieval right: top-1 / copy T1':>36s}{'| retrieval wrong: top-1 / copy T1':>36s}")
    for p, s in q3.items():
        h, mi = max(s["hit"], 1), max(s["miss"], 1)
        print(f"    {p:6s}{s['changed']:9d}{s['help']:6d}{s['harm']:6d}{s['norag_eq_t1'] / n:15.2f}{s['copy_t1'] / n:9.2f}{s['copy_any'] / n:10.2f}"
              f"{'':12s}{s['correct_hit'] / h:.2f} / {s['copy_t1_hit'] / h:.2f} (n={s['hit']})"
              f"{'':12s}{s['correct_miss'] / mi:.2f} / {s['copy_t1_miss'] / mi:.2f} (n={s['miss']})")
    for p, s in q3.items():
        print(f"    {p}: replies starting with a copy of the prompt (ignored when checking citations): {s['echo']}")
    print(f"\nper-case files: runs/{a.rag}/rag_scored_<prompt>.jsonl")


if __name__ == "__main__":
    main()
