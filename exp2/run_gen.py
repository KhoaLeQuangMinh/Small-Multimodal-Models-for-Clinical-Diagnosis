"""Generate the replies of one model for one or more request folders (blackwell GPU).

    python exp2/run_gen.py --tag q17 --reqs runs/val_l1 runs/val_l2 ...
    python exp2/run_gen.py --tag q17 --reqs runs/val_l1 --dry-run     # checks only: files, prompt lengths, chat template

The model is loaded once; each folder is one llm.chat call with its 150 prompts, exactly like every earlier run
(exp1/run_vllm.py), so batching is the same for all runs. Settings come from exp2/common.py: pinned revision,
context 32,768, no output limit, greedy (thinking off and q25) or temperature 0.6 / top-p 0.95 / top-k 20 with a fixed
seed (thinking on). Writes runs/<folder>_<tag>/outputs/outputs_P2.jsonl (same fields as before) and run_manifest.json,
and appends one line per folder to runs/exp2/run_log.jsonl.

Safe to rerun after a crash: folders already complete for the current request file are skipped; outputs are written
to a temporary file and renamed, so a crash never leaves a half file; existing outputs are never overwritten unless
--force (only for a run that failed). --simulate writes synthetic replies WITHOUT a model, marked simulated in the
manifest; it exists only to test the pipeline in a sandbox copy, and every later step refuses simulated outputs.
"""
import argparse, datetime, json, os, platform, random, re, socket, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (EXP, GPU_UTIL, GREEDY, LEGACY_RUNS, MAX_MODEL_LEN, MODELS, N_CASES, RUNS, SEED, THINKING,  # noqa: E402
                    check_outputs, model_cfg, read_jsonl, sha256, write_json)

utc = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def jobs_for(tag, reqs, force):
    jobs, skipped = [], []
    for req in reqs:
        folder = os.path.basename(req.rstrip("/"))
        rfile = os.path.join(RUNS, folder, "requests_P2.jsonl")
        if not os.path.exists(rfile):
            raise SystemExit(f"missing {rfile}")
        run_dir = os.path.join(RUNS, f"{folder}_{tag}")
        ofile = os.path.join(run_dir, "outputs", "outputs_P2.jsonl")
        mpath = os.path.join(run_dir, "run_manifest.json")
        if os.path.exists(ofile) and not force:
            ok, why = check_outputs(rfile, ofile)
            legacy = ok and f"{folder}_{tag}" in LEGACY_RUNS and not os.path.exists(mpath)
            same = ok and (legacy or (os.path.exists(mpath) and json.load(open(mpath))["requests"]["sha256"] == sha256(rfile)))
            if same:
                skipped.append(folder)
                continue
            raise SystemExit(f"{ofile} exists but is not a complete run of the current requests "
                             f"({why or 'no manifest, or the request file changed'}); not touching it")
        requests = read_jsonl(rfile)
        if len(requests) != N_CASES:
            raise SystemExit(f"{rfile}: {len(requests)} requests, expected {N_CASES}")
        jobs.append({"folder": folder, "rfile": rfile, "run_dir": run_dir, "ofile": ofile, "requests": requests})
    return jobs, skipped


def preflight(cfg, jobs):
    """exact prompt token counts with the chat template used; the thinking switch must render as intended. A model
    run with another model's template (MedPsy with Qwen3-1.7B's) must render every prompt byte-identical to it.
    Returns the template string to pass to vLLM (None = the model's own)."""
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(cfg["hf"], revision=cfg["revision"])
    tmpl, ref, src = None, None, None
    if cfg.get("chat_template_from"):
        src = MODELS[cfg["chat_template_from"]]
        ref = AutoTokenizer.from_pretrained(src["hf"], revision=src["revision"])
        if ref.get_vocab() != tok.get_vocab():
            raise SystemExit("template donor has a different vocabulary")
        tmpl = ref.chat_template
    render = lambda t, msgs, tp=None: t.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                                             enable_thinking=cfg["thinking"], chat_template=tp)
    for j in jobs:
        texts = [render(tok, r["messages"], tmpl) for r in j["requests"]]
        if ref is not None:
            same = sum(t == render(ref, r["messages"]) for t, r in zip(texts, j["requests"]))
            if same != len(texts):
                raise SystemExit(f"{j['folder']}: only {same}/{len(texts)} prompts identical to {src['hf']}'s")
            print(f"  {j['folder']}: all {same} prompts byte-identical to {src['hf']}'s")
        lens = [len(tok(t, add_special_tokens=False)["input_ids"]) for t in texts]
        j["prompt_tokens"] = {"max": max(lens), "mean": round(sum(lens) / len(lens))}
        if max(lens) > MAX_MODEL_LEN - 2048:
            raise SystemExit(f"{j['folder']}: a prompt has {max(lens)} tokens; too close to the {MAX_MODEL_LEN} context")
        if any("MedPsy" in t for t in texts):
            raise SystemExit(f"{j['folder']}: the MedPsy identity line is in a prompt")
        print(f"  {j['folder']}: {len(texts)} requests, prompt tokens mean {j['prompt_tokens']['mean']} max {max(lens)}")
    text = render(tok, jobs[0]["requests"][0]["messages"], tmpl)
    print("  chat template ends with: ..." + text[-60:].replace("\n", "\\n"))
    if "Qwen3" in cfg["hf"] or "MedPsy" in cfg["hf"]:
        closed = text.endswith("<think>\n\n</think>\n\n")
        if cfg["thinking"] == closed:
            raise SystemExit(f"thinking={cfg['thinking']} but the template {'closes' if closed else 'opens'} the think block")
    return tmpl


