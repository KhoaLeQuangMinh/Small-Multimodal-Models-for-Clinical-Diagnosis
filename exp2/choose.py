"""Apply the pre-registered rule after a stage (docs/RAG_EXPERIMENT_PLAN.md, "Choosing"); writes runs/exp2/decisions.json.

    python exp2/choose.py mode       # M1-M4: thinking off / on for the two 1.7B models
    python exp2/choose.py patients   # incumbent L3 (B1 if R* = BM25) vs K1, K3, K5, D3
    python exp2/choose.py block      # stage-5 winner (full) vs W1 (compact); then W1 vs W2, W3 when they were run
    python exp2/choose.py cards      # N1, N2, N3
    python exp2/choose.py final      # best patients-only (incumbent) vs best cards-only vs N4

Every run used is first checked (complete, and exactly the outputs its manifest recorded from the local request file)
and then (re)scored with the frozen rag/score_v2.py, so a decision never uses stale or mismatched scores. Macro-F1 is
the frozen exp1/score.macro_f1 on the per-case file, computed exactly as score_v2 does.
Rule: candidates not lower than the incumbent on either 1.7B model are eligible; take the eligible one with the
highest mean macro-F1 of the two 1.7B models, unless a simpler eligible one is within 0.03 (then the simplest).
Thinking mode: on only if it raises the mean by 0.03 or more. Qwen2.5-3B and McNemar p-values are reported only.
"""
import functools, json, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXP, NO_RAG, ROOT, RUNS, check_run, read_jsonl, verify_setup, write_json  # noqa: E402
from score import macro_f1  # noqa: E402  (frozen)
from build import SPECS, resolve  # noqa: E402

MARGIN = 0.03
DPATH = os.path.join(EXP, "decisions.json")


def load_dec():
    return json.load(open(DPATH)) if os.path.exists(DPATH) else {}


@functools.lru_cache(maxsize=None)
def scored(folder, tag):
    """check the run, score it with the frozen scorer, return its per-case rows"""
    check_run(folder, tag)
    if folder != NO_RAG:
        check_run(NO_RAG, tag)
    cmd = [sys.executable, os.path.join(ROOT, "rag", "score_v2.py"), "--norag", NO_RAG, "--model", tag, "--prompts", "P2"]
    if folder != NO_RAG:
        cmd += ["--rag", folder]
    subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True)
    rows = read_jsonl(os.path.join(RUNS, f"{folder}_{tag}", "scored_P2.jsonl"))
    if len(rows) != 150:
        raise SystemExit(f"{folder}_{tag}: {len(rows)} scored rows")
    return tuple(rows)


def mf1(folder, tag):
    rows = list(scored(folder, tag))
    return macro_f1(rows, sorted({r["gold"][0] for r in rows}))


def mcnemar(folder_a, folder_b, tag):
    a = {r["case_id"]: r["correct"] for r in scored(folder_a, tag)}
    b = {r["case_id"]: r["correct"] for r in scored(folder_b, tag)}
    win, loss = sum(b[c] and not a[c] for c in a), sum(a[c] and not b[c] for c in a)
    n = win + loss
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(0, min(win, loss) + 1)) / 2 ** n) if n else 1.0
    return {"b_right_a_wrong": win, "a_right_b_wrong": loss, "p": round(p, 4)}


def tags(dec):
    if "mode" not in dec:
        raise SystemExit("decide the thinking mode first: python exp2/choose.py mode")
    return dec["mode"]["tags"]["q17"], dec["mode"]["tags"]["mp17"]


def rule(cands, incumbent, simplicity, t17, q25="q25"):
    """cands {name: folder}; returns the decision record with every number used"""
    s = {c: {t: mf1(f, t) for t in t17} for c, f in cands.items()}
    mean = {c: sum(s[c].values()) / len(t17) for c in cands}
    eligible = [c for c in cands if incumbent is None or c == incumbent or all(s[c][t] >= s[incumbent][t] for t in t17)]
    top = max(eligible, key=lambda c: (mean[c], -simplicity[c]))
    winner = min((c for c in eligible if mean[c] >= mean[top] - MARGIN), key=lambda c: (simplicity[c], -mean[c]))
    rec = {"candidates": {c: {"folder": cands[c], "macro_f1": {t: round(v, 4) for t, v in s[c].items()},
                              "mean_1.7B": round(mean[c], 4), "simplicity": simplicity[c],
                              "eligible": c in eligible} for c in cands},
           "incumbent": incumbent, "top": top, "winner": winner,
           "rule": f"eligible = not lower than the incumbent on either 1.7B model; simplest eligible within {MARGIN} of the top mean"}
    for c in cands:
        if os.path.exists(os.path.join(RUNS, f"{cands[c]}_{q25}", "outputs", "outputs_P2.jsonl")):
            rec["candidates"][c]["macro_f1"][q25] = round(mf1(cands[c], q25), 4)
        if incumbent and c != incumbent:
            rec["candidates"][c]["mcnemar_vs_incumbent"] = {t: mcnemar(cands[incumbent], cands[c], t) for t in t17}
    return rec


