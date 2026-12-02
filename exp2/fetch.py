"""Download every model of the experiment at its pinned revision into the shared cache (blackwell), before any run.

    HF_HOME=/data/shared-cache/huggingface python exp2/fetch.py

Generation models (exp2/common.py MODELS) and embedders (EMBEDDERS); retries each download 3 times; then loads each
tokenizer once to prove the files are usable. Nothing is generated.
"""
import os, sys, time

from huggingface_hub import snapshot_download
from transformers import AutoTokenizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EMBEDDERS, MODELS  # noqa: E402

repos = sorted({(m["hf"], m["revision"]) for m in MODELS.values()} | {(e["hf"], e["revision"]) for e in EMBEDDERS.values()})
for repo, rev in repos:
    for attempt in range(1, 4):
        try:
            path = snapshot_download(repo, revision=rev)
            AutoTokenizer.from_pretrained(repo, revision=rev)
            print(f"ok  {repo}@{rev[:12]} -> {path}", flush=True)
            break
        except Exception as e:  # network or hub errors: retry, then stop with the reason
            print(f"try {attempt} failed for {repo}@{rev[:12]}: {e}", flush=True)
            if attempt == 3:
                raise SystemExit(f"could not download {repo}")
            time.sleep(30 * attempt)
print(f"all {len(repos)} models present")
