# RAG experiment plan

Goal: choose the RAG setup that gives the best diagnosis (macro-F1) on the validation set. The test set is used once, at the end.

## Fixed for every LLM run
- Cases: the 150 validation cases. Library: the 783 train patients (`data/rag_library_v1.jsonl`, as it is). A case never retrieves its own article.
- Prompt: P2 (`prompts/v2/P2_structured.txt`), unchanged so the existing runs stay valid. P0/P1 are not run for the new models.
- Models: Qwen3-1.7B (`q17`), MedPsy-1.7B (`mp17`), Qwen2.5-3B-Instruct (`q25`).
- Decoding: `q25` greedy, no thinking. `q17` and `mp17`: one mode for both, chosen in M1–M4, then fixed. Thinking off = greedy. Thinking on = temperature 0.6, top-p 0.95, top-k 20, seed 0. The scorer ignores everything before `</think>`.
- vLLM, bf16, context 32,768, no output limit. Blackwell, after the GPU-free check.
- MedPsy-1.7B runs with Qwen3-1.7B's chat template (its own adds one line, "You are MedPsy, …"), so both 1.7B models get byte-identical prompts.
- Patient block "full": the past patient's original case (S#), the image captions its K lines cite (I#), and its K lines (how confirmed + findings).
- Context order: T1…Tk by retrieval rank, then cards G1…Gn.
- Scoring: frozen metrics (`docs/METRICS_FROZEN.md`). Results go in `docs/EXPERIMENT_RUNBOOK.md`.
- Setup pinned before the first run (`exp2/SETUP.sha256.json`: data, prompt, library, cards, reused runs, code); every step refuses to run if any of it changed. Procedure: `exp2/README.md`.
- Folders: see the run list. Output folder = request folder + `_<model tag>` (what `rag/score_v2.py` reads).

## Preparation (no LLM)

| ID | Step | Detail | Output |
|---|---|---|---|
| A1 | Disease cards | 20 cards built by code (`exp2/make_cards.py`) from `checklists_26.md` (item wording, as in the K lines; recorded-only items left out) + the lab-proof item list + `lookalike_map.csv`. Lines: supports the diagnosis / confirms it (laboratory proof) / look-alikes. | `data/disease_cards_v1.jsonl` + sha256 |
| A2 | Embeddings | Pin each embedder's exact version. Embed the 783 train cases, 150 validation cases and 20 cards once per embedder. Save the vectors + sha256. | `data/emb_<embedder>.npy` |
| A3 | Models | Download Qwen3-1.7B and MedPsy-1.7B to the shared cache on blackwell. | – |
| A4 | Requests | Build one request folder per LLM run below (same builder; only the context block differs). | `runs/val_<ID>/` |

## Stage 1: retrieval (no LLM)
Queries: the 694 usable train patients, leave-one-article-out (used to choose), and validation (150; reported). Queries are always masked cases.
Measured: Hit@1/2/3/5/10, MRR@10, Precision@1/2.

| ID | Retriever | Setting |
|---|---|---|
| R1 | BM25 | k1 1.2, b 0.75, current tokenizer. Library side = masked case + kept captions (original text for the 89 without a usable masked case). Query = masked case + kept captions. |
| R2 | BioClinical-ModernBERT-base | Mean of last-layer token vectors, up to 8,192 tokens, L2-normalised, cosine. Same texts as R1. |
| R2b | BioClinical-ModernBERT embeddings (NeuML) | The same model fine-tuned for similarity on PubMed title–abstract pairs (`NeuML/bioclinical-modernbert-base-embeddings`). Mean pooling, up to 8,192 tokens, cosine. Same texts as R1. |
| R3 | Qwen3-Embedding-0.6B | Last-token vector, up to 8,192 tokens, cosine. Query prefixed with `Instruct: Given a patient case, retrieve past patients with the same diagnosis\nQuery:` (model-card format); library side without prefix. |
| R4a / R4b / R4c | Hybrid, weighted RRF | BM25 + the best of R2/R2b/R3 (train MRR@10). Score = w / (60 + BM25 rank) + (1 − w) / (60 + embedding rank), with w = 0.25 / 0.5 / 0.75. |
| R5 | Plain vs diverse top 3 | With R*: Hit@3 and the number of different diseases among the 3. |
| R6 | Card choice | b: diseases of R*'s top 20 patients, each patient weighted 1/rank, top 3 diseases. c: the case matched directly against the 20 card texts, top 3, with each of BM25, BioClinical-ModernBERT, its NeuML version and Qwen3-Embedding (query prefix `Given a patient case, retrieve the description of the disease the patient most likely has`). Measured: correct disease's card among the 3. The best c matcher is used in N3. |