def folder(run_id):
    return SPECS[run_id]["folder"]


def main():
    verify_setup()
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    dec = load_dec()
    if stage == "mode":
        s = {(m, on): mf1(NO_RAG, f"{m}{'t' if on else ''}") for m in ("q17", "mp17") for on in (False, True)}
        gain = sum(s[(m, True)] - s[(m, False)] for m in ("q17", "mp17")) / 2
        on = gain >= MARGIN
        dec["mode"] = {"thinking": on, "tags": {m: f"{m}{'t' if on else ''}" for m in ("q17", "mp17")},
                       "macro_f1": {f"{m}{'t' if t else ''}": round(v, 4) for (m, t), v in s.items()},
                       "mean_gain_on_minus_off": round(gain, 4), "rule": f"thinking on only if the mean gain >= {MARGIN}"}
    elif stage == "patients":
        t17 = tags(dec)
        if "retriever" not in dec:
            raise SystemExit("run python exp2/retrieval.py rank first")
        inc = "B1" if dec["retriever"]["R_star"] == "bm25" else "L3"
        cands = {c: folder(c) for c in (inc, "K1", "K3", "D3", "K5")}
        rec = rule(cands, inc, {"K1": 1, inc: 2, "K3": 3, "D3": 3.5, "K5": 5}, t17)
        spec = SPECS[rec["winner"]]
        rec["winner_spec"] = {"retriever": "bm25" if rec["winner"] == "B1" else dec["retriever"]["R_star"],
                              "select": spec["select"], "k": spec["k"], "block": "full"}
        dec["patients"] = rec
    elif stage == "block":
        t17 = tags(dec)
        if "patients" not in dec:
            raise SystemExit("decide the patient setting first: python exp2/choose.py patients")
        p = dec["patients"]
        inc = p["winner"]
        rec = rule({inc: folder(inc), "W1": folder("W1")}, inc, {"W1": 0, inc: 1}, t17)
        rec["winner_spec"] = dict(p["winner_spec"], block="compact") if rec["winner"] == "W1" else p["winner_spec"]
        dec["block"] = rec                      # stored first: build.py allows W2/W3 only after W1 won
        extra = [w for w in ("W2", "W3") if os.path.exists(os.path.join(RUNS, f"{folder(w)}_{t17[0]}", "outputs",
                                                                        "outputs_P2.jsonl"))]
        if rec["winner"] == "W1" and extra:
            k_w1 = resolve("W1")["k"]
            sub = rule({"W1": folder("W1"), **{w: folder(w) for w in extra}}, "W1",
                       {"W1": k_w1, **{w: SPECS[w]["k"] for w in extra}}, t17)
            rec["compact_k"] = sub
            if sub["winner"] != "W1":
                rec["winner"] = sub["winner"]
                rec["winner_spec"] = dict(rec["winner_spec"], select="top", k=SPECS[sub["winner"]]["k"])
    elif stage == "cards":
        t17 = tags(dec)
        rec = rule({c: folder(c) for c in ("N1", "N2", "N3")}, None, {"N1": 0, "N2": 1, "N3": 2}, t17)
        rec["winner_spec"] = {"cards": SPECS[rec["winner"]]["cards"]}
        dec["cards"] = rec
    elif stage == "final":
        t17 = tags(dec)
        if "block" not in dec or "cards" not in dec:
            raise SystemExit("decide the block and the cards first")
        pw, cw = dec["block"]["winner"], dec["cards"]["winner"]
        rec = rule({"patients:" + pw: folder(pw), "cards:" + cw: folder(cw), "N4": folder("N4")}, "patients:" + pw,
                   {"patients:" + pw: 0, "cards:" + cw: 1, "N4": 2}, t17)
        rec["winner_folder"] = rec["candidates"][rec["winner"]]["folder"]
        dec["final"] = rec
    else:
        raise SystemExit(__doc__)
    write_json(DPATH, dec)
    print(json.dumps(dec[stage], indent=1))


if __name__ == "__main__":
    main()
