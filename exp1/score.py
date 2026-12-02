"""Score experiment 1 outputs.

    python exp1/score.py [RUN]       # RUN = runs/<RUN> (default exp1): reads cases.jsonl and outputs/outputs_P*.jsonl

Correct: a case with a main label must match a main disease; a secondary-only case must match a
secondary disease. Prints one table for all cases and one for main-label cases only, and writes
runs/exp1/scored_<P>.jsonl (one line per case, with the parsed answer and any format problem).
"""
import collections, glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(ROOT, "runs", sys.argv[1] if len(sys.argv) > 1 else "exp1")


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def parse(reply, names):
    """-> (final, top3, problem). Names are matched ignoring case and extra spaces only."""
    text = reply.split("</think>")[-1] if "</think>" in reply else reply
    if "<think>" in text:
        return None, [], "thinking not finished"
    lines = [l.strip() for l in text.splitlines()]
    fd = [l for l in lines if l.lower().startswith("final diagnosis:")]
    t3 = [l for l in lines if l.lower().startswith("top 3:")]
    final = names.get(norm(fd[-1].split(":", 1)[1])) if fd else None
    top3 = [names.get(norm(x)) for x in t3[-1].split(":", 1)[1].split(";")] if t3 else []
    if not fd:
        return None, top3, "no Final diagnosis line"
    if final is None:
        return None, top3, "final not on list"
    if not t3:
        return final, [final], "no Top 3 line"
    if None in top3 or len(top3) != 3 or len(set(top3)) != 3:
        return final, [x for x in top3 if x], "Top 3 not 3 listed names"
    if top3[0] != final:
        return final, top3, "Top 3 does not start with final"
    return final, top3, ""


def macro_f1(rows, classes):
    tp, fp, fn = collections.Counter(), collections.Counter(), collections.Counter()
    for r in rows:
        if r["correct"]:
            tp[r["final"]] += 1
        else:
            fn[r["gold"][0]] += 1
            if r["final"]:
                fp[r["final"]] += 1
    f1 = []
    for c in classes:
        p = tp[c] / (tp[c] + fp[c]) if tp[c] + fp[c] else 0.0
        rc = tp[c] / (tp[c] + fn[c]) if tp[c] + fn[c] else 0.0
        f1.append(2 * p * rc / (p + rc) if p + rc else 0.0)
    return sum(f1) / len(f1)


def table(title, results):
    print(f"\n{title}")
    print(f"{'prompt':7s}{'n':>5s}{'macroF1':>9s}{'top1':>7s}{'top3':>7s}{'format':>8s}{'tokens':>8s}{'cut':>5s}")
    for pid, rows in results:
        n = len(rows)
        classes = sorted({r["gold"][0] for r in rows})
        print(f"{pid:7s}{n:5d}{macro_f1(rows, classes):9.3f}"
              f"{sum(r['correct'] for r in rows) / n:7.3f}{sum(r['top3_ok'] for r in rows) / n:7.3f}"
              f"{sum(bool(r['problem']) for r in rows) / n:8.3f}"
              f"{sum(r['out_tokens'] for r in rows) / n:8.0f}{sum(r['finish_reason'] == 'length' for r in rows):5d}")


def main():
    cases = {c["case_id"]: c for c in map(json.loads, open(os.path.join(RUN, "cases.jsonl"), encoding="utf-8"))}
    all_names = sorted({d for c in cases.values() for d in c["main"] + c["secondary"]})
    names = {norm(d): d for d in all_names}

    results = []
    for path in sorted(glob.glob(os.path.join(RUN, "outputs", "outputs_P*.jsonl"))):
        pid = os.path.basename(path)[8:-6]
        rows = []
        for o in map(json.loads, open(path, encoding="utf-8")):
            c = cases[o["case_id"]]
            gold = c["main"] or c["secondary"]
            final, top3, problem = parse(o["reply"], names)
            rows.append({"case_id": o["case_id"], "has_main": bool(c["main"]), "gold": gold, "final": final,
                         "top3": top3, "problem": problem, "correct": final in gold,
                         "top3_ok": any(x in gold for x in top3), "out_tokens": o["out_tokens"],
                         "finish_reason": o["finish_reason"]})
            if pid in ("P1", "P2"):
                quotes = re.findall(r'\[CASE: "([^"]*)"\]', o["reply"])
                rows[-1]["quotes"] = len(quotes)
                rows[-1]["quotes_ok"] = sum(norm(q) in norm(c["case_prompt"]) for q in quotes)
                rows[-1]["invented_refs"] = len(re.findall(r"\[(?:G|T)\d+\]", o["reply"]))
        with open(os.path.join(RUN, f"scored_{pid}.jsonl"), "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        results.append((pid, rows))

    table("ALL CASES", results)
    table("MAIN-LABEL CASES ONLY", [(p, [r for r in rows if r["has_main"]]) for p, rows in results])
    print("\nformat problems:")
    for pid, rows in results:
        print(f"  {pid}: {dict(collections.Counter(r['problem'] for r in rows if r['problem']))}")
    for pid, rows in results:
        if pid == "P2":
            q = sum(r["quotes"] for r in rows)
            print(f"\nP2 [CASE] quotes found in case: {sum(r['quotes_ok'] for r in rows)}/{q}; "
                  f"invented [G#]/[T#]: {sum(r['invented_refs'] for r in rows)}")


if __name__ == "__main__":
    main()
