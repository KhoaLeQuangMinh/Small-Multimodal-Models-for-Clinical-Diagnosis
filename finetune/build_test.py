"""Build the test requests runs/test_n4/ (244 test cases, final RAG setting N4, plain P2 = the student's prompt).

    python finetune/build_test.py queries   # runs/test_emb/queries.jsonl: val (150, for the check) + test (244) queries
    #   on blackwell: python finetune/embed_queries.py qwen3emb runs/test_emb/queries.jsonl runs/test_emb
    python finetune/build_test.py build     # check on val, then write runs/test_n4/

Same code path as validation and the teacher (teacher/build_requests.n4 with exp2's Retrievers, vote, card_block and
the frozen rag/units.user_message): 2 patients from the hybrid retriever (BM25 weight 0.25 + Qwen3-Embedding) with
the full block, + 3 cards by vote over the top 20. Library = the 783 train patients; a case never sees its own
article. The library and card vectors are the pinned exp2 ones; only the query vectors are new.

Checks before writing: (1) with the pinned vectors the builder rebuilds runs/val_n4 byte for byte (same code path);
(2) the val queries embedded in the new run agree with the pinned vectors (cosine >= 0.999) and give the same val
retrieval quality (+-2 cases); they are not byte-identical because bf16 results depend on the batch. Writes cases.jsonl, requests_P2.jsonl, retrieval.jsonl, cards.jsonl,
build_manifest.json. Refuses to overwrite.
"""
import collections, json, os, sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp2"))
from common import (CARDS, LIBRARY, PROMPT, RUNS, load_records, query_text, read_jsonl, sha256,  # noqa: E402
                    val_records, verify_setup, write_json, write_jsonl)
from build import case_entry  # noqa: E402
from retrieval import Retrievers, vote  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("teacher_build_requests", os.path.join(ROOT, "teacher", "build_requests.py"))
_tb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tb)                      # by path: exp1/ also has a build_requests.py on sys.path
final_setting, n4, system_prompt = _tb.final_setting, _tb.n4, _tb.system_prompt

EMB_DIR = os.path.join(RUNS, "test_emb")
QUERIES = os.path.join(EMB_DIR, "queries.jsonl")
OUT = os.path.join(RUNS, "test_n4")


