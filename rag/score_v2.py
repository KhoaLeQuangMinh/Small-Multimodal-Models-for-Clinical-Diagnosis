"""Score one model's no-RAG and RAG runs (prompts/v2 format): the three runbook tables.

    python rag/score_v2.py --norag val_norag_v2 --rag val_rag_v2 --model q25

Request folders runs/<norag>, runs/<rag> (cases.jsonl, requests_P*.jsonl, retrieval.jsonl) come from
rag/build_rag_requests.py; the model's outputs are in runs/<norag>_<model>/outputs and runs/<rag>_<model>/outputs.
The RAG side is optional (--rag omitted: generation table only).

1. Generation   macro-F1 (main), micro-F1 (= top-1), top-1, top-3, format failures, per setup x prompt.
                Answer: the last "Final diagnosis:" line; top 3 = the "Top 3:" line (P0) or candidates C1-C3 (P1, P2).
                Format failure: no final line, a name not on the list, not 3 different listed candidates, or C1 / the
                first of Top 3 is not the final diagnosis. Correct = a main label (secondary if the case has no main).
2. Retrieval    Hit@k, MRR, Precision@k (= patient match@k): a retrieved patient is relevant if it shares a gold disease.
3. Use of RAG   (P2) avg real citation from RAG / from CASE: per reply, the share of its T#/G# (or CASE) citations that are
                real (rag/cite_check.py), averaged over replies with at least one; avg citation from RAG: per reply
                (T#+G#) / (T#+G#+OWN); answer unchanged, RAG helps (wrong -> right), RAG harms (right -> wrong).
Writes runs/<run>_<model>/scored_<P>.jsonl (one line per case, with every citation check).
"""
import argparse, collections, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp1"))
sys.path.insert(0, os.path.join(ROOT, "rag"))
from score import macro_f1, norm  # noqa: E402
from units import parse_units  # noqa: E402
from cite_check import check_reply  # noqa: E402

CAND = re.compile(r"^\s*C([123])\.\s*([^:\n]+?)\s*:", re.M)


def parse(reply, names):
    """-> (final, top3, problem)"""
    text = reply.split("</think>")[-1]
    fd = re.findall(r"^\s*Final diagnosis:\s*(.+?)\s*$", text, re.M | re.I)
    t3 = re.findall(r"^\s*Top 3:\s*(.+?)\s*$", text, re.M | re.I)
    if t3:
        top3 = [names.get(norm(x)) for x in t3[-1].split(";")]
    else:
        last = {}
        for i, name in CAND.findall(text):
            last[i] = name
        top3 = [names.get(norm(last[i])) if i in last else None for i in "123"]
    if not fd:
        return None, [x for x in top3 if x], "no Final diagnosis line"
    final = names.get(norm(fd[-1]))
    if final is None:
        return None, [x for x in top3 if x], "final not on list"
    if None in top3 or len(set(top3)) != 3:
        return final, [x for x in top3 if x] or [final], "not 3 listed candidates"
    if top3[0] != final:
        return final, top3, "first candidate is not the final diagnosis"
    return final, top3, ""


def load_jsonl(*path):
    return [json.loads(l) for l in open(os.path.join(ROOT, "runs", *path), encoding="utf-8")]


