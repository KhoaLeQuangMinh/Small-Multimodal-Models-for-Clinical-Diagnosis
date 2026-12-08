"""Build teacher requests: usable train cases + the final RAG setting (N4), with the teacher prompt.

    python teacher/build_requests.py --check                 # val N4 rebuilt here must equal runs/val_n4 byte for byte
    python teacher/build_requests.py --n 30 --out teacher_pilot30

N4 (runs/exp2/decisions.json): 2 patients from R* (hybrid, full block) + 3 cards by vote over R*'s top 20.
Retrieval is leave-one-article-out: a case never sees a library patient from its own article (so never itself).
Reuses exp2 code unchanged (Retrievers, vote, card_block, case_entry) and the frozen rag/units.user_message.

Output runs/<out>/: cases.jsonl (labels: for scoring only, never shown to the teacher), requests_P2.jsonl (system =
prompts/teacher/P2_teacher.txt), retrieval.jsonl, cards.jsonl, build_manifest.json, and prompts/<case_id>.txt
(the exact system + user message one teacher subagent reads).
"""
import argparse, collections, json, os, random, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp2"))
from common import (CARDS, EXP, LIBRARY, PROMPT, RUNS, card_block, load_records, read_jsonl, sha256,  # noqa: E402
                    train_queries, val_records, verify_setup, write_json)
from retrieval import Retrievers, vote  # noqa: E402
from build import case_entry  # noqa: E402
from units import user_message  # noqa: E402  (frozen)

TEACHER_PROMPT = os.path.join(ROOT, "prompts", "teacher", "P2_teacher.txt")
SEED = "teacher-pilot-20261206"


def final_setting():
    dec = json.load(open(os.path.join(EXP, "decisions.json")))
    r_star = dec["retriever"]["R_star"]                       # e.g. hybrid_qwen3emb_w0.25
    pat, cards = dec["block"]["winner_spec"], dec["cards"]["winner_spec"]["cards"]
    assert r_star.startswith("hybrid_") and pat["retriever"] == r_star and pat["select"] == "top" \
        and pat["block"] == "full" and cards == "vote", (r_star, pat, cards)
    emb, w = r_star[len("hybrid_"):].rsplit("_w", 1)
    return {"retriever": r_star, "embedder": emb, "w": float(w), "k": pat["k"], "block": "full", "cards": "vote"}


def system_prompt(recs, path):   # same as exp2/build.system_prompt, with the prompt file as a parameter
    diseases = sorted({l["disease"] for r in recs for l in r["labels"]}, key=str.lower)
    return open(path, encoding="utf-8").read().strip().replace("{DISEASES}", "\n".join(f"- {d}" for d in diseases))


def n4(r, R, lib, cards, s):
    rk = R.hybrid(s["embedder"], s["w"], r)
    top = rk[:s["k"]]
    assert all(lib[c]["article_id"] != r["article_id"] for c, _ in top)
    dz = vote(rk, lib)
    blocks = [f"[T{i}] {lib[c]['block']}" for i, (c, _) in enumerate(top, 1)]
    blocks += [card_block(cards[d], i) for i, d in enumerate(dz, 1)]
    return user_message(r["vignette"]["text"], r["vignette"]["captions"], "\n\n".join(blocks)), top, dz


def pick(train, n):
    """one case per disease (by first gold label), then random fill; fixed seed"""
    rng, by = random.Random(SEED), collections.defaultdict(list)
    for r in train:
        by[r["gold"][0]].append(r)
    chosen = [rng.choice(by[d]) for d in sorted(by, key=str.lower)][:n]
    rest = [r for r in train if r not in chosen]
    chosen += rng.sample(rest, n - len(chosen))
    return sorted(chosen, key=lambda r: r["case_id"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--n", type=int, default=30, help="number of train cases (0 = all usable train cases)")
    ap.add_argument("--out", default="teacher_pilot30")
    a = ap.parse_args()
    verify_setup()
    recs = load_records()
    lib = {x["case_id"]: x for x in read_jsonl(LIBRARY)}
    cards = {c["disease"]: c for c in read_jsonl(CARDS)}
    s, R = final_setting(), Retrievers(lib, recs)

    if a.check:
        ref = {x["case_id"]: x["messages"][1]["content"] for x in read_jsonl(os.path.join(RUNS, "val_n4", "requests_P2.jsonl"))}
        same = sum(n4(r, R, lib, cards, s)[0] == ref[r["case_id"]] for r in val_records(recs))
        print(f"val N4 rebuilt: {same}/{len(ref)} user messages identical to runs/val_n4")
        raise SystemExit(0 if same == len(ref) else "CHECK FAILED")

    train = train_queries(recs)
    chosen = pick(train, a.n) if a.n else train
    out = os.path.join(RUNS, a.out)
    if os.path.exists(out) and os.listdir(out):
        raise SystemExit(f"{out} exists; not overwriting")
    os.makedirs(os.path.join(out, "prompts"))
    system = system_prompt(recs, TEACHER_PROMPT)
    rows = collections.defaultdict(list)
    for r in chosen:
        msg, top, dz = n4(r, R, lib, cards, s)
        q = r["case_id"]
        rows["cases"].append(case_entry(r))
        rows["requests_P2"].append({"case_id": q, "messages": [{"role": "system", "content": system},
                                                               {"role": "user", "content": msg}]})
        rows["retrieval"].append({"case_id": q, "gold": r["gold"], "retrieved": [
            {"rank": i, "case_id": c, "score": round(sc, 6), "gold": lib[c]["gold"]} for i, (c, sc) in enumerate(top, 1)]})
        rows["cards"].append({"case_id": q, "cards": dz})
        open(os.path.join(out, "prompts", f"{q}.txt"), "w", encoding="utf-8").write(
            f"=== SYSTEM ===\n{system}\n\n=== USER ===\n{msg}\n")
    for name, rs in rows.items():
        with open(os.path.join(out, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rs)
    inputs = ["data/cases_final.jsonl", "data/rag_library_v1.jsonl", "data/disease_cards_v1.jsonl",
              "prompts/teacher/P2_teacher.txt", "prompts/v2/P2_structured.txt", "runs/exp2/decisions.json"]
    write_json(os.path.join(out, "build_manifest.json"), {
        "setting": s, "seed": SEED, "n_cases": len(chosen), "case_ids": [r["case_id"] for r in chosen],
        "inputs_sha256": {p: sha256(os.path.join(ROOT, p)) for p in inputs},
        "outputs_sha256": {f"{n}.jsonl": sha256(os.path.join(out, f"{n}.jsonl")) for n in rows}})
    words = sorted(len(x["messages"][0]["content"].split()) + len(x["messages"][1]["content"].split())
                   for x in rows["requests_P2"])
    print(f"built {out}: {len(chosen)} cases, prompt words median {words[len(words) // 2]}, max {words[-1]}")


if __name__ == "__main__":
    main()
