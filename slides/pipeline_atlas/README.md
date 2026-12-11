# Interactive Pipeline Atlas (`slides/pipeline_atlas/`)

Builds [`../../docs/slm_v2_full_pipeline.html`](../../docs/slm_v2_full_pipeline.html), a single-file, offline-ready HTML explorer covering the entire SLM-v2 pipeline (Stages 1 to 9).

## Contents

- `build_pipeline_html.py`: Assembles the overview diagram (`d0`), 4 clickable stage detail diagrams (`d1`–`d4`), interactive code/prompt/PDF zoom viewer, searchable 35-term Glossary, Presenting/Understanding Mode switcher, and all `85` embedded project files (including base64-embedded `slides/weekly_report.pdf`).
- `node_details.py`: Holds structured Step Inspector entries (problem statement, why the step is needed, how it helps, mini SVG visuals, verified result tables, and code/prompt snippets) for all `32` clickable detail-diagram nodes.

## Usage

Open `docs/slm_v2_full_pipeline.html` directly in any modern browser (standalone, no server needed).

To regenerate `docs/slm_v2_full_pipeline.html` after editing pipeline code, slides, prompts, or node descriptions:

```bash
python3 slides/pipeline_atlas/build_pipeline_html.py
```
