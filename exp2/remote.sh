#!/bin/bash
# Run GPU work on blackwell (from ~/slm/exp2). Refuses to start if anyone is using the GPU.
#   bash exp2/remote.sh "fetch"
#   bash exp2/remote.sh "embed bioclinical" "embed neuml" "embed qwen3emb"
#   bash exp2/remote.sh "gen q17 runs/val_l1 runs/val_l2" "gen mp17 runs/val_l1 runs/val_l2" "gen q25 runs/val_l1 runs/val_l2"
# Each quoted group loads its model once. Log: ~/slm/logs/exp2-<time>.log (start it with nohup ... &).
set -u
cd ~/slm/exp2
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
procs=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)
if [ "$procs" -gt 0 ] || [ "$used" -gt 2000 ]; then echo "GPU busy (${used} MiB, ${procs} processes) - not starting" >&2; exit 1; fi
export HF_HOME=/data/shared-cache/huggingface
PY=~/slm/.venv/bin/python
for group in "$@"; do
  set -- $group
  kind=$1; shift
  echo "=== $(date -u +%FT%TZ) $kind $*"
  if [ "$kind" = fetch ]; then
    $PY exp2/fetch.py || { echo "=== FAILED fetch"; exit 1; }
  elif [ "$kind" = embed ]; then
    $PY exp2/embed.py "$1" runs/exp2/embed_inputs.jsonl runs/exp2/emb || echo "=== FAILED embed $1"
  else
    tag=$1; shift
    $PY exp2/run_gen.py --tag "$tag" --reqs "$@" || echo "=== FAILED gen $tag"
  fi
done
echo "=== ALL DONE $(date -u +%FT%TZ)"
