# SLM-v2: small LLM for tropical disease diagnosis

**Goal:** a small model (Qwen3-1.7B) reads a masked case report, names the disease (closed list of 20 tropical diseases), and cites a source for every reasoning step.

**Where we are (2026-12-20):** all stages done, from data to the final test. On the 244 held-out test cases the fine-tuned Qwen3-1.7B (with RAG) reaches **64% top-1** (base 57%, p = 0.02), **0.53 macro-F1**, **1% format failures** (base 26%) and **61% citation recall** (base 38%). Reasoning checks show that its answer depends on its reasoning steps.

Visual walkthrough: [`docs/slm_v2_full_pipeline.html`](docs/slm_v2_full_pipeline.html) · slides: `slides/weekly_report.pdf` · log: [`CHANGELOG.md`](CHANGELOG.md) · all result tables: [`docs/EXPERIMENT_RUNBOOK.md`](docs/EXPERIMENT_RUNBOOK.md)

```
MultiCaRe case reports
  -> 1. label (1,177 patients, 20 diseases)      Main_Pipeline/
  -> 2. mask the answer (v4, delete-only)        rewrite/
  -> 3. lock split 783 / 150 / 244 by article    rewrite/split_final.csv
  -> 4. choose prompt (P2, cited reasoning)      exp1/, prompts/
  -> 5. freeze metrics                           rag/, exp1/score.py
  -> 6. RAG experiments -> N4                    rag/, exp2/
  -> 7. teacher traces (694 -> 603)              teacher/
  -> 8. LoRA fine-tune Qwen3-1.7B                finetune/
  -> 9. final test (once) + reasoning checks     finetune/, eval_reasoning/
```

Data rule: **validation (150)** is used for every decision, **train (783)** is the RAG library and the teacher's source, and **test (244)** is used once, at the end.

---

## 1. Data: collecting and labelling (`Main_Pipeline/`)

| Step | What |
|---|---|
| Regex search | UMLS word lists over MultiCaRe case reports → 2,298 candidates |
| Checklists | Clinical case definitions from WHO / EU for 26 diseases (`checklists_26.md`) |
| LLM judge | Gemini ticks each criterion with an exact quote. Code checks every quote and decides pass/fail. |
| Final filter | Human, single-patient reports, no duplicates, diseases with >20 patients |

Result: **1,177 patients, 20 diseases, 1,198 labels** (792 met the official criteria, 163 lab-proven, 243 diagnosis stated by the authors). Echinococcosis is about 25% of cases. Zika, Chagas, scabies and ascariasis are rare.

## 2. Masking the answer (`rewrite/`)

The model must not find the diagnosis in the text. Three versions were tried on the same cases:

| Version | Method | Problem / result |
|---|---|---|
| v1 | LLM rewrites the case | Indirect leaks in about 1 in 5 correct answers (euphemisms, "rule out…", target drugs) |
| v3 | Keep the text only up to the first leak | Too short: 9% empty, lost fair facts that came after the leak |
| **v4 (used)** | Per sentence: keep / delete part / delete whole, with a leak code (L1 name … L8 other patients). Delete-only: the LLM never adds words. | 1,088 of 1,177 usable (completeness ≥3/4). More accurate than v3, and its versions of the leakiest cases are harder, as they should be. |

The leak test: a clue that points to **one** of the 20 diseases is deleted. A clue that only narrows to a **group** (eosinophilia, liver cyst) is kept.

Prompt: `rewrite/SYSTEM_PROMPT_v4.txt`. Checker: `rewrite/check_rewrite_v4.py`. Unified file: `data/cases_final.jsonl` (built by `rewrite/build_cases_final.py`). The model sees only the `vignette` field.

## 3. Split (`rewrite/split_final.csv`, read-only)

| Split | Patients | Usable | Articles | Use |
|---|---|---|---|---|
| Train | 783 | 694 | 664 | RAG library, teacher traces, fine-tuning |
| Validation | 150 | 150 | 148 | Every design choice |
| Test | 244 | 244 | 226 | Once, at the end |

