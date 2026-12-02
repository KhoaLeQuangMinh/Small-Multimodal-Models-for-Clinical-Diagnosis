#!/bin/bash
#SBATCH --job-name=khoalq-exp1
#SBATCH --partition=gpu
#SBATCH --account=lab
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=/data/khoalq/slm/slurm_logs/%x-%j.out
# Submit from /data/khoalq/slm/exp1:  sbatch run.sbatch
export HF_HOME=/data/khoalq/hf_cache
export C_INCLUDE_PATH=/data/khoalq/uv_python/cpython-3.12.13-linux-x86_64-gnu/include/python3.12
cd /data/khoalq/slm/exp1
/data/khoalq/slm/.venv/bin/python run_vllm.py inputs outputs P0 P1 P2 P3