R* = the highest train MRR@10. If a simpler retriever is within 0.01, take the simpler one (BM25 < one embedder < hybrid).

## Stages 2–8: LLM runs
One run per listed model. k = number of past patients shown.

| ID | Stage | Models | Retriever | Patients shown | Patient block | Cards | Compared with | Question |
|---|---|---|---|---|---|---|---|---|
| M1 | 2 Mode | q17 | – | none | – | – | M2 | Qwen3-1.7B, thinking off |
| M2 | 2 Mode | q17 | – | none | – | – | M1 | Qwen3-1.7B, thinking on |
| M3 | 2 Mode | mp17 | – | none | – | – | M4 | MedPsy-1.7B, thinking off |
| M4 | 2 Mode | mp17 | – | none | – | – | M3 | MedPsy-1.7B, thinking on |
| (reused) | 2 No RAG | q25 | – | none | – | – | – | `runs/val_norag_v2_q25`, not rerun |
| B1 | 3 Baseline | q17, mp17 (q25 reused: `runs/val_rag_v2_q25`) | BM25 | k=2, top ranked | full | – | no RAG | RAG v1 baseline |
| L1 | 4 Limits | q17, mp17, q25 | Random, seed 0 (same draw for every model) | k=2 | full | – | B1 | Floor: does the content matter? |
| L2 | 4 Limits | q17, mp17, q25 | R*, only patients with the case's true disease (main; secondary if no main) | k=2, top ranked | full | – | B1 | Ceiling: perfect retrieval (uses the true label, never a candidate) |
| L3 | 4 Limits | q17, mp17, q25 | R* | k=2, top ranked | full | – | B1 | Does the better retriever help the diagnosis? (skipped if R* = BM25) |
| K1 | 5 How many | q17, mp17, q25 | R* | k=1 | full | – | L3 | One patient enough? |
| K3 | 5 How many | q17, mp17, q25 | R* | k=3 | full | – | L3 | |
| K5 | 5 How many | q17, mp17, q25 | R* | k=5 | full | – | L3 | Too much input? |
| D3 | 5 Which | q17, mp17, q25 | R* | 3, each a different diagnosis (walk down the ranking, skip a diagnosis already shown) | full | – | K3 | Contrast vs same-disease patients |
| W1 | 6 What to show | q17, mp17, q25 | R* | best of L3 / K1 / K3 / K5 / D3 | compact: diagnosis line + K lines + only the S#/I# lines they cite (original numbers) | – | the same with full | Shorter input: same or better? |
| W2, W3 | 6 (only if W1 wins) | q17, mp17, q25 | R* | k=3 and k=5 (skip the one already in W1) | compact | – | K3, K5 | Does the shorter block allow more patients? |
| N1 | 7 Cards | q17, mp17, q25 | – | none | – | a: all 20 (G1–G20, A–Z) | B1, no RAG | Do notes alone help? |
| N2 | 7 Cards | q17, mp17, q25 | R*, used only to pick the cards (no patients shown) | none | – | b: the 3 diseases most common among R*'s top 20 patients (R6) | N1 | Cards picked through similar patients |
| N3 | 7 Cards | q17, mp17, q25 | best case–card matcher from R6 | none | – | c: the 3 cards most similar to the case (R6) | N1 | Cards picked by matching the case to the cards |
| N4 | 7 Both | q17, mp17, q25 | R* | best patient setting (stages 5–6) | best block (stage 6) | best of N1–N3 | best patients-only, best cards-only | Do patients and notes add up? |
| V1 | 8 Seeds (only if thinking on) | q17, mp17 | – | none | – | – | M2 / M4 | No RAG with seeds 1 and 2 (variance) |
| V2 | 8 Seeds (only if thinking on) | q17, mp17 | final | final | final | final | final run | Final setting with seeds 1 and 2 (variance) |

