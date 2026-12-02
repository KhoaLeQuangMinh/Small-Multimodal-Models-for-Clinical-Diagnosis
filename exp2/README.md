# exp2: RAG experiments (docs/RAG_EXPERIMENT_PLAN.md)

Local = this repo (CPU). Blackwell = `~/slm/exp2` (GPU). Every decision is written by `choose.py` to `runs/exp2/decisions.json`.

0. Prepare (local): `python exp2/make_cards.py`, `python exp2/retrieval.py prepare`, then **`python exp2/pin_setup.py`** (from now on every local step refuses to run if a pinned input changed).
1. Models + embeddings (blackwell): `bash exp2/sync.sh up`; on blackwell `HF_HOME=/data/shared-cache/huggingface ~/slm/.venv/bin/python exp2/fetch.py`, then `nohup bash exp2/remote.sh "embed bioclinical" "embed neuml" "embed qwen3emb" > ~/slm/logs/exp2-embed.log 2>&1 &`; back: `bash exp2/sync.sh down`.
2. Retrieval R1–R6 (local): `python exp2/retrieval.py rank` → R*, card matcher.
3. Mode M1–M4: `remote.sh "gen q17 runs/val_norag_v2" "gen q17t runs/val_norag_v2" "gen mp17 runs/val_norag_v2" "gen mp17t runs/val_norag_v2"` → sync down → `python exp2/choose.py mode`.
4. Batch A: `python exp2/build.py L1 L2 L3 K1 K3 K5 D3 N1 N2 N3` → sync up → run them for the two 1.7B tags (+ `runs/val_rag_v2`) and q25 → sync down → `choose.py patients`, `choose.py cards`.
5. `build.py W1` → run → `choose.py block`; only if W1 won: `build.py W2 W3` → run → `choose.py block` again.
6. `build.py N4` → run → `choose.py final`; seeds V1/V2 (tags `q17t_s1`, `q17t_s2`, `mp17t_s1`, `mp17t_s2` on `runs/val_norag_v2` and the final folder) only if thinking is on.
7. `python exp2/fill_runbook.py` after each stage; `--final` at the end.

Safety: crashed GPU runs resume (`run_gen.py` skips complete folders); every score and decision first checks that the outputs are complete and exactly what the run manifest recorded from the local request file; `sync.sh down` never overwrites; simulated outputs (`--simulate`, sandbox tests only) are refused everywhere.
Checks: `python exp2/build.py --check` (new builder = existing no-RAG and B1 folders, byte for byte); `python exp2/run_gen.py --tag <tag> --reqs <folders> --dry-run`.
