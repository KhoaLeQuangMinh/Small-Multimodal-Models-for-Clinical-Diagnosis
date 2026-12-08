"""Build the fine-tuning set: the teacher's correct traces, with the input the STUDENT sees (plain P2, not the teacher prompt).

    python finetune/build_sft.py                 # -> runs/ft_data_v1/
    python finetune/build_sft.py --out NAME

One example = the student's request (system = prompts/v2/P2_structured.txt, the same system as runs/val_n4; user = the
same N4 message the teacher saw) + the teacher's reply as the target. Kept: traces whose final diagnosis is correct,
minus EXCLUDE. Token counts use the student tokenizer at the pinned revision with thinking OFF, exactly as at inference
(generation prompt rendered alone, then the reply + <|im_end|>). Refuses if any example is longer than MAX_LEN, because
a cut example would lose its Final diagnosis line.

Writes runs/<out>/train.jsonl ({case_id, messages, completion}) and manifest.json (sources + sha256, kept/excluded
counts, token statistics).
"""
import argparse, collections, hashlib, json, os, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")
BASE = "Qwen/Qwen3-1.7B"
REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"     # = exp2/common.py MODELS["q17"]
MAX_LEN = 10240
END = "<|im_end|>"
TEACHER_REQ, TEACHER_OUT = "teacher_train", "teacher_train_teacher"
EXCLUDE = {"PMC5522694_01": "R8 quotes another case of the same package as its T2 (leak inside a subagent chunk)"}

rd = lambda *p: [json.loads(l) for l in open(os.path.join(RUNS, *p), encoding="utf-8")]
sha = lambda p: hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()


def student_system():
    """the system message of the validation requests (runs/val_n4); checked to be P2_structured with the disease list"""
    system = rd("val_n4", "requests_P2.jsonl")[0]["messages"][0]["content"]
    block = system.split("one of these diseases:\n")[1].split("\n\n")[0]
    p2 = open(os.path.join(ROOT, "prompts", "v2", "P2_structured.txt"), encoding="utf-8").read().strip()
    assert p2.replace("{DISEASES}", block) == system, "val_n4 system is not prompts/v2/P2_structured.txt"
    assert all(r["messages"][0]["content"] == system for r in rd("val_n4", "requests_P2.jsonl"))
    return system


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ft_data_v1")
    a = ap.parse_args()
    out = os.path.join(RUNS, a.out)
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; not overwriting")
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(BASE, revision=REVISION)

    system = student_system()
    reqs = {r["case_id"]: r for r in rd(TEACHER_REQ, "requests_P2.jsonl")}
    replies = {r["case_id"]: r["reply"] for r in rd(TEACHER_OUT, "outputs", "outputs_P2.jsonl")}
    scored = {r["case_id"]: r for r in rd(TEACHER_OUT, "scored_P2.jsonl")}
    assert set(reqs) == set(replies) == set(scored), "teacher requests, replies and scores do not cover the same cases"
    teacher_system = next(iter(reqs.values()))["messages"][0]["content"]
    assert teacher_system.split("one of these diseases:\n")[1].split("\n\n")[0] == \
        system.split("one of these diseases:\n")[1].split("\n\n")[0], "teacher and student disease lists differ"

    rows, lens, wrong = [], [], []
    for cid in sorted(reqs):
        if not scored[cid]["correct"]:
            wrong.append(cid)
            continue
        if cid in EXCLUDE:
            continue
        user = reqs[cid]["messages"][1]
        assert user["role"] == "user"
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user["content"]}]
        reply = replies[cid].strip()
        assert reply.startswith("Reasoning for the case:") and reply.splitlines()[-1].startswith("Final diagnosis:"), cid
        prompt = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        assert prompt.endswith("<think>\n\n</think>\n\n"), "thinking-off template did not close the think block"
        n_prompt = len(tok(prompt, add_special_tokens=False)["input_ids"])
        n_reply = len(tok(reply + END, add_special_tokens=False)["input_ids"])
        if n_prompt + n_reply > MAX_LEN:
            raise SystemExit(f"{cid}: {n_prompt}+{n_reply} tokens > MAX_LEN {MAX_LEN}; raise MAX_LEN, never truncate")
        lens.append((n_prompt, n_reply))
        rows.append({"case_id": cid, "gold": scored[cid]["gold"], "messages": messages, "completion": reply,
                     "tokens": {"prompt": n_prompt, "completion": n_reply}})

    os.makedirs(out)
    with open(os.path.join(out, "train.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    tot = [p + c for p, c in lens]
    q = lambda xs: {"min": min(xs), "median": int(statistics.median(xs)), "p90": int(statistics.quantiles(xs, n=10)[8]),
                    "max": max(xs), "sum": sum(xs)}
    diseases = collections.Counter(g for r in rows for g in r["gold"])
    man = {"n": len(rows), "base": BASE, "revision": REVISION, "max_len": MAX_LEN, "thinking": False,
           "rule": "teacher final diagnosis correct (rag/score_v2.py), minus EXCLUDE",
           "excluded": {"wrong_diagnosis": len(wrong), "listed": EXCLUDE},
           "tokens": {"prompt": q([p for p, _ in lens]), "completion": q([c for _, c in lens]), "total": q(tot)},
           "diseases": dict(diseases.most_common()),
           "sources": {p: sha(p) for p in [f"runs/{TEACHER_REQ}/requests_P2.jsonl",
                                           f"runs/{TEACHER_OUT}/outputs/outputs_P2.jsonl",
                                           f"runs/{TEACHER_OUT}/scored_P2.jsonl", "runs/val_n4/requests_P2.jsonl",
                                           "prompts/v2/P2_structured.txt"]},
           "train_sha256": sha(os.path.relpath(os.path.join(out, "train.jsonl"), ROOT))}
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print(f"wrote {out}: {len(rows)} examples (excluded {len(wrong)} wrong + {len(EXCLUDE)} listed)")
    print(f"tokens per example: prompt median {man['tokens']['prompt']['median']}, "
          f"completion median {man['tokens']['completion']['median']} max {man['tokens']['completion']['max']}, "
          f"total max {man['tokens']['total']['max']} (limit {MAX_LEN}); "
          f"trained (completion) tokens per epoch {man['tokens']['completion']['sum']:,}, "
          f"all tokens per epoch {man['tokens']['total']['sum']:,}")


if __name__ == "__main__":
    main()
