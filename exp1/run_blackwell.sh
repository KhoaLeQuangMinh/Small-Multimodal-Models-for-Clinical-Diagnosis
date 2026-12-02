#!/bin/bash
# Run run_vllm.py on the shared blackwell server (no Slurm there).
# Refuses to start if another process is using the GPU, then runs in the background with a log file.
#
#   ssh blackwell
#   cd ~/slm/<run_dir> && bash run_blackwell.sh Qwen/Qwen3.5-4B inputs outputs_q35 P0 P1 P2 P3
#
# Watch:  tail -f ~/slm/logs/<run_dir>-<model>.log      Stop:  kill <pid printed below>
set -euo pipefail
MODEL_NAME="$1"; REQ_DIR="$2"; OUT_DIR="$3"; shift 3

used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
procs=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)
if [ "$procs" -gt 0 ] || [ "$used" -gt 2000 ]; then
    echo "GPU is busy (${used} MiB used, ${procs} processes) - not starting. Check nvidia-smi." >&2
    exit 1
fi

export HF_HOME=/data/shared-cache/huggingface
export MODEL="$MODEL_NAME"
run=$(basename "$PWD")
log=~/slm/logs/${run}-$(basename "$MODEL_NAME").log
mkdir -p ~/slm/logs
nohup ~/slm/.venv/bin/python run_vllm.py "$REQ_DIR" "$OUT_DIR" "$@" > "$log" 2>&1 &
echo "started pid $! | model $MODEL_NAME | prompts $* | log $log"
