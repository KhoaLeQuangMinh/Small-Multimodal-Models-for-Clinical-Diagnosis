#!/bin/bash
set -eu
cd ~/slm/ft
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
procs=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)
if [ "$procs" -gt 0 ] || [ "$used" -gt 2000 ]; then
  echo "GPU busy (${used} MiB, ${procs} processes) - aborting" >&2
  exit 1
fi
export HF_HOME=/data/shared-cache/huggingface
PY=~/slm/.venv/bin/python

echo "=== [1/2] Claim-to-Quote Entailment $(date -u +%FT%TZ) ==="
$PY eval_reasoning/check_entailment.py

echo "=== [2/2] CoT Faithfulness Interventions $(date -u +%FT%TZ) ==="
$PY eval_reasoning/check_faithfulness.py

echo "=== ALL DONE $(date -u +%FT%TZ) ==="