## Run list (in this order)
Model tags: `q25` = Qwen2.5-3B; `q17` = Qwen3-1.7B, `mp17` = MedPsy-1.7B with thinking off. If M1–M4 choose thinking on, every later 1.7B run uses `q17t` / `mp17t`. Seed runs add `_s1` / `_s2`.

| # | Run | Models | Request folder | Output folders | Condition |
|---|---|---|---|---|---|
| 1, 2 | M1, M2 | Qwen3-1.7B: thinking off, on | `runs/val_norag_v2` | `runs/val_norag_v2_q17`, `runs/val_norag_v2_q17t` | – |
| 3, 4 | M3, M4 | MedPsy-1.7B: thinking off, on | `runs/val_norag_v2` | `runs/val_norag_v2_mp17`, `runs/val_norag_v2_mp17t` | – |
| – | No RAG | Qwen2.5-3B | `runs/val_norag_v2` | `runs/val_norag_v2_q25` | reused |
| 5, 6 | B1 | q17, mp17 | `runs/val_rag_v2` | `runs/val_rag_v2_{q17,mp17}` | – |
| – | B1 | q25 | `runs/val_rag_v2` | `runs/val_rag_v2_q25` | reused |
| 7–9 | L1 | q17, mp17, q25 | `runs/val_l1` | `runs/val_l1_{q17,mp17,q25}` | – |
| 10–12 | L2 | q17, mp17, q25 | `runs/val_l2` | `runs/val_l2_{q17,mp17,q25}` | – |
| 13–15 | L3 | q17, mp17, q25 | `runs/val_l3` | `runs/val_l3_{q17,mp17,q25}` | skipped if R* = BM25 |
| 16–18 | K1 | q17, mp17, q25 | `runs/val_k1` | `runs/val_k1_{q17,mp17,q25}` | – |
| 19–21 | K3 | q17, mp17, q25 | `runs/val_k3` | `runs/val_k3_{q17,mp17,q25}` | – |
| 22–24 | K5 | q17, mp17, q25 | `runs/val_k5` | `runs/val_k5_{q17,mp17,q25}` | – |
| 25–27 | D3 | q17, mp17, q25 | `runs/val_d3` | `runs/val_d3_{q17,mp17,q25}` | – |
| 28–30 | W1 | q17, mp17, q25 | `runs/val_w1` | `runs/val_w1_{q17,mp17,q25}` | – |
| 31–33 | N1 | q17, mp17, q25 | `runs/val_n1` | `runs/val_n1_{q17,mp17,q25}` | – |
| 34–36 | N2 | q17, mp17, q25 | `runs/val_n2` | `runs/val_n2_{q17,mp17,q25}` | – |
| 37–39 | N3 | q17, mp17, q25 | `runs/val_n3` | `runs/val_n3_{q17,mp17,q25}` | – |
| 40–42 | N4 | q17, mp17, q25 | `runs/val_n4` | `runs/val_n4_{q17,mp17,q25}` | – |
| 43–48 | W2, W3 | q17, mp17, q25 | `runs/val_w2`, `runs/val_w3` | `runs/val_w2_{…}`, `runs/val_w3_{…}` | only if W1 wins |
| 49–56 | V1, V2 | q17t, mp17t, seeds 1 and 2 | `runs/val_norag_v2`, the final run's folder | `…_q17t_s1`, `…_q17t_s2`, `…_mp17t_s1`, `…_mp17t_s2` | only if thinking on |

## Choosing
- Thinking mode (M1–M4): the mode with the higher mean macro-F1 over q17 and mp17. If the difference is under 0.03, use off (greedy, deterministic, cheaper).
- Every later stage: the setting with the highest mean macro-F1 over q17 and mp17, and not lower on either model. A gain under 0.03 keeps the simpler setting (fewer patients, shorter block, no cards). q25 and McNemar p-values are reported as a check.
- Winners carry forward: R* → L3; best of L3 / K / D → W1; best block → N4; best of N1–N3 → N4.

## Count

| Stage | LLM runs |
|---|---|
| 2 Mode | 4 |
| 3 Baseline | 2 |
| 4 Limits | 9 (6 if R* = BM25) |
| 5 How many / which | 12 |
| 6 What to show | 3 (+ up to 6) |
| 7 Cards | 12 |
| 8 Seeds | up to 8 |
| **Total** | **42 (up to 56)** |

Plus R1–R6 offline (minutes). About half a day of GPU time on blackwell.