The split is by article, so no paper appears in two splits. Validation and test hold only usable cases with official or lab proof.

## 4. Prompt choice (`exp1/`, `prompts/`)

Four prompts were compared without RAG: **P0** direct answer, **P1** structured, **P2** structured with source tags, **P3** thinking. The tags do not hurt (P2 ≥ P1 in every run), so **P2 is the prompt for everything** (`prompts/v2/P2_structured.txt`).

P2 answer format:
```
Reasoning for the case:
R1. [CASE->S3: "two month history of shoulder pain"] ...
R7. [T1->K1: "Histopathology shows ..."] ...        (T# = retrieved patient: S#, I# captions, K# how confirmed)
Candidates:
C1. echinococcosis: explains R1-R6; [G1->S2: "..."] [OWN] ...   (G# = disease card, OWN = own knowledge)
C2. ...  C3. ...
Final diagnosis: echinococcosis   (must equal C1)
```

Models tried along the way: Qwen3.5-4B and Qwen2.5-3B (exp1, RAG v1), then Qwen3-1.7B, MedPsy-1.7B and Qwen2.5-3B (exp2). Qwen3-1.7B became the student.

## 5. Metrics (frozen since 2026-12-02)

Every stage (RAG, teacher, fine-tuned student, test) is scored with the same code: `rag/score_v2.py`, `rag/cite_check.py`, `rag/units.py`, `rag/score_extra.py` and `exp1/score.py`. Never edit these files. Their checksums are in [`docs/METRICS_FROZEN.md`](docs/METRICS_FROZEN.md).

| Group | Metrics |
|---|---|
| Generation | **Macro-F1 (main: all 20 diseases weigh the same)**, top-1 (= micro-F1), top-3 (gold in C1–C3), format failures |
| Retrieval (no LLM) | Hit@k, MRR@10, Precision@k |
| Citation recall (ALCE, Gao et al. 2023) | Share of cited R-lines whose claim is entailed by the line they cite. NLI model: DeBERTa-v3-large. Pooled over all replies. A citation to a line that does not exist counts as not supported. |

Citation recall comes from a separate script, `eval_reasoning/check_entailment.py` (it does not change the frozen files). It is computed for the base and fine-tuned Qwen3-1.7B on N4 (validation and test). The earlier Use-of-RAG metrics (real citations, citations from RAG, helps/harms, followed wrong context) are still in the runbook.

## 6. RAG experiments (`rag/`, `exp2/`)

**RAG v1** (`docs/RAG_V1.md`) used BM25 to retrieve 2 similar train patients. Each one is shown with its original text, its confirmed diagnosis and how that diagnosis was confirmed (K lines). It raised Qwen3.5-4B's macro-F1 from 0.36 to 0.54.

**exp2** (`docs/RAG_EXPERIMENT_PLAN.md`, procedure in `exp2/README.md`) was a pre-registered ablation on validation with 3 models. The setup is pinned by checksums, and the decision rule was fixed before any run: highest mean macro-F1 over the two 1.7B models, not lower on either, and a gain under 0.03 keeps the simpler setting. `exp2/choose.py` applies the rule and writes `runs/exp2/decisions.json`.

| Stage | Options | Chosen |
|---|---|---|
| Thinking mode | off / on | **on** (+0.16) |
| Retriever (no LLM) | BM25, BioClinical-ModernBERT (base and NeuML), Qwen3-Embedding-0.6B, hybrid RRF (BM25 weight 0.25 / 0.5 / 0.75) | **Hybrid, BM25 weight 0.25** (train MRR@10 0.63, val Hit@2 0.72) |
| Patients | k = 1, 2, 3, 5; 3 different diagnoses | **k = 2** |
| Patient block | full vs compact | **full** |
| Disease cards (`exp2/make_cards.py`, 20 cards from the checklists) | all 20; 3 by vote over the top 20 patients; 3 by similarity | **3 by vote** (the correct card is among the 3 in 83% of cases) |
| Final | patients only / cards only / both | **N4 = 2 patients + 3 cards** |

