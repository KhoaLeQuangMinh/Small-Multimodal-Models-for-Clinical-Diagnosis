# SLM-v2: small LLM for tropical disease diagnosis

Goal: a small model (Qwen3-1.7B) reads a masked case report and names the disease (20 tropical diseases), with every reasoning step citing its source.

Status (2026-12-11): end-to-end Stages 1 to 9 complete (data curation, v4 masking, Hybrid RRF RAG N4, blind Gemini Hydrogen High teacher distillation 694 -> 603 traces, bf16 LoRA SFT on Qwen3-1.7B, held-out Test on 244 cases: 64% Top-1 vs 57% Base off p=0.02, 0.53 Macro-F1, 99% real citations, 61.4% NLI support, 0.0% old-answer clinging under step corruption). Interactive visual walkthrough: [`docs/slm_v2_full_pipeline.html`](docs/slm_v2_full_pipeline.html); release log: [`CHANGELOG.md`](CHANGELOG.md).

## Pipeline

1. **Main_Pipeline/**: builds the dataset from MultiCaRe: picks the cohort, labels each patient's disease with checklists (`llm_check/`).
2. **rewrite/**: masks each case so the diagnosis is not given away (v4 masking), and fixes the train / val / test split (`split_final.csv`).
3. **data/cases_final.jsonl**: one record per patient (1,177: 783 train, 150 val, 244 test). The model only sees `vignette`.
4. **exp1/**: Experiment 1, the prompt comparison without RAG. P2 won (`prompts/v2/P2_structured.txt`).
5. **rag/**: RAG v1: BM25 retrieves 2 similar train patients (`docs/RAG_V1.md`), and the scorers.
6. **exp2/**: Experiment 2, the RAG experiments. Final setting **N4**: 2 patients from a hybrid retriever + 3 disease cards (`exp2/README.md`).
7. **teacher/**: generates blind `Gemini Hydrogen High` reasoning traces (`P2_teacher.txt`) across 694 usable train cases with LOO RAG and filters `694 -> 603` verified traces (`0.84` F1, `87%` Top-1, `100%` real citations).
8. **finetune/**: converts the `603` traces to standard `P2` ChatML pairs, runs bf16 LoRA (`r=16`, `lr=2e-4`, `epoch 3`), merges weights, and runs held-out Test evaluation (`244` cases).
9. **eval_reasoning/**: verifies genuine reasoning on Test via DeBERTa-v3 NLI claim-to-quote entailment (`check_entailment.py`) and early-answering truncation / donor step corruption (`check_faithfulness.py`).
10. **slides/ & docs/slm_v2_full_pipeline.html**: Beamer weekly report (`slides/weekly_report.pdf`), end-to-end patient trace examples (`slides/pipeline_examples/`), and the self-contained interactive HTML atlas (`docs/slm_v2_full_pipeline.html`, built by `slides/pipeline_atlas/`).

## Folders

| Path | What |
|---|---|
| `Main_Pipeline/` | Dataset creation. Gitignored: only on this Mac. |
| `rewrite/` | Masking prompts and checkers (v4 is the one used; older versions kept), split files |
| `data/` | `cases_final.jsonl`, `rag_library_v1.jsonl` (783 train patients), `disease_cards_v1.jsonl`. Big files gitignored. |
| `prompts/` | `v2/` = prompts in use (`P2_structured.txt`). `teacher/` = `P2_teacher.txt`. `test/` = Experiment 1 versions. |
| `exp1/` | Experiment 1 code. `score.py` is a frozen metric. |
| `rag/` | RAG v1 code and the frozen scorers (`score_v2.py`, `cite_check.py`, `units.py`, `score_extra.py`). `score_rag.py` is old. |
| `exp2/` | RAG experiment pipeline: build, retrieve, generate on the GPU, score, choose. |
| `teacher/` | Blind teacher prompt builder, batch packaging, collection, and scoring (`694 -> 603` kept). |
| `finetune/` | SFT dataset builder (`build_sft.py`), bf16 LoRA training (`train_lora.py`), weight merge (`merge.py`), and Test builder/runner. |
| `eval_reasoning/` | ReCEval-style NLI check (`check_entailment.py`), truncation + step-corruption checks (`check_faithfulness.py`), and `results/`. |
| `runs/` | Model outputs, one folder per run and model (gitignored). `runs/exp2/decisions.json` = what each stage chose. |
| `slides/` | Weekly report LaTeX/PDF (`weekly_report.pdf`), reproducible figure scripts (`make_artifacts.py`), `pipeline_examples/`, and `pipeline_atlas/`. |
| `docs/` | Plans, results, metric definitions (below), and the self-contained interactive atlas (`docs/slm_v2_full_pipeline.html`). |
| `legacy/` | Old pipeline, hidden from disk (`git sparse-checkout disable` to see it). |

## Docs

| Doc | What |
|---|---|
| `CHANGELOG.md` | Branch changelog tracking `exp/rag-v2` milestones and the interactive pipeline atlas additions |
| `docs/slm_v2_full_pipeline.html` | Self-contained interactive HTML pipeline atlas (Presenting Mode + Understanding Mode, 85 embedded files including `weekly_report.pdf`, 32 Step Inspectors, 35-term Glossary). |
| `EXPERIMENT_RUNBOOK.md` | **All results** (tables only). Section 11 = RAG decisions. |
| `RAG_EXPERIMENT_PLAN.md` | RAG plan and the decision rule |
| `RAG_V1.md` | First RAG version, and the patient library format |
| `METRICS_FROZEN.md` | The frozen scorer files and their checksums |
| `FINETUNING_METRICS.md` | Fine-tuning and teacher reasoning evaluation metrics |
| `FINETUNING_PLAN.md` | LoRA SFT hyperparameters, assistant masking, and epoch selection protocol |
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
