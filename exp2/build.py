"""Build the request folders of the LLM runs (docs/RAG_EXPERIMENT_PLAN.md).

    python exp2/build.py --check            # rebuild no-RAG and B1 in memory: must equal the existing folders byte for byte
    python exp2/build.py L1 L2 L3 K1 K3 K5 D3 N1 N2 N3
    python exp2/build.py W1                  # after the patient-setting decision;  N4 after the block and card decisions

Every folder gets the same system prompt (prompts/v2 P2), the same 150 cases and the same case text (frozen
rag/units.user_message); only the "Retrieved context" block differs. Each folder: cases.jsonl, requests_P2.jsonl,
retrieval.jsonl (patients shown; empty when none), cards.jsonl (cards shown), build_manifest.json (spec, decisions
used, input and output checksums, prompt sizes). An existing folder is never overwritten with different content.
"""
import argparse, json, os, random, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CARDS, CASES, EXP, LIBRARY, PROMPT, RUNS, SEED, card_block, load_records, query_text,  # noqa: E402
                    read_jsonl, sha256, val_records, verify_setup, write_json)
from units import user_message  # noqa: E402  (frozen)
from build_rag_requests import BM25  # noqa: E402

SPECS = {   # select: top / random / oracle / diverse; block: full / compact; cards: all / vote / sim
    "B1": {"folder": "val_rag_v2", "retriever": "bm25", "select": "top", "k": 2, "block": "full", "cards": None},
    "L1": {"folder": "val_l1", "retriever": None, "select": "random", "k": 2, "block": "full", "cards": None},
    "L2": {"folder": "val_l2", "retriever": "R*", "select": "oracle", "k": 2, "block": "full", "cards": None},
    "L3": {"folder": "val_l3", "retriever": "R*", "select": "top", "k": 2, "block": "full", "cards": None},
    "K1": {"folder": "val_k1", "retriever": "R*", "select": "top", "k": 1, "block": "full", "cards": None},
    "K3": {"folder": "val_k3", "retriever": "R*", "select": "top", "k": 3, "block": "full", "cards": None},
    "K5": {"folder": "val_k5", "retriever": "R*", "select": "top", "k": 5, "block": "full", "cards": None},
    "D3": {"folder": "val_d3", "retriever": "R*", "select": "diverse", "k": 3, "block": "full", "cards": None},
    "W1": {"folder": "val_w1", "patients": "stage5", "block": "compact", "cards": None},
    "W2": {"folder": "val_w2", "retriever": "R*", "select": "top", "k": 3, "block": "compact", "cards": None},
    "W3": {"folder": "val_w3", "retriever": "R*", "select": "top", "k": 5, "block": "compact", "cards": None},
    "N1": {"folder": "val_n1", "retriever": None, "select": None, "k": 0, "block": None, "cards": "all"},
    "N2": {"folder": "val_n2", "retriever": None, "select": None, "k": 0, "block": None, "cards": "vote"},
    "N3": {"folder": "val_n3", "retriever": None, "select": None, "k": 0, "block": None, "cards": "sim"},
    "N4": {"folder": "val_n4", "patients": "stage6", "cards": "stage7"},
}
NO_RAG_FOLDER = "val_norag_v2"


