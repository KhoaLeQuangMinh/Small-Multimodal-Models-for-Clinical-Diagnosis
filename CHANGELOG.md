# Changelog (`exp/rag-v2`)

All notable updates to the SLM-v2 pipeline on branch `exp/rag-v2` are documented here. (Historical legacy changelog entries live in `legacy/CHANGELOG.md`.)

---

## [Unreleased] - 2026-12-15

- **2026-12-15 22:40:00 +07:00** | `[docs]` `(slides)` Added concise 5-slide Overleaf-ready Post-RAG weekly report deck in `slides/overleaf_post_rag_report/` (`main.tex`, `sections/`, exported diagram `figures/*.png`, and compiled `main.pdf`), covering Stages 6–9 (Teacher Distillation `694 -> 603`, LoRA SFT & Val, 244-case Test + McNemar `p=0.02`, and NLI / Truncation / Step Corruption checks).

## Earlier Entries - 2026-12-11

- **2026-12-11 08:18:00 +07:00** | `[refactor]` `(docs)` Moved `slm_v2_full_pipeline.html` into `docs/slm_v2_full_pipeline.html` and updated `slides/pipeline_atlas/build_pipeline_html.py`, `slides/pipeline_atlas/README.md`, and `README.md`.
- **2026-12-11 08:16:00 +07:00** | `[docs]` `(changelog)` Added root `CHANGELOG.md`, updated root `README.md` with Stages 7-9 (`teacher/`, `finetune/`, `eval_reasoning/`, `slides/`, `docs/slm_v2_full_pipeline.html`), and added `slides/pipeline_atlas/README.md` documenting how to open or regenerate the self-contained HTML atlas.
- **2026-12-11 08:14:00 +07:00** | `[docs]` `(pipeline_atlas)` Added self-contained interactive HTML pipeline atlas (`slm_v2_full_pipeline.html`) and reproducible builder scripts (`slides/pipeline_atlas/build_pipeline_html.py`, `slides/pipeline_atlas/node_details.py`) featuring Presenting Mode (default) and Understanding Mode, overview diagram (`d0`), 4 clickable detail diagrams (`d1`–`d4`), 32 Step Inspector modals with 17 mini visuals and 13 result tables, a searchable 35-term Glossary, smooth SVG/code pan-and-zoom, and 85 embedded files including base64-embedded `slides/weekly_report.pdf` (`ad9b31a`).

---

## Previous Milestones on `exp/rag-v2`

- **2026-12-08** | `[feat]` `(teacher, finetune, eval_reasoning, slides)` Generated blind Gemini Hydrogen High teacher traces (`694 -> 603` kept), trained bf16 LoRA `Qwen3-1.7B` (`r=16`, `lr=2e-4`, `epoch 3`), evaluated on 244 held-out Test cases (`64%` Top-1 vs `57%` Base off `p=0.02`, `0.53` Macro-F1, `99%` real citations), verified faithfulness (`61.4%` DeBERTa-v3 NLI support, `0.0%` kept original on donor corruption), and added Beamer report `slides/weekly_report.pdf` + `slides/pipeline_examples/` (`07b4cb0`).
- **2026-12-03** | `[feat]` `(exp2)` Implemented `exp2/` RAG ablation suite combining BM25 (`0.25`) + Qwen3-Embedding (`0.75`) via Hybrid RRF with Top-2 patients and Top-20 card voting (`N4`, lifting mean 1.7B Val Macro-F1 `0.27 -> 0.50`) (`a9ab28c`).
- **2026-12-02** | `[feat]` `(rag, prompts)` Added RAG v1 (`BM25`), frozen `P2_structured.txt` citation contract (`[CASE->S#]`, `[T#->S#/I#/K#]`, `[G#->S#]`, `[OWN]`), and frozen scorers (`rag/score_v2.py`, `rag/cite_check.py`, `rag/score_extra.py`) (`1b883d2`).
- **2026-12-02** | `[data]` `(rewrite)` Implemented v4 delete-only masking (`SYSTEM_PROMPT_v4.txt`, `1,088` usable vignettes), article-locked stratified split (`split_final.csv`: `783` train / `150` val / `244` test), and canonical `S#`/`I#` formatting (`build_cases_final.py`) (`6ad8000`).
