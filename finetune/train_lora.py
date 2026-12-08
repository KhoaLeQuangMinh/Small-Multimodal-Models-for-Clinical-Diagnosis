"""LoRA fine-tuning of the student (Qwen3-1.7B, thinking off) on runs/<data>/train.jsonl (finetune/build_sft.py).

    python finetune/train_lora.py --name ft1 --dry-run        # tokenise + checks only, no model, no GPU
    python finetune/train_lora.py --name ft1                   # train (blackwell); -> runs/ft/ft1/
    python finetune/train_lora.py --name smoke --max-steps 2   # pipeline test: 2 optimizer steps

Settings are fixed in CFG (docs/FINETUNING_PLAN.md) and written to the manifest; change them only by editing CFG.
Each example = the generation prompt rendered alone by the chat template (thinking off, ends with an empty think
block), then the teacher reply + <|im_end|>. The loss is on the reply tokens only (prompt labels = -100). No packing,
no truncation: the token counts must equal the ones build_sft.py recorded, otherwise it stops.

Writes runs/ft/<name>/: checkpoint-<step>/ (LoRA adapter, one per epoch), manifest.json (CFG, data sha256, versions,
GPU, step -> epoch, loss log, time). Refuses to overwrite.
"""
import argparse, hashlib, json, math, os, platform, socket, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")

CFG = {
    "base": "Qwen/Qwen3-1.7B", "revision": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",   # = exp2 MODELS["q17"]
    "data": "ft_data_v1", "thinking": False, "max_len": 10240,
    "lora": {"r": 16, "lora_alpha": 32, "lora_dropout": 0.05, "bias": "none",
             "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]},
    "lr": 1e-4, "scheduler": "cosine", "warmup_frac": 0.05, "epochs": 3,
    "batch": 1, "grad_accum": 16,             # 16 examples per optimizer step
    "weight_decay": 0.0, "max_grad_norm": 1.0, "dtype": "bfloat16", "gradient_checkpointing": True, "seed": 0,
}
END = "<|im_end|>"


def load_examples(tok, data):
    """token ids + labels for every example; stops if a count differs from build_sft.py's"""
    rows = [json.loads(l) for l in open(os.path.join(RUNS, data, "train.jsonl"), encoding="utf-8")]
    man = json.load(open(os.path.join(RUNS, data, "manifest.json")))
    assert man["revision"] == CFG["revision"] and man["max_len"] <= CFG["max_len"], "data built for another setup"
    out = []
    for r in rows:
        prompt = tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True,
                                         enable_thinking=CFG["thinking"])
        assert prompt.endswith("<think>\n\n</think>\n\n"), "thinking-off template did not close the think block"
        p = tok(prompt, add_special_tokens=False)["input_ids"]
        c = tok(r["completion"] + END, add_special_tokens=False)["input_ids"]
        if (len(p), len(c)) != (r["tokens"]["prompt"], r["tokens"]["completion"]):
            raise SystemExit(f"{r['case_id']}: token counts {len(p)}/{len(c)} differ from build_sft.py's "
                             f"{r['tokens']} (tokenizer or chat template changed)")
        assert len(p) + len(c) <= CFG["max_len"] and c[-1] == tok.convert_tokens_to_ids(END)
        out.append({"input_ids": p + c, "labels": [-100] * len(p) + c})
    return out, man