def decisions():
    path = os.path.join(EXP, "decisions.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def resolve(run_id):
    """the spec with every 'R*' / 'best' replaced by the recorded decision (refuses if the decision is missing)"""
    s, dec = dict(SPECS[run_id]), decisions()

    def need(key):
        if key not in dec:
            raise SystemExit(f"{run_id} needs the '{key}' decision first (runs/exp2/decisions.json)")
        return dec[key]
    if s.get("patients") == "stage5":
        s.update({k: v for k, v in need("patients")["winner_spec"].items() if k in ("retriever", "select", "k")})
    if s.get("patients") == "stage6":
        s.update({k: v for k, v in need("block")["winner_spec"].items() if k in ("retriever", "select", "k", "block")})
    if s.get("cards") == "stage7":
        s["cards"] = need("cards")["winner_spec"]["cards"]
    if s.get("retriever") == "R*":
        s["retriever"] = need("retriever")["R_star"]
    if s.get("cards") == "sim":
        s["card_matcher"] = need("retriever")["card_matcher"]
    s.pop("patients", None)
    return s


def compact(block):
    """K lines + only the S#/I# lines they cite (original numbers); header, captions and K sections unchanged"""
    lines = block.split("\n")
    cited = set(re.findall(r"\bS\d+\b", " ".join(re.findall(r"\[([SI\d, ]+)\]", " ".join(l for l in lines if re.match(r"^K\d+: ", l))))))
    out = []
    for l in lines:
        m = re.match(r"^(S\d+): ", l)
        if not m or m.group(1) in cited:
            out.append(l)
    return "\n".join(out)


def load_ranking(name):
    path = os.path.join(EXP, f"rank_{name}_val.jsonl")
    if not os.path.exists(path):
        raise SystemExit(f"missing {path}: run python exp2/retrieval.py rank first")
    rk = {r["case_id"]: [(c, s) for c, s in r["ranking"]] for r in read_jsonl(path)}
    assert len(rk) == 150, path
    return rk, path


def skip_reason(run_id, spec, files):
    """runs the plan says not to build: L3 when R* is BM25 (= B1); W2/W3 unless W1 won, or when identical to W1"""
    dec = decisions()
    if run_id == "L3" and spec["retriever"] == "bm25":
        return "R* is BM25, so L3 would equal B1 (runs/val_rag_v2)"
    if run_id in ("W2", "W3"):
        if dec.get("block", {}).get("winner") != "W1":
            return "W2/W3 are only run when W1 (compact block) wins"
        w1 = os.path.join(RUNS, SPECS["W1"]["folder"], "requests_P2.jsonl")
        if os.path.exists(w1) and open(w1, encoding="utf-8").read() == files["requests_P2.jsonl"]:
            return "identical to W1"
    return None


def case_entry(r):   # identical to rag/build_rag_requests.py
    return {"case_id": r["case_id"], "article_id": r["article_id"], "split": r["split"],
            "main": [l["disease"] for l in r["labels"] if l["role"] == "main"],
            "secondary": [l["disease"] for l in r["labels"] if l["role"] == "secondary"],
            "case_prompt": r["vignette"]["text"], "captions": r["vignette"]["captions"]}


def system_prompt(recs):   # identical to rag/build_rag_requests.py
    diseases = sorted({l["disease"] for r in recs for l in r["labels"]}, key=str.lower)
    return open(PROMPT, encoding="utf-8").read().strip().replace("{DISEASES}", "\n".join(f"- {d}" for d in diseases))


def build(run_id, spec, recs, lib, ranking=None, choice=None):
    """-> ({filename: text} for the run folder, prompt-size stats)"""
    val, system = val_records(recs), system_prompt(recs)
    cards = {c["disease"]: c for c in read_jsonl(CARDS)} if spec.get("cards") else {}
    if choice is None and spec.get("cards") in ("vote", "sim"):
        choice = {r["case_id"]: r for r in read_jsonl(os.path.join(EXP, "cards_choice_val.jsonl"))}
    ids = sorted(lib)
    cases, reqs, retr, shown_cards, sizes = [], [], [], [], []
    for r in val:
        q, gold = r["case_id"], r["gold"]
        pool = [c for c in ids if lib[c]["article_id"] != r["article_id"]]
        k, sel = spec.get("k") or 0, spec.get("select")
        if not k:
            top = []
        elif sel == "random":
            top = [(c, None) for c in random.Random(f"{run_id}-{SEED}-{q}").sample(pool, k)]
        elif sel == "top":
            top = ranking[q][:k]
        elif sel == "oracle":
            top = [(c, s) for c, s in ranking[q] if set(lib[c]["gold"]) & set(gold)][:k]
        elif sel == "diverse":
            shown, top = set(), []
            for c, s in ranking[q]:
                if not set(lib[c]["gold"]) & shown:
                    top.append((c, s))
                    shown |= set(lib[c]["gold"])
                if len(top) == k:
                    break
        else:
            raise SystemExit(f"unknown select {sel}")
        assert len(top) == k and all(lib[c]["article_id"] != r["article_id"] for c, _ in top)
        blocks = [f"[T{i}] {compact(lib[c]['block']) if spec['block'] == 'compact' else lib[c]['block']}"
                  for i, (c, _) in enumerate(top, 1)]
        mode = spec.get("cards")
        dz = (sorted(cards, key=str.lower) if mode == "all" else choice[q]["vote"] if mode == "vote"
              else choice[q][spec["card_matcher"]] if mode == "sim" else [])
        blocks += [card_block(cards[d], i) for i, d in enumerate(dz, 1)]
        context = "\n\n".join(blocks) or None
        msg = user_message(r["vignette"]["text"], r["vignette"]["captions"], context)
        cases.append(case_entry(r))
        reqs.append({"case_id": q, "messages": [{"role": "system", "content": system}, {"role": "user", "content": msg}]})
        retr.append({"case_id": q, "gold": gold, "retrieved": [
            {"rank": i, "case_id": c, "score": None if s is None else round(s, 3), "gold": lib[c]["gold"]}
            for i, (c, s) in enumerate(top, 1)]})
        shown_cards.append({"case_id": q, "cards": dz})
        sizes.append(len(system.split()) + len(msg.split()))
    dump = lambda rows: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
    files = {"cases.jsonl": dump(cases), "requests_P2.jsonl": dump(reqs), "retrieval.jsonl": dump(retr)}
    if spec.get("cards"):
        files["cards.jsonl"] = dump(shown_cards)
    stats = {"words_median": statistics.median(sizes), "words_max": max(sizes),
             "est_tokens_max": int(max(sizes) * 1.4)}
    return files, stats


def check(recs, lib):
    """the new builder must reproduce the existing no-RAG and RAG v1 (B1) requests exactly"""
    bm = BM25({c: x["index_text"] for c, x in lib.items()})
    val = val_records(recs)
    ranking = {r["case_id"]: [(c, s) for s, c in bm.rank(query_text(r)) if lib[c]["article_id"] != r["article_id"]] for r in val}
    ok = True
    for name, spec, folder, names in [
            ("no RAG", {"k": 0, "block": None, "cards": None}, NO_RAG_FOLDER, ["requests_P2.jsonl", "cases.jsonl"]),
            ("B1", SPECS["B1"], "val_rag_v2", ["requests_P2.jsonl", "cases.jsonl", "retrieval.jsonl"])]:
        files, _ = build("B1", spec, recs, lib, ranking)
        for fn in names:
            same = files[fn] == open(os.path.join(RUNS, folder, fn), encoding="utf-8").read()
            ok &= same
            print(f"{name:7s} {fn:18s} identical to runs/{folder}/{fn}: {same}")
    raise SystemExit(0 if ok else "CHECK FAILED")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.runs:
        verify_setup()
    recs = load_records()
    lib = {x["case_id"]: x for x in read_jsonl(LIBRARY)}
    if a.check:
        check(recs, lib)
    for run_id in a.runs:
        if run_id == "B1":
            print("B1 is the existing runs/val_rag_v2 (checked by --check); nothing to build")
            continue
        spec = resolve(run_id)
        ranking, rpath = load_ranking(spec["retriever"]) if spec.get("retriever") else (None, None)
        files, stats = build(run_id, spec, recs, lib, ranking)
        why = skip_reason(run_id, spec, files)
        if why:
            print(f"{run_id}: not built: {why}")
            continue
        out = os.path.join(RUNS, spec["folder"])
        if os.path.exists(out) and os.listdir(out):
            same = all(os.path.exists(os.path.join(out, fn)) and
                       open(os.path.join(out, fn), encoding="utf-8").read() == txt for fn, txt in files.items())
            if not same:
                raise SystemExit(f"{out} exists with different or missing content; not overwriting")
            print(f"{run_id}: {out} already built with identical content")
            continue
        os.makedirs(out, exist_ok=True)
        for fn, txt in files.items():
            open(os.path.join(out, fn), "w", encoding="utf-8").write(txt)
        inputs = {p: sha256(os.path.join(os.path.dirname(RUNS), p)) for p in
                  ["data/cases_final.jsonl", "data/rag_library_v1.jsonl", "prompts/v2/P2_structured.txt"]
                  + (["data/disease_cards_v1.jsonl"] if spec.get("cards") else [])
                  + (["runs/exp2/cards_choice_val.jsonl"] if spec.get("cards") in ("vote", "sim") else [])}
        if rpath:
            inputs[os.path.relpath(rpath, os.path.dirname(RUNS))] = sha256(rpath)
        write_json(os.path.join(out, "build_manifest.json"), {
            "run": run_id, "spec": spec, "decisions_used": decisions() if any(
                SPECS[run_id].get(x) in ("R*", "stage5", "stage6", "stage7", "sim") for x in ("retriever", "patients", "cards")) else {},
            "inputs_sha256": inputs, "outputs_sha256": {fn: sha256(os.path.join(out, fn)) for fn in files},
            "n_cases": 150, "prompt_size": stats})
        print(f"{run_id}: built {out} | prompt words median {stats['words_median']}, max {stats['words_max']} "
              f"(~{stats['est_tokens_max']} tokens max)")


if __name__ == "__main__":
    main()