def score_run(req, model, p, names, gold):
    outs = {o["case_id"]: o for o in load_jsonl(f"{req}_{model}", "outputs", f"outputs_{p}.jsonl")}
    reqs = {r["case_id"]: r for r in load_jsonl(req, f"requests_{p}.jsonl")}
    rows = []
    for c in sorted(gold):
        o = outs[c]
        final, top3, problem = parse(o["reply"], names)
        cit = check_reply(o["reply"], parse_units(reqs[c]["messages"][1]["content"]))
        rows.append({"case_id": c, "gold": gold[c], "final": final, "top3": top3, "problem": problem,
                     "correct": final in gold[c], "top3_ok": any(x in gold[c] for x in top3),
                     "out_tokens": o["out_tokens"], "finish_reason": o["finish_reason"], "citations": cit})
    with open(os.path.join(ROOT, "runs", f"{req}_{model}", f"scored_{p}.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return rows


def avg_share(rows, kind):
    shares = [sum(x["real"] for x in r["citations"][kind]) / len(r["citations"][kind]) for r in rows if r["citations"][kind]]
    return (sum(shares) / len(shares), len(shares)) if shares else (float("nan"), 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--norag", required=True)
    ap.add_argument("--rag")
    ap.add_argument("--model", required=True, help="output folder suffix, e.g. q25 or q35")
    ap.add_argument("--prompts", nargs="+", default=["P0", "P1", "P2"])
    a = ap.parse_args()

    cases = {c["case_id"]: c for c in load_jsonl(a.norag, "cases.jsonl")}
    gold = {c: (x["main"] or x["secondary"]) for c, x in cases.items()}
    lib = load_jsonl("..", "data", "rag_library_v1.jsonl")
    names = {norm(d): d for x in list(cases.values()) for d in x["main"] + x["secondary"]}
    names.update({norm(d): d for x in lib for d in x["gold"]})
    classes = sorted({g[0] for g in gold.values()})
    n = len(cases)

    setups = [("No RAG", a.norag)] + ([("RAG", a.rag)] if a.rag else [])
    res = {}
    print(f"model {a.model} | {n} cases\n\n1. GENERATION")
    print(f"   {'setup':8s}{'prompt':7s}{'macro-F1':>9s}{'micro-F1':>9s}{'top-1':>7s}{'top-3':>7s}{'format fail':>12s}")
    for label, req in setups:
        for p in a.prompts:
            if not os.path.exists(os.path.join(ROOT, "runs", f"{req}_{a.model}", "outputs", f"outputs_{p}.jsonl")):
                continue
            rows = res[label, p] = score_run(req, a.model, p, names, gold)
            top1 = sum(r["correct"] for r in rows) / n
            print(f"   {label:8s}{p:7s}{macro_f1(rows, classes):9.2f}{top1:9.2f}{top1:7.2f}"
                  f"{sum(r['top3_ok'] for r in rows) / n:7.2f}{sum(bool(r['problem']) for r in rows) / n:12.0%}")
    probs = {k: dict(collections.Counter(r["problem"] for r in v if r["problem"])) for k, v in res.items()}
    print("   format problems: " + "; ".join(f"{k[0]} {k[1]} {v}" for k, v in probs.items() if v))

    if not a.rag:
        return
    retr = {x["case_id"]: x for x in load_jsonl(a.rag, "retrieval.jsonl")}
    rel = {c: [bool(set(y["gold"]) & set(gold[c])) for y in retr[c]["retrieved"]] for c in cases}
    k = max(len(v) for v in rel.values())
    print("\n2. RETRIEVAL")
    print("   " + " | ".join(f"Hit@{i} {sum(any(r[:i]) for r in rel.values()) / n:.2f}" for i in range(1, k + 1))
          + f" | MRR {sum(next((1 / (i + 1) for i, x in enumerate(r) if x), 0) for r in rel.values()) / n:.2f} | "
          + " | ".join(f"Precision@{i} = patient match@{i} {sum(sum(r[:i]) / i for r in rel.values()) / n:.2f}"
                       for i in range(1, k + 1)))

    print("\n3. USE OF RAG")
    print(f"   {'setup':8s}{'prompt':7s}{'real from RAG':>15s}{'real from CASE':>16s}{'from RAG':>10s}"
          f"{'unchanged':>11s}{'helps':>7s}{'harms':>7s}")
    for (label, p), rows in res.items():
        if p != "P2":
            continue
        rag_real, rag_n = avg_share(rows, "rag")
        case_real, case_n = avg_share(rows, "case")
        shares = [len(r["citations"]["rag"]) / (len(r["citations"]["rag"]) + r["citations"]["own"])
                  for r in rows if r["citations"]["rag"] or r["citations"]["own"]]
        line = (f"   {label:8s}{p:7s}{f'{rag_real:.0%} (n={rag_n})':>15s}{f'{case_real:.0%} (n={case_n})':>16s}"
                f"{(sum(shares) / len(shares) if shares else 0):>10.0%}")
        if label == "RAG" and ("No RAG", p) in res:
            nr = {r["case_id"]: r for r in res["No RAG", p]}
            line += (f"{sum(r['final'] == nr[r['case_id']]['final'] for r in rows) / n:>11.0%}"
                     f"{sum(r['correct'] and not nr[r['case_id']]['correct'] for r in rows) / n:>7.0%}"
                     f"{sum(nr[r['case_id']]['correct'] and not r['correct'] for r in rows) / n:>7.0%}")
        print(line)
        hows = collections.Counter(x["how"] for r in rows for kind in ("rag", "case") for x in r["citations"][kind])
        print(f"   {'':15s}citation checks: {dict(hows)} | replies starting with a copy of the prompt: "
              f"{sum(r['citations']['echo'] for r in rows)}")
    print(f"\nper-case files: runs/<run>_{a.model}/scored_<prompt>.jsonl")


if __name__ == "__main__":
    main()