def collate(pad_id):
    import torch
    def f(batch):
        n = max(len(b["input_ids"]) for b in batch)
        pad = lambda xs, v: xs + [v] * (n - len(xs))
        return {"input_ids": torch.tensor([pad(b["input_ids"], pad_id) for b in batch]),
                "attention_mask": torch.tensor([pad([1] * len(b["input_ids"]), 0) for b in batch]),
                "labels": torch.tensor([pad(b["labels"], -100) for b in batch])}
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True, help="run name -> runs/ft/<name>/")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-steps", type=int, default=0, help="pipeline test only")
    ap.add_argument("--lr", type=float, default=CFG["lr"], help="learning rate (default CFG; recorded in the manifest)")
    a = ap.parse_args()
    CFG["lr"] = a.lr
    out = os.path.join(RUNS, "ft", a.name)
    if os.path.exists(out) and not a.dry_run:
        raise SystemExit(f"{out} exists; not overwriting")
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(CFG["base"], revision=CFG["revision"])
    data, man = load_examples(tok, CFG["data"])
    per_epoch = math.ceil(len(data) / (CFG["batch"] * CFG["grad_accum"]))
    total = a.max_steps or per_epoch * CFG["epochs"]
    warmup = math.ceil(CFG["warmup_frac"] * total)
    print(f"{len(data)} examples | {per_epoch} optimizer steps per epoch, {total} total, warmup {warmup} | "
          f"longest {max(len(d['input_ids']) for d in data)} tokens | trained tokens per epoch "
          f"{sum(sum(x != -100 for x in d['labels']) for d in data):,}")
    if a.dry_run:
        print("dry run: no model loaded")
        return

    import torch, transformers, peft
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, Trainer, TrainingArguments, set_seed
    set_seed(CFG["seed"])
    model = AutoModelForCausalLM.from_pretrained(CFG["base"], revision=CFG["revision"], dtype=torch.bfloat16,
                                                 attn_implementation="sdpa")
    model.config.use_cache = False
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(task_type="CAUSAL_LM", **CFG["lora"]))
    trainable, allp = model.get_nb_trainable_parameters()
    print(f"trainable parameters {trainable:,} of {allp:,} ({trainable / allp:.2%})")
    args = TrainingArguments(
        output_dir=out, per_device_train_batch_size=CFG["batch"], gradient_accumulation_steps=CFG["grad_accum"],
        num_train_epochs=CFG["epochs"], max_steps=a.max_steps or -1, learning_rate=CFG["lr"],
        lr_scheduler_type=CFG["scheduler"], warmup_steps=warmup, weight_decay=CFG["weight_decay"],
        max_grad_norm=CFG["max_grad_norm"], bf16=True, gradient_checkpointing=CFG["gradient_checkpointing"],
        gradient_checkpointing_kwargs={"use_reentrant": False}, logging_steps=1, save_strategy="epoch",
        save_only_model=True, report_to="none", seed=CFG["seed"], data_seed=CFG["seed"],
        remove_unused_columns=False, dataloader_num_workers=0)
    trainer = Trainer(model=model, args=args, train_dataset=data, data_collator=collate(tok.pad_token_id))
    start, t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), time.time()
    trainer.train()
    if a.max_steps:
        trainer.save_model(os.path.join(out, f"checkpoint-{a.max_steps}"))
    ckpts = sorted((d for d in os.listdir(out) if d.startswith("checkpoint-")), key=lambda d: int(d.split("-")[1]))
    train_file = os.path.join(RUNS, CFG["data"], "train.jsonl")
    rec = {"name": a.name, "cfg": CFG, "smoke_test_max_steps": a.max_steps or None,
           "data": {"folder": CFG["data"], "n": len(data), "train_sha256": hashlib.sha256(open(train_file, "rb").read()).hexdigest(),
                    "manifest_train_sha256": man["train_sha256"]},
           "steps": {"per_epoch": per_epoch, "total": trainer.state.global_step, "warmup": warmup},
           "checkpoints": {d: {"step": int(d.split("-")[1]), "epoch": round(int(d.split("-")[1]) / per_epoch, 2)} for d in ckpts},
           "trainable_params": trainable, "log": trainer.state.log_history,
           "seconds": round(time.time() - t0), "start_utc": start,
           "env": {"torch": torch.__version__, "transformers": transformers.__version__, "peft": peft.__version__,
                   "gpu": torch.cuda.get_device_name(0), "host": socket.gethostname(), "python": platform.python_version(),
                   "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1)}}
    assert rec["data"]["train_sha256"] == man["train_sha256"], "train.jsonl changed after build_sft.py"
    json.dump(rec, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    print(f"done in {rec['seconds']}s, peak GPU {rec['env']['peak_gpu_gb']} GB, checkpoints {list(rec['checkpoints'])}")


if __name__ == "__main__":
    main()
