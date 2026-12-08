"""Embed extra retrieval queries with one exp2 embedder, exactly as exp2/embed.py embeds queries (blackwell GPU).

    python finetune/embed_queries.py qwen3emb runs/test_emb/queries.jsonl runs/test_emb

Input rows {"id", "text"} (finetune/build_test.py queries). Uses exp2/embed.py's embed() and pooling unchanged; the
query gets 'Instruct: {task_patient}\\nQuery:{text}' as in exp2. Writes <out>/<embedder>_queries.npz (ids, vectors) and
a manifest. The pinned exp2 embeddings (runs/exp2/emb) are not touched.
"""
import argparse, datetime, os, platform, sys

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "exp2"))
from common import EMBEDDERS, read_jsonl, sha256, write_json  # noqa: E402
from embed import embed  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("embedder", choices=sorted(EMBEDDERS))
    ap.add_argument("inputs")
    ap.add_argument("outdir")
    a = ap.parse_args()
    cfg = EMBEDDERS[a.embedder]
    path = os.path.join(a.outdir, f"{a.embedder}_queries.npz")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists; not overwriting")
    rows = read_jsonl(a.inputs)
    t0 = datetime.datetime.now()
    tok = AutoTokenizer.from_pretrained(cfg["hf"], revision=cfg["revision"],
                                        padding_side="left" if cfg["pooling"] == "last" else "right")
    model = AutoModel.from_pretrained(cfg["hf"], revision=cfg["revision"], dtype=torch.bfloat16).to("cuda").eval()
    task = cfg["task_patient"]
    texts = [f"Instruct: {task}\nQuery:{r['text']}" if task else r["text"] for r in rows]
    v = embed(texts, tok, model, cfg, "cuda")
    if not (np.isfinite(v).all() and np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-3)):
        raise SystemExit("bad vectors")
    os.makedirs(a.outdir, exist_ok=True)
    np.savez(path, ids=np.array([r["id"] for r in rows]), query_patient=v)
    write_json(os.path.join(a.outdir, f"{a.embedder}_queries.manifest.json"), {
        "embedder": a.embedder, "model": cfg["hf"], "revision": cfg["revision"], "pooling": cfg["pooling"],
        "task_patient": task, "truncated": sum(len(tok(t)["input_ids"]) > cfg["max_len"] for t in texts),
        "inputs": {"path": a.inputs, "sha256": sha256(a.inputs), "n": len(rows)}, "output_sha256": sha256(path),
        "torch": torch.__version__, "gpu": torch.cuda.get_device_name(0), "host": platform.node(),
        "seconds": round((datetime.datetime.now() - t0).total_seconds(), 1),
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")})
    print(f"wrote {path}: {v.shape}")


if __name__ == "__main__":
    main()
