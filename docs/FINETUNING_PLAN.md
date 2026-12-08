# Fine-tuning Plan (v1)

Fixed before training. Metrics: [FINETUNING_METRICS.md](FINETUNING_METRICS.md). Code: `finetune/`.

## What

- **Student:** Qwen3-1.7B (`70d244cc…`, same revision as exp2), thinking off.
- **Method:** supervised fine-tuning (SFT) with LoRA, bf16 base. No QLoRA: the model is only 3.4 GB in bf16, so 4-bit loading would add noise and slowness for no gain.
- **Data:** `runs/ft_data_v1/` from `finetune/build_sft.py`.
  - 603 correct teacher traces. Excluded: 90 wrong traces and PMC5522694_01 (leak).
- **Example:**
  - Input = plain P2 system + the same N4 message (exactly what the student sees at validation and test).
  - Target = teacher reply + `<|im_end|>`.
  - Loss on the reply only.
- **Length:** 3.7k–9.4k tokens per example; max length 10,240. No truncation, no packing.

## Settings (`CFG` in `finetune/train_lora.py`)

| Setting | Value |
|---|---|
| LoRA | r 16, alpha 32, dropout 0.05, all linear layers (q k v o gate up down) |
| Learning rate | 1e-4, cosine, warmup 5% |
| Batch | 1 × 16 gradient accumulation = 16 examples per step |
| Epochs | 3 (38 steps each, 114 total); adapter saved after every epoch |
| Other | grad clip 1.0, no weight decay, gradient checkpointing, seed 0 |

## Steps (blackwell, check `nvidia-smi` first)

1. `bash finetune/sync.sh up runs/val_n4 runs/val_norag_v2`
2. Smoke test: `train_lora.py --name smoke --max-steps 2`. It only checks memory and the pipeline.
3. Full run: `bash finetune/remote.sh "all ft1"`.
   - Trains, merges each epoch, and generates validation with RAG only (`val_n4`).
   - Tags `ft1e1`, `ft1e2`, `ft1e3`.
4. `bash finetune/sync.sh down ft1 runs/val_n4_ft1e1 …`, then score with the frozen scripts.

## Choosing the checkpoint (validation only)

- Score each epoch on `val_n4` (150 cases) with `rag/score_v2.py`.
- Pick the highest macro-F1. Any epoch within 0.01 of the best → take the earliest.
- **Reference (base, same setting):**
  - Qwen3-1.7B thinking off: macro-F1 0.47, top-1 0.54, format failures 29%.
  - Thinking on: 0.51.
- Same metrics as the teacher: generation, use of RAG (`rag/score_v2.py`, `rag/score_extra.py`), [OWN] share and followed a wrong context (`teacher/score_teacher.py`).
- No no-RAG run: answer unchanged / RAG helps / RAG harms stay blank, as for the teacher.

## Final test (once, at the end)

- **Build test requests:** N4 and no-RAG, with the same code as validation (`--part test`, not built yet).
- **Run:** base and the chosen checkpoint, with `finetune/gen.py`.
- **Score:** Q2 tables as validation.
- **Q3:** teacher traces on test + LLM judge. Later.
- **Q4:** MedQA. Later.

## Not in v1 (options for later)

- Full fine-tuning.
- More seeds.
- Upweighting rare diseases (typhoid, ascariasis, Zika).
- Rejection sampling: student answers, keep its correct traces with real citations, train again.
- DPO (correct vs wrong reply pairs).
- RL (GRPO) with a reward for correct + real citations + format.