def test_records(recs):
    test = sorted((r for r in recs if r["split"] == "test" and r["usable"]), key=lambda r: r["case_id"])
    assert len(test) == 244, len(test)
    return test


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    recs = load_records()
    val, test = val_records(recs), test_records(recs)
    if step == "queries":
        write_jsonl(QUERIES, [{"id": r["case_id"], "text": query_text(r)} for r in val + test])
        print(f"{QUERIES}: {len(val)} val + {len(test)} test, sha256 {sha256(QUERIES)[:12]}")
        return
    if step != "build":
        raise SystemExit(__doc__)
    if os.path.exists(OUT):
        raise SystemExit(f"{OUT} exists; not overwriting")
    verify_setup()
    s = final_setting()
    lib = {x["case_id"]: x for x in read_jsonl(LIBRARY)}
    cards = {c["disease"]: c for c in read_jsonl(CARDS)}
    z = np.load(os.path.join(EMB_DIR, f"{s['embedder']}_queries.npz"))
    new = dict(zip(z["ids"], z["query_patient"]))
    assert set(new) == {r["case_id"] for r in val + test}

    # check 1 (code path): with the pinned vectors this builder reproduces runs/val_n4 byte for byte
    R_old = Retrievers(lib, recs)
    old_q = R_old.emb[s["embedder"]]["q"]
    system = system_prompt(recs, PROMPT)
    ref = read_jsonl(os.path.join(RUNS, "val_n4", "requests_P2.jsonl"))
    same_user = sum(n4(r, R_old, lib, cards, s)[0] == x["messages"][1]["content"] for r, x in zip(val, ref))
    same_sys = sum(x["messages"][0]["content"] == system for x in ref)
    print(f"check 1, pinned vectors: val N4 user messages {same_user}/150, system {same_sys}/150 identical")
    if same_user != 150 or same_sys != 150:
        raise SystemExit("CHECK 1 FAILED: not writing runs/test_n4")
    # check 2 (new vectors): same model and settings, so the val vectors must agree with the pinned ones up to bf16
    # batch noise (texts are batched by length, so batches differ from the pinned run). Near-tied patients can swap
    # (8/150 top-2 picks on the first build); retrieval quality must stay the same.
    R = Retrievers(lib, recs)
    R.emb[s["embedder"]]["q"] = dict(old_q, **new)        # new val + test query vectors; library side unchanged
    cos = [float(new[r["case_id"]] @ old_q[r["case_id"]]) for r in val]

    def quality(Rx, rs):
        rk = [(r, Rx.hybrid(s["embedder"], s["w"], r)) for r in rs]
        return (sum(any(set(lib[c]["gold"]) & set(r["gold"]) for c, _ in x[:s["k"]]) for r, x in rk),
                sum(bool(set(vote(x, lib)) & set(r["gold"])) for r, x in rk))
    q_old, q_new = quality(R_old, val), quality(R, val)
    same_new = sum(n4(r, R, lib, cards, s)[0] == x["messages"][1]["content"] for r, x in zip(val, ref))
    print(f"check 2, new vectors: cosine to pinned min {min(cos):.6f}; val prompts identical {same_new}/150; "
          f"val Hit@{s['k']} {q_old[0]} -> {q_new[0]}, correct card in 3 {q_old[1]} -> {q_new[1]}")
    if min(cos) < 0.999 or abs(q_old[0] - q_new[0]) > 2 or abs(q_old[1] - q_new[1]) > 2:
        raise SystemExit("CHECK 2 FAILED: not writing runs/test_n4")

    rows = collections.defaultdict(list)
    test_arts = {r["article_id"] for r in test}
    assert not any(x["article_id"] in test_arts for x in lib.values()), "a library patient shares a test article"
    for r in test:
        msg, top, dz = n4(r, R, lib, cards, s)
        q = r["case_id"]
        rows["cases"].append(case_entry(r))
        rows["requests_P2"].append({"case_id": q, "messages": [{"role": "system", "content": system},
                                                               {"role": "user", "content": msg}]})
        rows["retrieval"].append({"case_id": q, "gold": r["gold"], "retrieved": [
            {"rank": i, "case_id": c, "score": round(sc, 6), "gold": lib[c]["gold"]} for i, (c, sc) in enumerate(top, 1)]})
        rows["cards"].append({"case_id": q, "cards": dz})
    os.makedirs(OUT)
    for name, rs in rows.items():
        write_jsonl(os.path.join(OUT, f"{name}.jsonl"), rs)
    inputs = ["data/cases_final.jsonl", "data/rag_library_v1.jsonl", "data/disease_cards_v1.jsonl",
              "prompts/v2/P2_structured.txt", "runs/exp2/decisions.json",
              f"runs/test_emb/{s['embedder']}_queries.npz", "runs/test_emb/queries.jsonl"]
    hit = [any(set(x["gold"]) & set(r["gold"]) for x in rr["retrieved"]) for r, rr in zip(test, rows["retrieval"])]
    card_hit = [bool(set(c["cards"]) & set(r["gold"])) for r, c in zip(test, rows["cards"])]
    write_json(os.path.join(OUT, "build_manifest.json"), {
        "setting": s, "n_cases": len(test), "split": "test",
        "check": {"pinned_vectors_val_identical": {"user": same_user, "system": same_sys},
                  "new_vectors": {"val_query_cosine_min": round(min(cos), 6), "val_prompts_identical": same_new,
                                  "val_hit": [q_old[0], q_new[0]], "val_card_in_3": [q_old[1], q_new[1]],
                                  "why_not_identical": "bf16 batch noise: batches differ from the pinned run"}},
        "test_hit_at_2": round(sum(hit) / len(test), 4), "test_correct_card_in_3": round(sum(card_hit) / len(test), 4),
        "inputs_sha256": {p: sha256(os.path.join(ROOT, p)) for p in inputs},
        "outputs_sha256": {f"{n}.jsonl": sha256(os.path.join(OUT, f"{n}.jsonl")) for n in rows}})
    words = sorted(len(x["messages"][0]["content"].split()) + len(x["messages"][1]["content"].split())
                   for x in rows["requests_P2"])
    print(f"built {OUT}: {len(test)} cases | prompt words median {words[len(words) // 2]}, max {words[-1]} | "
          f"Hit@2 {sum(hit) / len(test):.2f} | correct card in 3 {sum(card_hit) / len(test):.2f}")


if __name__ == "__main__":
    main()
