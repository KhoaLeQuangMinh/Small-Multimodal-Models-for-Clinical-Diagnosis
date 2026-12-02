# RAG v1: similar past patients (simplest version)

Goal: does showing the model 2 similar past patients, with how their diagnosis was made, improve diagnosis over no RAG?

## Design
- **Query:** the validation patient's masked v4 vignette (+ kept captions), from `data/cases_final.jsonl`.
- **Library:** all 783 train patients (`data/rag_library_v1.jsonl`, built by `rag/build_library.py`; checksums in `data/rag_library_v1.manifest.json`). Validation and test patients are never in the library.
- **Retriever:** BM25 over each library patient's masked vignette (original text for the 89 without a usable vignette). A query never retrieves its own article.
- **Context:** the top 2 patients as `[T1]`, `[T2]`, each shown as:
  ```
  [T1] Past patient, confirmed diagnosis: <gold>
  Case text:
  S1: ...  (ORIGINAL report, numbered; labeller's split with "(Fig." pieces joined back; never altered)
  I1: ...  (only captions cited below)
  How the diagnosis was confirmed (case definition criteria met):
  K1: <criterion text copied by code from Main_Pipeline/checklists_26.md> (laboratory proof) [S8]
  K2: ...                    (no lab proof: extra line saying so; no quoted criterion: "Diagnosis stated by the authors [S#]")
  Findings that supported the diagnosis:
  K3: <rewriter's diagnostic_reasoning summary> [S3]
  ```
  No truncation (median ~700 tokens per patient, max ~2,200). K lines and the joined split were added for the v2
  citation format (`prompts/v2/README.md`); the first RAG run used the block without them.
- **Prompts:** P0, P1, P2 from `prompts/test/` (P2 is the main one), identical to the no-RAG run except the `Retrieved context` block. No thinking.
- **Models:** Qwen3.5-4B and Qwen2.5-3B-Instruct; greedy; no output limit (`max_tokens=None`, context 32,768).
- **Requests:** `python rag/build_rag_requests.py --part val --out val_rag_v1 --k 2` -> `runs/val_rag_v1/` (+ `retrieval.jsonl`).

## Retrieval check (validation, before any LLM run)
Hit@1 0.55 · Hit@2 0.67 · Hit@5 0.78 · Hit@10 0.87 · MRR@10 0.65. "Copy T1's diagnosis" = 0.55 top-1.

## What we report (vs the no-RAG run on the same 150 cases)
- Accuracy: macro-F1, top-1, top-3, format failures; the copy-T1 baseline.
- Retrieval: Hit@k, MRR, patient match@2 (RAG_METRIC.md Q2).
- Use of context: answer equals T1's diagnosis (copy rate); help (wrong -> right) and harm (right -> wrong) vs no RAG; citations real ([T#] in the context, quotes in the case) (RAG_METRIC.md Q3).

## Later
k = 3-5, dense retrieval, masked-vignette payload, textbook notes [G#].
