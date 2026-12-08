"""Generate replies for request folders with the base student or a merged fine-tuned checkpoint (blackwell GPU).

    python finetune/gen.py --tag ft1e2 --model runs/ft/ft1/merged-checkpoint-76 --reqs runs/val_n4 runs/val_norag_v2
    python finetune/gen.py --tag q17 --model q17 --reqs runs/test_n4            # base model by its exp2 tag
    python finetune/gen.py --tag q17t --model q17t --reqs runs/test_n4          # thinking on (exp2 sampling, seed 0)
    python finetune/gen.py --tag mp17 --model mp17 --prompt P0 --reqs runs/val_norag_v2   # other prompt file
    python finetune/gen.py ... --dry-run                                         # checks only

Same settings as every exp2 run (exp2/common.py, as exp2/run_gen.py): bf16, context 32,768, no output limit, seed 0,
one llm.chat call per folder; greedy with thinking off, temperature 0.6 / top-p 0.95 / top-k 20 with thinking on;
MedPsy runs with Qwen3-1.7B's chat template (every prompt checked byte-identical). Unlike exp2/run_gen.py it accepts
any number of requests (test has 244), a local merged model and P0/P1 request files. Writes
runs/<folder>_<tag>/outputs/outputs_<P>.jsonl + run_manifest.json (run_manifest_<P>.json for P0/P1, so an existing P2
manifest is never touched) and appends to runs/ft/run_log.jsonl. Never overwrites outputs. Score with the frozen scorer:
    python rag/score_v2.py --norag val_norag_v2 --rag val_n4 --model <tag> --prompts P2
"""
import argparse, datetime, json, os, platform, socket, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp2"))
from common import (GPU_UTIL, GREEDY, MAX_MODEL_LEN, MODELS, RUNS, SEED, THINKING, check_outputs, read_jsonl,  # noqa: E402
                    sha256, write_json)  # noqa: E402