def simulate(job, tag, cfg):
    """synthetic but well-formed replies (pipeline tests only): cites a real line of each source and is right with a
    probability that depends on the tag, the context shown and EXP2_SIM_BONUS ("val_w1:0.3,...")"""
    from units import parse_units
    folder = job["folder"]
    cases = {c["case_id"]: c for c in read_jsonl(os.path.join(RUNS, folder, "cases.jsonl"))}
    rpath = os.path.join(RUNS, folder, "retrieval.jsonl")
    retr = {r["case_id"]: r for r in read_jsonl(rpath)} if os.path.exists(rpath) else {}
    system = job["requests"][0]["messages"][0]["content"]
    diseases = re.findall(r"^- (.+)$", system.split("one of these diseases:\n")[1].split("\n\n")[0], re.M)
    bonus = dict((k, float(v)) for k, v in (x.split(":") for x in os.environ.get("EXP2_SIM_BONUS", "").split(",") if x))
    think = float(os.environ.get("EXP2_SIM_THINK", "0.08"))
    base = {"q25": 0.30, "q17": 0.40, "mp17": 0.45}[cfg["base_tag"].rstrip("t")] + (think if cfg["thinking"] else 0)
    rows = []
    for r in job["requests"]:
        q, msg = r["case_id"], r["messages"][1]["content"]
        gold = cases[q]["main"] or cases[q]["secondary"]
        u = parse_units(msg)
        hit = any(set(x["gold"]) & set(gold) for x in retr.get(q, {}).get("retrieved", []))
        skill = min(0.95, base + bonus.get(folder, 0) + (0.25 if hit else 0) + (0.05 if "G1" in u else 0))
        rng = random.Random(f"{folder}|{cfg['base_tag']}|{cfg['seed']}|{q}")
        final = gold[0] if rng.random() < skill else rng.choice([d for d in diseases if d not in gold])
        others = [d for d in diseases if d != final]
        c2, c3 = rng.sample(others, 2)
        lines = ["Reasoning for the case:", f'R1. [CASE->S1: "{" ".join(u["CASE"]["S1"].split()[:6])}"] A finding.']
        if "T1" in u and "K1" in u["T1"]:
            lines.append(f'R2. [T1->K1: "{" ".join(u["T1"]["K1"].split()[:5])}"] The past patient.')
        if "G1" in u:
            lines.append(f'R3. [G1->S1: "{" ".join(u["G1"]["S1"].split()[:5])}"] The note.')
        if rng.random() < 0.1:
            c3 = "tuberculosis"                      # a name off the list -> a format failure, as real models make
        lines += ["Candidates:", f"C1. {final}: explains R1. [OWN] Knowledge.", f"C2. {c2}: less likely.",
                  f"C3. {c3}: less likely.", f"Final diagnosis: {final}"]
        reply = ("<think>\nsimulated reasoning\n</think>\n\n" if cfg["thinking"] else "") + "\n".join(lines)
        rows.append({"case_id": q, "prompt": "P2", "reply": reply, "out_tokens": len(reply.split()), "finish_reason": "stop"})
    return rows


