"""Run Qwen3.5-4B on experiment 1 request files (runs on the GPU server, inside sbatch).

    python run_vllm.py REQ_DIR OUT_DIR P0 P1 P2 P3

Loads the model once and runs each prompt in turn. Writes OUT_DIR/outputs_<P>.jsonl:
{"case_id", "prompt", "reply", "out_tokens", "finish_reason"} and prints the time per prompt.
"""
import json, os, sys, time
from vllm import LLM, SamplingParams

MODEL = os.environ.get("MODEL", "Qwen/Qwen3.5-4B")  # e.g. MODEL=Qwen/Qwen2.5-3B-Instruct (no thinking mode: run P0-P2 only)
SETTINGS = {
    # max_tokens=None: no output limit; a reply ends when the model stops (or, only in a loop, at the context limit)
    "P0": dict(thinking=False, sp=SamplingParams(temperature=0, max_tokens=None)),
    "P1": dict(thinking=False, sp=SamplingParams(temperature=0, max_tokens=None)),
    "P2": dict(thinking=False, sp=SamplingParams(temperature=0, max_tokens=None)),
    "P3": dict(thinking=True, sp=SamplingParams(temperature=0.6, top_p=0.95, top_k=20, max_tokens=16384, seed=0)),
}


def main():
    req_dir, out_dir, pids = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    llm = LLM(model=MODEL, dtype="bfloat16", max_model_len=32768, gpu_memory_utilization=0.9, seed=0)
    for pid in pids:
        reqs = [json.loads(l) for l in open(os.path.join(req_dir, f"requests_{pid}.jsonl"), encoding="utf-8")]
        cfg = SETTINGS[pid]
        t = time.time()
        outs = llm.chat([r["messages"] for r in reqs], cfg["sp"], use_tqdm=False,
                        chat_template_kwargs={"enable_thinking": cfg["thinking"]})
        dt = time.time() - t
        with open(os.path.join(out_dir, f"outputs_{pid}.jsonl"), "w", encoding="utf-8") as fh:
            for r, o in zip(reqs, outs):
                g = o.outputs[0]
                fh.write(json.dumps({"case_id": r["case_id"], "prompt": pid, "reply": g.text,
                                     "out_tokens": len(g.token_ids), "finish_reason": g.finish_reason},
                                    ensure_ascii=False) + "\n")
        n_tok = sum(len(o.outputs[0].token_ids) for o in outs)
        print(f"{pid}: {len(reqs)} cases in {dt:.0f}s, mean {n_tok / len(reqs):.0f} out tokens", flush=True)


if __name__ == "__main__":
    main()
