# SLM-v2: small LLM for tropical disease diagnosis

Goal: a small model (Qwen3-1.7B) reads a masked case report and names the disease (20 tropical diseases), with every reasoning step citing its source.

Status (2026-12-06): data done, prompt chosen (P2), RAG chosen (N4). Next: fine-tuning metrics (`docs/FINETUNING_METRICS.md`), then fine-tuning.

## Pipeline

1. **Main_Pipeline/**: builds the dataset from MultiCaRe: picks the cohort, labels each patient's disease with checklists (`llm_check/`).
2. **rewrite/**: masks each case so the diagnosis is not given away (v4 masking), and fixes the train / val / test split (`split_final.csv`).
3. **data/cases_final.jsonl**: one record per patient (1,177: 783 train, 150 val, 244 test). The model only sees `vignette`.
4. **exp1/**: Experiment 1, the prompt comparison without RAG. P2 won (`prompts/v2/P2_structured.txt`).
5. **rag/**: RAG v1: BM25 retrieves 2 similar train patients (`docs/RAG_V1.md`), and the scorers.
6. **exp2/**: Experiment 2, the RAG experiments. Final setting **N4**: 2 patients from a hybrid retriever + 3 disease cards (`exp2/README.md`).

## Folders

| Path | What |
|---|---|
| `Main_Pipeline/` | Dataset creation. Gitignored: only on this Mac. |
| `rewrite/` | Masking prompts and checkers (v4 is the one used; older versions kept), split files |
| `data/` | `cases_final.jsonl`, `rag_library_v1.jsonl` (783 train patients), `disease_cards_v1.jsonl`. Big files gitignored. |
| `prompts/` | `v2/` = prompts in use (P2). `test/` = Experiment 1 versions. |
| `exp1/` | Experiment 1 code. `score.py` is a frozen metric. |
| `rag/` | RAG v1 code and the frozen scorers (`score_v2.py`, `cite_check.py`, `units.py`, `score_extra.py`). `score_rag.py` is old. |
| `exp2/` | RAG experiment pipeline: build, retrieve, generate on the GPU, score, choose. |
| `runs/` | Model outputs, one folder per run and model (gitignored). `runs/exp2/decisions.json` = what each stage chose. |
| `docs/` | Plans, results and metric definitions (below). |
| `legacy/` | Old pipeline, hidden from disk (`git sparse-checkout disable` to see it). |

## Docs

| Doc | What |
|---|---|
| `EXPERIMENT_RUNBOOK.md` | **All results** (tables only). Section 11 = RAG decisions. |
| `RAG_EXPERIMENT_PLAN.md` | RAG plan and the decision rule |
| `RAG_V1.md` | First RAG version, and the patient library format |
| `METRICS_FROZEN.md` | The frozen scorer files and their checksums |
| `FINETUNING_METRICS.md` | Fine-tuning metrics, **being written now** |
| `RAG_METRIC.md` | Outdated (old citation format, 26 diseases) |
| `GIT_GUIDELINES.md` | Team git rules |

## Answer format (P2)

The model writes: `Reasoning for the case:` R1…R10, each step citing a source, then `Candidates:` C1–C3, then `Final diagnosis: <disease>`. Citations: `[CASE->S#: "quote"]`, `[T1->S#/K#/I#: "quote"]` (retrieved patient), `[G1->S#: "quote"]` (disease card), `[OWN]` (own knowledge). Macro-F1 uses the final diagnosis only.

## Models and GPU

- Qwen3-1.7B (`q17`, thinking on = `q17t`), MedPsy-1.7B (`mp17t`), Qwen2.5-3B (`q25`). Seeds: `_s1`, `_s2`.
- Run folder = request folder + `_<tag>`, e.g. `runs/val_n4_q17t`.
- GPU: blackwell (`~/slm/exp2`, no Slurm). `exp2/sync.sh up|down` copies files there and back.

## Rules

- Never edit the frozen scorer files (`docs/METRICS_FROZEN.md`).
- Use the validation set only. The test set is used once, at the end.
- On blackwell, check `nvidia-smi` first: the GPU is shared.
- Commit and push only when asked.
