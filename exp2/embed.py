"""Embed the retrieval texts with one embedder (GPU on blackwell; CPU works for small tests).

    python exp2/embed.py bioclinical runs/exp2/embed_inputs.jsonl runs/exp2/emb     # also: neuml, qwen3emb

Input rows {"id", "role", "text"}; role is lib (library patient), query (a case) or card. Pooling follows each model
card: BioClinical-ModernBERT and its NeuML embedding version = mean of last-layer token vectors; Qwen3-Embedding-0.6B
= last token with left padding, and its queries get 'Instruct: {task}\nQuery:{text}' (documents and cards get no
instruction). Queries are embedded once per task (patient search, card search); an embedder without instructions
gets the same vector for both. Texts longer than 8,192 tokens are cut (counted in the manifest).
All vectors are L2-normalised float32. Writes <out>/<embedder>.npz (ids per group + matrices) and a manifest with
model, revision and checksums. Checks: finite values, unit norms. Out of GPU memory -> the batch is halved and
retried. Skips the embedder when its output already exists for the same input file (rerun-safe).
"""
import argparse, collections, datetime, json, os, platform, sys, time

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EMBEDDERS, read_jsonl, sha256, write_json  # noqa: E402

TOKENS_PER_BATCH = 32768


def pool(hidden, mask, how):
    if how == "mean":
        m = mask.unsqueeze(-1).to(hidden.dtype)
        return (hidden * m).sum(1) / m.sum(1).clamp(min=1)
    # last token; with left padding the last position is always a real token (checked)
    if not bool((mask[:, -1] == 1).all()):
        raise RuntimeError("left padding expected for last-token pooling")
    return hidden[:, -1]


def embed(texts, tok, model, cfg, device, budget=TOKENS_PER_BATCH):
    """vectors in input order; batches of similar length; halves the batch on CUDA out-of-memory"""
    order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
    out = [None] * len(texts)
    i = 0
    while i < len(order):
        n_tok = len(tok(texts[order[i]], truncation=True, max_length=cfg["max_len"])["input_ids"])
        bs = max(1, budget // max(n_tok, 1))
        idx = order[i:i + bs]
        try:
            enc = tok([texts[j] for j in idx], padding=True, truncation=True, max_length=cfg["max_len"],
                      return_tensors="pt").to(device)
            with torch.inference_mode():
                h = model(**enc).last_hidden_state
            v = F.normalize(pool(h, enc["attention_mask"], cfg["pooling"]).float(), p=2, dim=1).cpu().numpy()
        except torch.cuda.OutOfMemoryError:
            if bs == 1:
                raise
            torch.cuda.empty_cache()
            budget = max(n_tok, budget // 2)
            print(f"  out of memory at batch {bs}; token budget -> {budget}", flush=True)
            continue
        for j, row in zip(idx, v):
            out[j] = row
        i += bs
    return np.stack(out).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("embedder", choices=sorted(EMBEDDERS))
    ap.add_argument("inputs")
    ap.add_argument("outdir")
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--limit", type=int, default=0, help="only the first N texts of each role (testing)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cfg = EMBEDDERS[a.embedder]
    path = os.path.join(a.outdir, f"{a.embedder}.npz")
    mpath = os.path.join(a.outdir, f"{a.embedder}.manifest.json")
    in_sha = sha256(a.inputs)
    if os.path.exists(path) and os.path.exists(mpath) and not a.force:
        m = json.load(open(mpath))
        if m["inputs"]["sha256"] == in_sha and m["inputs"]["limit"] == a.limit and m["output_sha256"] == sha256(path):
            print(f"{a.embedder}: already embedded for these inputs ({path}); skipping")
            return
    rows = read_jsonl(a.inputs)
    if a.limit:
        count, kept = collections.Counter(), []
        for r in rows:
            if count[r["role"]] < a.limit:
                kept.append(r)
                count[r["role"]] += 1
        rows = kept
    t0 = time.time()
    dtype = torch.bfloat16 if a.device == "cuda" else torch.float32
    tok = AutoTokenizer.from_pretrained(cfg["hf"], revision=cfg["revision"],
                                        padding_side="left" if cfg["pooling"] == "last" else "right")
    model = AutoModel.from_pretrained(cfg["hf"], revision=cfg["revision"], dtype=dtype).to(a.device).eval()

    def instruct(task, text):
        return f"Instruct: {task}\nQuery:{text}" if task else text

    groups = {"lib": "lib", "card": "card", "query_patient": "query", "query_card": "query"}
    task = {"lib": None, "card": None, "query_patient": cfg["task_patient"], "query_card": cfg["task_card"]}
    arrays, truncated = {}, {}
    for g, role in groups.items():
        rs = [r for r in rows if r["role"] == role]
        texts = [instruct(task[g], r["text"]) for r in rs]
        if g == "query_card" and cfg["task_card"] == cfg["task_patient"]:
            arrays[g] = arrays["query_patient"]                     # same texts -> same vectors
        else:
            arrays[g] = embed(texts, tok, model, cfg, a.device)
        arrays[g + "_ids"] = np.array([r["id"] for r in rs])
        truncated[g] = sum(len(tok(t)["input_ids"]) > cfg["max_len"] for t in texts)
        v = arrays[g]
        if not (np.isfinite(v).all() and np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-3)):
            raise SystemExit(f"bad vectors in {g}")
        print(f"{a.embedder}: {g} {v.shape}, cut at {cfg['max_len']} tokens: {truncated[g]} | {time.time() - t0:.0f}s",
              flush=True)
    os.makedirs(a.outdir, exist_ok=True)
    tmp = path + ".tmp.npz"
    np.savez(tmp, **arrays)
    os.replace(tmp, path)
    write_json(mpath, {
        "embedder": a.embedder, "model": cfg["hf"], "revision": cfg["revision"], "pooling": cfg["pooling"],
        "max_len": cfg["max_len"], "task_patient": cfg["task_patient"], "task_card": cfg["task_card"],
        "truncated_texts": truncated, "device": a.device, "dtype": str(dtype), "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(0) if a.device == "cuda" else None, "host": platform.node(),
        "inputs": {"path": a.inputs, "sha256": in_sha, "n": len(rows), "limit": a.limit},
        "output_sha256": sha256(path), "seconds": round(time.time() - t0, 1),
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")})
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
