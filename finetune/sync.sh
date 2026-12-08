#!/bin/bash
# Copy fine-tuning code and inputs to blackwell, or results back.
#   bash finetune/sync.sh up runs/val_n4 runs/val_norag_v2     # code + training data + these request folders (all prompts)
#   bash finetune/sync.sh up runs/test_emb/queries.jsonl       # single files too
#   bash finetune/sync.sh down ft1 runs/val_n4_ft1e1 ...       # run manifest + adapters of ft1, and output folders
# Merged models stay on blackwell. "down" never overwrites a file that already exists here.
set -eu
cd "$(dirname "$0")/.."
R=blackwell:slm/ft
mode=$1; shift
if [ "$mode" = up ]; then
  ssh blackwell 'mkdir -p ~/slm/ft ~/slm/logs'
  rsync -aR finetune/*.py finetune/remote.sh exp2/common.py exp2/embed.py runs/ft_data_v1/train.jsonl runs/ft_data_v1/manifest.json "$R/"
  for d in "$@"; do
    if [ -f "$d" ]; then rsync -aR "$d" "$R/"; else rsync -aR "$d"/requests_P*.jsonl "$R/"; fi   # a file, or a request folder
  done
else
  for d in "$@"; do
    case $d in
      runs/*) rsync -a --ignore-existing "$R/$d/" "$d/" ;;
      *)      mkdir -p "runs/ft/$d"; rsync -a --ignore-existing --exclude 'merged-*' "$R/runs/ft/$d/" "runs/ft/$d/" ;;
    esac
  done
  rsync -a "$R/runs/ft/run_log.jsonl" runs/ft/run_log_blackwell.jsonl 2>/dev/null || true
fi
