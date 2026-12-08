"""Merge one LoRA checkpoint into the base model, so vLLM can load it like any model.

    python finetune/merge.py --name ft1 --ckpt checkpoint-38      # -> runs/ft/ft1/merged-checkpoint-38/

Base model and revision come from the run's manifest. Saves bf16 safetensors + the base tokenizer (same chat
template) + merge_manifest.json. Refuses to overwrite.
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--ckpt", required=True)
    a = ap.parse_args()
    run = os.path.join(ROOT, "runs", "ft", a.name)
    man = json.load(open(os.path.join(run, "manifest.json")))
    out = os.path.join(run, f"merged-{a.ckpt}")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; not overwriting")
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    base, rev = man["cfg"]["base"], man["cfg"]["revision"]
    model = AutoModelForCausalLM.from_pretrained(base, revision=rev, dtype=torch.bfloat16)
    model = PeftModel.from_pretrained(model, os.path.join(run, a.ckpt)).merge_and_unload()
    model.save_pretrained(out, safe_serialization=True)
    AutoTokenizer.from_pretrained(base, revision=rev).save_pretrained(out)
    json.dump({"base": base, "revision": rev, "adapter": os.path.join("runs", "ft", a.name, a.ckpt),
               "checkpoint": man["checkpoints"].get(a.ckpt)}, open(os.path.join(out, "merge_manifest.json"), "w"), indent=1)
    print(f"merged {a.ckpt} -> {out}")


if __name__ == "__main__":
    main()
