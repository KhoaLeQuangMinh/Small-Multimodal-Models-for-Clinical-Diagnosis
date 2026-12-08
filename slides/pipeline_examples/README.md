# Pipeline Prompts, Inputs, and Outputs

Complete, un-truncated examples from every stage of the pipeline, using two consistent running cases:
- **Train case (`PMC3664867_02`, gold: `echinococcosis`)** — Data labeling, Masking, Teacher traces, and SFT training pair.
- **Validation case (`PMC12148331_01`, gold: `leptospirosis`)** — Prompt comparison, Case/RAG representation, Base vs. Fine-tuned outputs, and Citation verification.

## Folder Index

### `01_regex/`
- `keyword_list_echinococcosis.txt` — UMLS keyword list for echinococcosis (`verified_74_doid_keywords.csv`).
- `regex_output_PMC3664867_02.json` — Regex candidate record (`cohort.jsonl`).

### `02_checklist_labeling/`
- `checklists_26.md` — Full WHO/EU clinical case-definition checklists for all 26 target diseases.
- `llm_prompt_PMC3664867_02.txt` — Full checklist LLM prompt (instructions + echinococcosis checklist + numbered case).
- `llm_output_PMC3664867_02.json` — Raw LLM judge JSON response.
- `final_verified_label_PMC3664867_02.json` — Code-verified final label and evidence group (`final_labels.jsonl`).

### `03_masking/`
- `masking_system_prompt.txt` — Full masking system prompt (`rewrite/SYSTEM_PROMPT_v4.txt`).
- `masking_case_input_PMC3664867_02.txt` — Per-case masking input (`DIAGNOSES`, `MASK`, `SENTENCES`, `CAPTIONS`).
- `masking_llm_output_PMC3664867_02.json` — Raw masking JSON (`keep` / `delete_part` / `delete_whole` + leak codes L1–L8).
- `masking_before_after_PMC3664867_02.txt` — Original case text vs. final masked vignette.

### `04_prompts_and_representation/`
- `P0_direct.txt` — Direct-answer prompt.
- `P1_structured_notags.txt` — Structured reasoning prompt (no source tags).
- `P2_structured_cited.txt` — Structured + source-tag prompt (final prompt used everywhere).
- `case_representation_PMC12148331_01.txt` — Masked case block (`S#` / `I#`, no RAG).
- `rag_patient_entry_example.txt` — Example retrieved past patient `[T#]` (`S#` / `I#` / `K#`).
- `rag_disease_card_echinococcosis.txt` — Example retrieved disease card `[G#]`.
- `full_rag_input_PMC12148331_01.txt` — Complete final RAG user message (2 patients + 3 disease cards + masked case).

### `05_norag_and_rag_outputs/`
- `norag_P0_output_PMC12148331_01.txt` — Qwen3-1.7B no-RAG P0 output.
- `norag_P1_output_PMC12148331_01.txt` — Qwen3-1.7B no-RAG P1 output.
- `norag_P2_output_PMC12148331_01.txt` — Qwen3-1.7B no-RAG P2 output.
- `rag_base_off_output_PMC12148331_01.txt` — Base Qwen3-1.7B (thinking off) + final RAG output.
- `rag_base_on_output_PMC12148331_01.txt` — Base Qwen3-1.7B (thinking on) + final RAG output.

### `06_teacher/`
- `teacher_system_prompt.txt` — Full teacher prompt (`prompts/teacher/P2_teacher.txt`).
- `teacher_prompt_diff.txt` — Exact 5-line diff vs. the student P2 prompt.
- `teacher_input_PMC3664867_02.txt` — Full teacher input message (RAG context + masked case).
- `teacher_output_PMC3664867_02.txt` — Full teacher reasoning trace (Claude).

### `07_finetuning/`
- `sft_training_example_PMC3664867_02.json` — Exact SFT training pair (`prompt` + `completion`) fed to LoRA training.
- `finetuned_output_PMC12148331_01.txt` — Fine-tuned Qwen3-1.7B + final RAG output on the same validation case (`PMC12148331_01`).

### `08_evaluation_examples/`
- `citation_check_PMC12148331_01.json` — Exact line-by-line citation checker output (`cite_check.py`) on the fine-tuned reply.
