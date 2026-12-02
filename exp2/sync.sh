#!/bin/bash
# Copy code and inputs to blackwell, or results back.
#   bash exp2/sync.sh up runs/val_l1 runs/val_l2 ...    # exp2 code + the request folders (+ embed inputs if present)
#   bash exp2/sync.sh down runs/val_l1_q17 ...          # output folders (and runs/exp2/emb, the run log) back
# "down" never overwrites: a folder already here must be byte-identical to blackwell's, otherwise it stops.
set -eu
cd "$(dirname "$0")/.."
R=blackwell:slm/exp2
mode=$1; shift
if [ "$mode" = up ]; then
  ssh blackwell 'mkdir -p ~/slm/exp2/runs/exp2 ~/slm/logs'
  rsync -aR exp2/common.py exp2/embed.py exp2/run_gen.py exp2/fetch.py exp2/remote.sh "$R/"
  [ -f runs/exp2/embed_inputs.jsonl ] && rsync -aR runs/exp2/embed_inputs.jsonl "$R/"
  for d in "$@"; do rsync -aR "$d/requests_P2.jsonl" "$R/"; done
else
  for d in "$@"; do
    f=outputs/outputs_P2.jsonl
    if [ -f "$d/$f" ]; then
      here=$(shasum -a 256 "$d/$f" | cut -c1-64)
      there=$(ssh blackwell "sha256sum ~/slm/exp2/$d/$f" | cut -c1-64)
      [ "$here" = "$there" ] || { echo "STOP: $d differs between here and blackwell (redone after download?)" >&2; exit 1; }
    fi
    rsync -a --ignore-existing "$R/$d/" "$d/"
  done
  rsync -a --ignore-existing "$R/runs/exp2/emb/" runs/exp2/emb/ 2>/dev/null || true
  rsync -a "$R/runs/exp2/run_log.jsonl" runs/exp2/run_log_blackwell.jsonl 2>/dev/null || true
fi