Macro-F1 on validation, mean of Qwen3-1.7B and MedPsy-1.7B:

| No RAG | Random patients (floor) | BM25, k=2 | Hybrid, k=2 | 3 cards | **N4** | True-disease patients (ceiling) |
|---|---|---|---|---|---|---|
| 0.27 | 0.22 | 0.41 | 0.44 | 0.39 | **0.50** | 0.75 |

Over 3 seeds, N4 gives Qwen3-1.7B 0.50 and MedPsy-1.7B 0.48. Full tables (diagnosis and use of RAG per run): runbook sections 4–11.

## 7. Teacher traces (`teacher/`, `prompts/teacher/P2_teacher.txt`)

Gemini Hydrogen High wrote one P2 reply for each of the 694 usable train cases. It got the same masked case and N4 context as the student, with no gold label and no web. The context was built leave-one-article-out. Its prompt is P2 plus 5 "teaching example" lines, which are removed for student training.

| Macro-F1 | Top-1 / Top-3 | Format failures |
|---|---|---|
| 0.84 | 87% / 95% | 0% |

8,656 of 8,675 quotes were found in the line they cite. Citation recall (NLI) was not run on the teacher.

Filter: 694 traces − 90 wrong − 1 leak (a case that referred to another case) = **603 training traces** (`runs/ft_data_v1/`).

## 8. Fine-tuning (`finetune/`, [`docs/FINETUNING_PLAN.md`](docs/FINETUNING_PLAN.md))

- Student: Qwen3-1.7B (revision `70d244cc…`) with thinking off.
- Input: the plain P2 prompt plus the N4 message, exactly as at validation and test. Target: the teacher's reply. Loss is on the reply only.
- LoRA: bf16, r 16, alpha 32, dropout 0.05, all linear layers. Batch 1 × 16 accumulation, max length 10,240 tokens, 3 epochs (38 steps each).
- Runs: `ft1` (lr 1e-4) and `ft2` (lr 2e-4), each scored per epoch on validation. **Chosen: ft2, epoch 3** (`runs/ft/ft2/checkpoint-114`, tag `ft2e3`).

Validation (N4, 150 cases):

| Model | Macro-F1 | Top-1 | Top-3 | Format failures | Citation recall | Median tokens |
|---|---|---|---|---|---|---|
| Base, thinking off | 0.47 | 54% | 75% | 29% | 25% | 1,382 |
| Base, thinking on | 0.51 | 59% | 76% | 26% | 17% | 1,615 |
| **Fine-tuned (ft2e3)** | 0.45 | 57% | 79% | **2%** | **42%** | **927** |

## 9. Final test (244 cases, run once; `finetune/build_test.py`, `finetune/gen.py`)

| Model | Macro-F1 | Top-1 | Top-3 | Format failures | Citation recall | Median tokens |
|---|---|---|---|---|---|---|
| Base, thinking off | 0.48 | 57% | 78% | 26% | 38% | 1,314 |
| Base, thinking on | 0.53 | 59% | 78% | 36% | 16% | 1,564 |
| **Fine-tuned (ft2e3)** | **0.53** | **64%** | **83%** | **1%** | **61%** | **936** |

The table below is an exact McNemar test on top-1. "Only A" and "Only B" count the cases that only one model got right.

| A vs B | Only A | Only B | p |
|---|---|---|---|
| Base off vs fine-tuned | 14 | 30 | **0.02** |
| Base on vs fine-tuned | 25 | 35 | 0.25 |
| Base off vs base on | 22 | 28 | 0.48 |

## 10. Is it really reasoning? (`eval_reasoning/`, test set)

