# Post-RAG Weekly Report (Overleaf-Ready Folder)

Concise 5-slide Beamer deck focused on **Stages 6 to 9** (after Hybrid RAG N4): Blind Teacher Distillation + LoRA Fine-Tuning, Held-Out Test (`244` cases), and Causal Reasoning Verification.

## Folder Structure

- `main.tex` — Root Beamer file (compatible with both Overleaf default `pdfLaTeX` and `XeLaTeX` / `tectonic`).
- `sections/` — 4 concise slide files (`sec0_overview.tex`, `sec1_teacher_sft.tex`, `sec2_test.tex`, `sec3_reasoning.tex`).
- `figures/` — Updated high-DPI PNG pipeline diagrams exported cleanly from the `exp/rag-v2` atlas (`fig_overview_d0.png`, `fig_stages6_7_teacher_lora.png`, `fig_stages8_9_test_faithfulness.png`, `fig_mini_corrupt.png`).

## Upload to Overleaf

1. Zip `overleaf_post_rag_report/`.
2. In Overleaf, click **New Project -> Upload Project** and select the `.zip`.
3. Click **Recompile**.

## Compile Locally

```bash
tectonic main.tex
```
