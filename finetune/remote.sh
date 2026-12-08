#!/bin/bash
# Run fine-tuning work on blackwell (from ~/slm/ft). Refuses to start if anyone is using the GPU.
#   bash finetune/remote.sh "train ft1"                                   # LoRA training -> runs/ft/ft1/
#   bash finetune/remote.sh "merge ft1 checkpoint-38"                     # -> runs/ft/ft1/merged-checkpoint-38/
#   bash finetune/remote.sh "gen ft1e1 runs/ft/ft1/merged-checkpoint-38 runs/val_n4 runs/val_norag_v2"
#   bash finetune/remote.sh "all ft1"     # train, merge every epoch checkpoint, generate val_n4 (with RAG only) for each
#   bash finetune/remote.sh "all ft2 2e-4"   # same with another learning rate
#   bash finetune/remote.sh "genp q17 q17 P0 runs/val_norag_v2"            # P0/P1 request files
#   bash finetune/remote.sh "embed qwen3emb runs/test_emb/queries.jsonl runs/test_emb"
# Start it with nohup ... > ~/slm/logs/ft-<name>.log 2>&1 &
set -u
cd ~/slm/ft
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
procs=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)
if [ "$procs" -gt 0 ] || [ "$used" -gt 2000 ]; then echo "GPU busy (${used} MiB, ${procs} processes) - not starting" >&2; exit 1; fi
export HF_HOME=/data/shared-cache/huggingface
PY=~/slm/.venv/bin/python
for group in "$@"; do
  set -- $group
  kind=$1; shift
  echo "=== $(date -u +%FT%TZ) $kind $*"
  case $kind in
    train) $PY finetune/train_lora.py --name "$1" || { echo "=== FAILED train"; exit 1; } ;;
    merge) $PY finetune/merge.py --name "$1" --ckpt "$2" || { echo "=== FAILED merge"; exit 1; } ;;
    gen)   tag=$1; model=$2; shift 2
           $PY finetune/gen.py --tag "$tag" --model "$model" --reqs "$@" || echo "=== FAILED gen $tag" ;;
    genp)  tag=$1; model=$2; p=$3; shift 3          # another prompt file: genp mp17 mp17 P0 runs/val_norag_v2
           $PY finetune/gen.py --tag "$tag" --model "$model" --prompt "$p" --reqs "$@" || echo "=== FAILED gen $tag $p" ;;
    embed) $PY finetune/embed_queries.py "$1" "$2" "$3" || { echo "=== FAILED embed"; exit 1; } ;;
    all)   name=$1; lr=${2:-1e-4}
           $PY finetune/train_lora.py --name "$name" --lr "$lr" || { echo "=== FAILED train"; exit 1; }
           e=0
           for ck in $(ls -d runs/ft/$name/checkpoint-* | sort -t- -k2 -n); do
             e=$((e+1)); ck=$(basename "$ck")
             $PY finetune/merge.py --name "$name" --ckpt "$ck" || { echo "=== FAILED merge $ck"; exit 1; }
             $PY finetune/gen.py --tag "${name}e$e" --model "runs/ft/$name/merged-$ck" --reqs runs/val_n4 \
               || echo "=== FAILED gen ${name}e$e"
           done ;;
    *) echo "unknown command $kind"; exit 1 ;;
  esac
done
echo "=== ALL DONE $(date -u +%FT%TZ)"