def write_run(job, tag, cfg, rows, extra):
    """write outputs (temp file + rename), check them, then the manifest and the log line"""
    os.makedirs(os.path.join(job["run_dir"], "outputs"), exist_ok=True)
    tmp = job["ofile"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
    os.replace(tmp, job["ofile"])
    ok, why = check_outputs(job["rfile"], job["ofile"])
    if not ok:
        raise SystemExit(f"{job['ofile']}: written but invalid ({why})")
    toks = [x["out_tokens"] for x in rows]
    rec = {"run_folder": f"{job['folder']}_{tag}", "tag": tag, "model": cfg["hf"], "revision": cfg["revision"],
           "thinking": cfg["thinking"], "seed": cfg["seed"],
           "requests": {"path": os.path.relpath(job["rfile"], os.path.dirname(RUNS)), "sha256": sha256(job["rfile"]),
                        "n": len(job["requests"]), "prompt_tokens": job.get("prompt_tokens")},
           "outputs": {"path": os.path.relpath(job["ofile"], os.path.dirname(RUNS)), "sha256": sha256(job["ofile"])},
           "out_tokens_mean": round(sum(toks) / len(toks)), "out_tokens_max": max(toks),
           "finish_length": sum(x["finish_reason"] == "length" for x in rows),
           "replies_with_think_end": sum("</think>" in x["reply"] for x in rows), **extra}
    write_json(os.path.join(job["run_dir"], "run_manifest.json"), rec)
    os.makedirs(EXP, exist_ok=True)
    with open(os.path.join(EXP, "run_log.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{job['folder']}_{tag}: {len(rows)} cases in {extra.get('seconds')}s, mean {rec['out_tokens_mean']} out tokens, "
          f"cut at context {rec['finish_length']}{' (SIMULATED)' if extra.get('simulated') else ''}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--reqs", nargs="+", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="redo folders whose outputs exist (only for a failed run)")
    ap.add_argument("--simulate", action="store_true", help="synthetic replies, no model (pipeline tests only)")
    a = ap.parse_args()
    cfg = model_cfg(a.tag)
    jobs, skipped = jobs_for(a.tag, a.reqs, a.force)
    print(f"{a.tag}: {cfg['hf']}@{cfg['revision'][:12]} thinking={cfg['thinking']} seed={cfg['seed']} | "
          f"{len(jobs)} to run, {len(skipped)} already complete {skipped or ''}")
    if not jobs:
        return
    tmpl = preflight(cfg, jobs)
    if a.dry_run:
        print("dry run: nothing generated")
        return
    template_note = (f"from {MODELS[cfg['chat_template_from']]['hf']}@{MODELS[cfg['chat_template_from']]['revision']}"
                     if tmpl else "model's own")
    if a.simulate:
        for j in jobs:
            write_run(j, a.tag, cfg, simulate(j, a.tag, cfg), {"simulated": True, "chat_template": template_note,
                                                                "seconds": 0, "start_utc": utc(), "end_utc": utc()})
        return

    import torch, transformers, vllm
    from vllm import LLM, SamplingParams
    t0 = time.time()
    llm = LLM(model=cfg["hf"], revision=cfg["revision"], tokenizer_revision=cfg["revision"], dtype="bfloat16",
              max_model_len=MAX_MODEL_LEN, gpu_memory_utilization=GPU_UTIL, seed=SEED)
    load_s = round(time.time() - t0, 1)
    sp = (SamplingParams(**THINKING, seed=cfg["seed"], max_tokens=None) if cfg["thinking"]
          else SamplingParams(**GREEDY, max_tokens=None))
    kwargs = {"enable_thinking": cfg["thinking"]}
    env = {"vllm": vllm.__version__, "torch": torch.__version__, "transformers": transformers.__version__,
           "gpu": torch.cuda.get_device_name(0), "host": socket.gethostname(), "python": platform.python_version()}
    for j in jobs:
        start, t1 = utc(), time.time()
        outs = llm.chat([r["messages"] for r in j["requests"]], sp, use_tqdm=False, chat_template=tmpl,
                        chat_template_kwargs=kwargs)
        rows = [{"case_id": r["case_id"], "prompt": "P2", "reply": o.outputs[0].text,
                 "out_tokens": len(o.outputs[0].token_ids), "finish_reason": o.outputs[0].finish_reason}
                for r, o in zip(j["requests"], outs)]
        write_run(j, a.tag, cfg, rows, {
            "simulated": False, "sampling": repr(sp), "chat_template_kwargs": kwargs, "chat_template": template_note,
            "max_model_len": MAX_MODEL_LEN, "gpu_memory_utilization": GPU_UTIL, "llm_seed": SEED,
            "model_load_seconds": load_s, "seconds": round(time.time() - t1, 1), "start_utc": start,
            "end_utc": utc(), **env})


if __name__ == "__main__":
    main()