utc = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def model_spec(model):
    """an exp2 tag (pinned HF revision, its thinking mode and template donor) or a merged checkpoint (thinking off)"""
    if model in MODELS:
        cfg = MODELS[model]
        return {"path": cfg["hf"], "revision": cfg["revision"], "source": f"{cfg['hf']}@{cfg['revision']}",
                "thinking": cfg["thinking"], "template_from": cfg.get("chat_template_from")}
    path = os.path.join(ROOT, model) if not os.path.isabs(model) else model
    mm = json.load(open(os.path.join(path, "merge_manifest.json")))
    return {"path": path, "revision": None, "source": mm, "thinking": False, "template_from": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True, help="output folders are runs/<folder>_<tag>")
    ap.add_argument("--model", required=True, help="exp2 tag (e.g. q17) or runs/ft/<name>/merged-<ckpt>")
    ap.add_argument("--reqs", nargs="+", required=True)
    ap.add_argument("--prompt", default="P2", choices=["P0", "P1", "P2"], help="request file requests_<P>.jsonl")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    spec, P = model_spec(a.model), a.prompt
    think = spec["thinking"]
    jobs = []
    for req in a.reqs:
        folder = os.path.basename(req.rstrip("/"))
        rfile = os.path.join(RUNS, folder, f"requests_{P}.jsonl")
        ofile = os.path.join(RUNS, f"{folder}_{a.tag}", "outputs", f"outputs_{P}.jsonl")
        if os.path.exists(ofile):
            raise SystemExit(f"{ofile} exists; not overwriting")
        jobs.append({"folder": folder, "rfile": rfile, "ofile": ofile, "requests": read_jsonl(rfile)})

    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(spec["path"], revision=spec["revision"])
    tmpl, ref = None, None
    if spec["template_from"]:                       # MedPsy: Qwen3-1.7B's template (as exp2/run_gen.py)
        src = MODELS[spec["template_from"]]
        ref = AutoTokenizer.from_pretrained(src["hf"], revision=src["revision"])
        if ref.get_vocab() != tok.get_vocab():
            raise SystemExit("template donor has a different vocabulary")
        tmpl = ref.chat_template
    render = lambda t, msgs, tp=None: t.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                                             enable_thinking=think, chat_template=tp)
    for j in jobs:
        texts = [render(tok, r["messages"], tmpl) for r in j["requests"]]
        if ref is not None and texts != [render(ref, r["messages"]) for r in j["requests"]]:
            raise SystemExit(f"{j['folder']}: prompts not byte-identical to the template donor's")
        if any("MedPsy" in t for t in texts):
            raise SystemExit(f"{j['folder']}: the MedPsy identity line is in a prompt")
        if any(t.endswith("<think>\n\n</think>\n\n") == think for t in texts):
            raise SystemExit(f"{j['folder']}: thinking={think} but the template does not render it so")
        lens = [len(tok(t, add_special_tokens=False)["input_ids"]) for t in texts]
        if max(lens) > MAX_MODEL_LEN - 2048:
            raise SystemExit(f"{j['folder']}: a prompt has {max(lens)} tokens; too close to {MAX_MODEL_LEN}")
        j["prompt_tokens"] = {"max": max(lens), "mean": round(sum(lens) / len(lens))}
        print(f"  {j['folder']}: {len(texts)} requests, prompt tokens mean {j['prompt_tokens']['mean']} max {max(lens)}")
    if a.dry_run:
        print("dry run: nothing generated")
        return

    import torch, transformers, vllm
    from vllm import LLM, SamplingParams
    llm = LLM(model=spec["path"], revision=spec["revision"], tokenizer_revision=spec["revision"], dtype="bfloat16",
              max_model_len=MAX_MODEL_LEN, gpu_memory_utilization=GPU_UTIL, seed=SEED)
    sp = SamplingParams(**THINKING, seed=SEED, max_tokens=None) if think else SamplingParams(**GREEDY, max_tokens=None)
    env = {"vllm": vllm.__version__, "torch": torch.__version__, "transformers": transformers.__version__,
           "gpu": torch.cuda.get_device_name(0), "host": socket.gethostname(), "python": platform.python_version()}
    for j in jobs:
        start, t0 = utc(), time.time()
        outs = llm.chat([r["messages"] for r in j["requests"]], sp, use_tqdm=False, chat_template=tmpl,
                        chat_template_kwargs={"enable_thinking": think})
        rows = [{"case_id": r["case_id"], "prompt": P, "reply": o.outputs[0].text,
                 "out_tokens": len(o.outputs[0].token_ids), "finish_reason": o.outputs[0].finish_reason}
                for r, o in zip(j["requests"], outs)]
        os.makedirs(os.path.dirname(j["ofile"]), exist_ok=True)
        with open(j["ofile"] + ".tmp", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
        os.replace(j["ofile"] + ".tmp", j["ofile"])
        ok, why = check_outputs(j["rfile"], j["ofile"])
        if not ok:
            raise SystemExit(f"{j['ofile']}: invalid ({why})")
        toks = [x["out_tokens"] for x in rows]
        rec = {"run_folder": f"{j['folder']}_{a.tag}", "tag": a.tag, "model": spec["source"], "thinking": think, "prompt": P,
               "chat_template": f"from {spec['template_from']}" if tmpl else "model's own",
               "requests": {"path": os.path.relpath(j["rfile"], ROOT), "sha256": sha256(j["rfile"]), "n": len(rows),
                            "prompt_tokens": j["prompt_tokens"]},
               "outputs": {"path": os.path.relpath(j["ofile"], ROOT), "sha256": sha256(j["ofile"])},
               "sampling": repr(sp), "out_tokens_mean": round(sum(toks) / len(toks)), "out_tokens_max": max(toks),
               "finish_length": sum(x["finish_reason"] == "length" for x in rows),
               "seconds": round(time.time() - t0, 1), "start_utc": start, "end_utc": utc(), "env": env}
        mname = "run_manifest.json" if P == "P2" else f"run_manifest_{P}.json"
        write_json(os.path.join(os.path.dirname(os.path.dirname(j["ofile"])), mname), rec)
        os.makedirs(os.path.join(RUNS, "ft"), exist_ok=True)
        with open(os.path.join(RUNS, "ft", "run_log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{rec['run_folder']}: {len(rows)} cases in {rec['seconds']}s, mean {rec['out_tokens_mean']} out tokens, "
              f"cut {rec['finish_length']}", flush=True)


if __name__ == "__main__":
    main()