Citation recall (section 9) tests whether each step follows from its quote. The other two checks test whether the answer depends on the steps.

| Check | Base, thinking off | Fine-tuned |
|---|---|---|
| Citation recall (NLI): supported / contradicted R-lines (n = 4,630 / 2,637) | 38.4% / 6.1% | **61.4% / 4.4%** |
| Step corruption (Lanham et al. 2023): R lines replaced with another disease's; kept the original answer / followed the new disease | 7.2% / 64.0% | **0.0% / 71.6%** |
| Early answering: top-1 with 0% / 50% / 100% of R lines, then full reply | 45 / 28 / 47 / 57% | 4* / 7* / 28 / 64% |

\* At 0% and 50% the fine-tuned model rarely writes a valid disease name, because it will not skip its trained format.

Scripts: `check_entailment.py` and `check_faithfulness.py`. Results are in `eval_reasoning/results/`.

## Open items

- Citation recall on validation (`eval_reasoning/results/entailment_summary_val.json`, used in section 8) comes from the uncommitted `--split val` version of `check_entailment.py`.
- Professor's feedback (2026-12-09):
  - Link each Use-of-RAG metric to a published metric (done for the README tables: they now use ALCE citation recall).
  - Justify or test the "3 to 10 reasoning lines" rule.
  - Add an arm fine-tuned on teacher traces made without RAG.
- Not done yet from the fine-tuning metrics plan: Q3 (does the student reason like the teacher, using an LLM judge) and Q4 (MedQA knowledge kept).

---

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
| `teacher/` | Teacher prompt builder, batch packaging, collection and scoring |
| `finetune/` | SFT data builder (`build_sft.py`), LoRA training (`train_lora.py`), merge (`merge.py`), test builder and generation |
| `eval_reasoning/` | NLI entailment and faithfulness checks, `results/` |
| `runs/` | Requests and model outputs, one folder per run and model (gitignored). `runs/ft/` = LoRA checkpoints. |
| `slides/` | Weekly report (LaTeX/PDF), figure scripts (`make_artifacts.py`), `pipeline_examples/`, `pipeline_atlas/` |
| `docs/` | Plans, results, metric definitions, interactive atlas |
| `legacy/` | Old pipeline, hidden from disk (`git sparse-checkout disable` to see it) |

## Docs

| Doc | What |
|---|---|
| `docs/EXPERIMENT_RUNBOOK.md` | **All validation results** (tables only). Section 11 = RAG decisions. |
| `docs/RAG_EXPERIMENT_PLAN.md` | RAG plan and the decision rule |
| `docs/RAG_V1.md` | First RAG version, and the patient library format |
| `docs/METRICS_FROZEN.md` | The frozen scorer files and their checksums |
| `docs/FINETUNING_METRICS.md` | Teacher and student evaluation questions (Q1–Q4) |
| `docs/FINETUNING_PLAN.md` | LoRA settings, training data, checkpoint choice |
| `docs/slm_v2_full_pipeline.html` | Self-contained interactive pipeline atlas |
| `docs/RAG_METRIC.md` | Outdated (old citation format, 26 diseases) |
| `docs/GIT_GUIDELINES.md` | Team git rules |

## Models and GPU

- Tags: `q17` Qwen3-1.7B (`q17t` = thinking on), `mp17`/`mp17t` MedPsy-1.7B, `q25` Qwen2.5-3B, `ft2e3` the fine-tuned student. Seeds: `_s1`, `_s2`.
- Run folder = request folder + `_<tag>`, e.g. `runs/val_n4_q17t`.
- GPU: blackwell (`~/slm/exp2`, no Slurm). `exp2/sync.sh` and `finetune/sync.sh` copy files there and back.

## Rules

- Never edit the frozen scorer files (`docs/METRICS_FROZEN.md`).
- Use the validation set for decisions. The test set is used once, at the end.
- On blackwell, check `nvidia-smi` first: the GPU is shared.
- Commit and push only when asked.
