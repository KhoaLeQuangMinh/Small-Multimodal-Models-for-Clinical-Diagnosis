# Experiment runbook

Validation set (150 cases).

## 1. Generation

| Model | Setup | Prompt | Macro-F1 | Micro-F1 | Top-1 | Top-3 | Format failures |
|---|---|---|---|---|---|---|---|
| Qwen3.5-4B | No RAG | P0 | 0.41 | 0.39 | 0.39 | 0.75 | 28% |
| Qwen3.5-4B | No RAG | P1 | 0.36 | 0.37 | 0.37 | 0.75 | 24% |
| Qwen3.5-4B | No RAG | P2 | 0.36 | 0.41 | 0.41 | 0.83 | 24% |
| Qwen3.5-4B | RAG v1 | P2 | 0.54 | 0.63 | 0.63 | 0.84 | 23% |
| Qwen2.5-3B | No RAG | P0 | 0.22 | 0.23 | 0.23 | 0.34 | 76% |
| Qwen2.5-3B | No RAG | P1 | 0.14 | 0.17 | 0.17 | 0.43 | 53% |
| Qwen2.5-3B | No RAG | P2 | 0.12 | 0.17 | 0.17 | 0.35 | 65% |
| Qwen2.5-3B | RAG v1 | P2 | 0.34 | 0.39 | 0.39 | 0.52 | 74% |

## 2. Retrieval (RAG v1)

| Hit@1 | Hit@2 | MRR | Precision@1 | Precision@2 | Patient match@2 |
|---|---|---|---|---|---|
| 0.55 | 0.67 | 0.61 | 0.55 | 0.47 | 0.47 |

## 3. Use of RAG (P2)

| Model | Uses CASE | Avg real citation from RAG | Avg real citation from CASE | Avg citation from RAG | Answer unchanged | RAG helps | RAG harms |
|---|---|---|---|---|---|---|---|
| Qwen3.5-4B | 100% | 92% | 98% | 68% | 42% | 31% | 9% |
| Qwen2.5-3B | 93% | 48% | 67% | 62% | 23% | 31% | 9% |

## 4. Thinking mode (no RAG, P2)

| Model | Thinking | Macro-F1 | Micro-F1 | Top-1 | Top-3 | Format failures |
|---|---|---|---|---|---|---|
| Qwen3-1.7B | off | 0.10 | 0.07 | 0.07 | 0.19 | 72% |
| Qwen3-1.7B | on | 0.12 | 0.13 | 0.13 | 0.28 | 64% |
| MedPsy-1.7B | off | 0.11 | 0.10 | 0.10 | 0.15 | 96% |
| MedPsy-1.7B | on | 0.41 | 0.45 | 0.45 | 0.59 | 81% |

## 5. Retrievers (no LLM)

| Retriever | Train MRR@10 | Val MRR@10 | Val Hit@1 | Val Hit@2 | Val Hit@3 | Val Hit@5 | Val Hit@10 | Val P@1 | Val P@2 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | 0.55 | 0.65 | 0.55 | 0.67 | 0.71 | 0.78 | 0.87 | 0.55 | 0.47 |
| BioClinical-ModernBERT-base | 0.49 | 0.57 | 0.43 | 0.63 | 0.68 | 0.73 | 0.84 | 0.43 | 0.44 |
| BioClinical-ModernBERT embeddings (NeuML) | 0.58 | 0.63 | 0.53 | 0.61 | 0.68 | 0.77 | 0.87 | 0.53 | 0.48 |
| Qwen3-Embedding-0.6B | 0.62 | 0.71 | 0.61 | 0.73 | 0.79 | 0.85 | 0.91 | 0.61 | 0.59 |
| Hybrid, BM25 weight 0.25 | 0.63 | 0.70 | 0.60 | 0.72 | 0.79 | 0.84 | 0.91 | 0.60 | 0.58 |
| Hybrid, BM25 weight 0.5 | 0.62 | 0.71 | 0.61 | 0.75 | 0.79 | 0.86 | 0.89 | 0.61 | 0.57 |
| Hybrid, BM25 weight 0.75 | 0.62 | 0.70 | 0.59 | 0.73 | 0.79 | 0.86 | 0.89 | 0.59 | 0.55 |

## 6. Plain vs diverse top 3 (no LLM)

| Top 3 | Val Hit@3 | Different diseases (mean) |
|---|---|---|
| Plain | 0.79 | 1.99 |
| Diverse | 0.82 | 3.01 |

## 7. Card choice (no LLM)

| Cards chosen by | Correct card in the 3 (val) |
|---|---|
| Disease vote over the top 20 patients | 0.83 |
| Case vs card, BM25 | 0.43 |
| Case vs card, BioClinical-ModernBERT-base | 0.23 |
| Case vs card, BioClinical-ModernBERT embeddings (NeuML) | 0.48 |
| Case vs card, Qwen3-Embedding-0.6B | 0.57 |

## 8. RAG experiments: macro-F1

| Run | Setting | Qwen3-1.7B | MedPsy-1.7B | Mean (1.7B) | Qwen2.5-3B |
|---|---|---|---|---|---|
| – | No RAG | 0.12 | 0.41 | 0.27 | 0.12 |
| B1 | BM25, k=2 | 0.40 | 0.41 | 0.41 | 0.34 |
| L1 | Random, k=2 | 0.18 | 0.26 | 0.22 | 0.09 |
| L2 | True disease, k=2 | 0.83 | 0.66 | 0.75 | 0.82 |
| L3 | Best retriever, k=2 | 0.51 | 0.38 | 0.44 | 0.42 |
| K1 | Best retriever, k=1 | 0.46 | 0.46 | 0.46 | 0.36 |
| K3 | Best retriever, k=3 | 0.47 | 0.47 | 0.47 | 0.38 |
| K5 | Best retriever, k=5 | 0.48 | 0.43 | 0.46 | 0.44 |
| D3 | 3 different diagnoses | 0.30 | 0.39 | 0.34 | 0.40 |
| W1 | Compact block | 0.50 | 0.45 | 0.48 | 0.47 |
| W2 | Compact block, k=3 | – | – | – | – |
| W3 | Compact block, k=5 | – | – | – | – |
| N1 | All 20 cards | 0.22 | 0.33 | 0.28 | 0.19 |
| N2 | 3 cards by vote | 0.37 | 0.41 | 0.39 | 0.37 |
| N3 | 3 cards by similarity | 0.25 | 0.37 | 0.31 | 0.22 |
| N4 | Patients + cards | 0.51 | 0.49 | 0.50 | 0.43 |
| V1 | No RAG, seeds 0–2 (mean) | 0.15 | 0.41 | 0.28 | – |
| V2 | Final, seeds 0–2 (mean) | 0.50 | 0.48 | 0.49 | – |

## 9. RAG experiments: diagnosis

| Model | Run | Setting | Macro-F1 | Micro-F1 | Top-1 | Top-3 | Format failures |
|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | – | No RAG | 0.12 | 0.13 | 0.13 | 0.28 | 64% |
| Qwen3-1.7B | B1 | BM25, k=2 | 0.40 | 0.49 | 0.49 | 0.67 | 47% |
| Qwen3-1.7B | L1 | Random, k=2 | 0.18 | 0.17 | 0.17 | 0.31 | 62% |
| Qwen3-1.7B | L2 | True disease, k=2 | 0.83 | 0.85 | 0.85 | 0.93 | 52% |
| Qwen3-1.7B | L3 | Best retriever, k=2 | 0.51 | 0.58 | 0.58 | 0.73 | 51% |
| Qwen3-1.7B | K1 | Best retriever, k=1 | 0.46 | 0.52 | 0.52 | 0.61 | 61% |
| Qwen3-1.7B | K3 | Best retriever, k=3 | 0.47 | 0.53 | 0.53 | 0.73 | 39% |
| Qwen3-1.7B | K5 | Best retriever, k=5 | 0.48 | 0.59 | 0.59 | 0.77 | 45% |
| Qwen3-1.7B | D3 | 3 different diagnoses | 0.30 | 0.37 | 0.37 | 0.64 | 45% |
| Qwen3-1.7B | W1 | Compact block | 0.50 | 0.57 | 0.57 | 0.71 | 54% |
| Qwen3-1.7B | W2 | Compact block, k=3 | – | – | – | – | – |
| Qwen3-1.7B | W3 | Compact block, k=5 | – | – | – | – | – |
| Qwen3-1.7B | N1 | All 20 cards | 0.22 | 0.19 | 0.19 | 0.38 | 35% |
| Qwen3-1.7B | N2 | 3 cards by vote | 0.37 | 0.47 | 0.47 | 0.75 | 19% |
| Qwen3-1.7B | N3 | 3 cards by similarity | 0.25 | 0.27 | 0.27 | 0.57 | 19% |
| Qwen3-1.7B | N4 | Patients + cards | 0.51 | 0.59 | 0.59 | 0.76 | 26% |
| MedPsy-1.7B | – | No RAG | 0.41 | 0.45 | 0.45 | 0.59 | 81% |
| MedPsy-1.7B | B1 | BM25, k=2 | 0.41 | 0.50 | 0.50 | 0.61 | 88% |
| MedPsy-1.7B | L1 | Random, k=2 | 0.26 | 0.28 | 0.28 | 0.41 | 83% |
| MedPsy-1.7B | L2 | True disease, k=2 | 0.66 | 0.66 | 0.66 | 0.82 | 86% |
| MedPsy-1.7B | L3 | Best retriever, k=2 | 0.38 | 0.45 | 0.45 | 0.59 | 81% |
| MedPsy-1.7B | K1 | Best retriever, k=1 | 0.46 | 0.54 | 0.54 | 0.65 | 83% |
| MedPsy-1.7B | K3 | Best retriever, k=3 | 0.47 | 0.51 | 0.51 | 0.69 | 81% |
| MedPsy-1.7B | K5 | Best retriever, k=5 | 0.43 | 0.47 | 0.47 | 0.55 | 89% |
| MedPsy-1.7B | D3 | 3 different diagnoses | 0.39 | 0.41 | 0.41 | 0.60 | 82% |
| MedPsy-1.7B | W1 | Compact block | 0.45 | 0.51 | 0.51 | 0.71 | 80% |
| MedPsy-1.7B | W2 | Compact block, k=3 | – | – | – | – | – |
| MedPsy-1.7B | W3 | Compact block, k=5 | – | – | – | – | – |
| MedPsy-1.7B | N1 | All 20 cards | 0.33 | 0.31 | 0.31 | 0.45 | 77% |
| MedPsy-1.7B | N2 | 3 cards by vote | 0.41 | 0.49 | 0.49 | 0.68 | 73% |
| MedPsy-1.7B | N3 | 3 cards by similarity | 0.37 | 0.41 | 0.41 | 0.58 | 68% |
| MedPsy-1.7B | N4 | Patients + cards | 0.49 | 0.55 | 0.55 | 0.71 | 74% |
| Qwen2.5-3B | – | No RAG | 0.12 | 0.17 | 0.17 | 0.35 | 65% |
| Qwen2.5-3B | B1 | BM25, k=2 | 0.34 | 0.39 | 0.39 | 0.52 | 74% |
| Qwen2.5-3B | L1 | Random, k=2 | 0.09 | 0.08 | 0.08 | 0.21 | 69% |
| Qwen2.5-3B | L2 | True disease, k=2 | 0.82 | 0.76 | 0.76 | 0.79 | 86% |
| Qwen2.5-3B | L3 | Best retriever, k=2 | 0.42 | 0.45 | 0.45 | 0.58 | 79% |
| Qwen2.5-3B | K1 | Best retriever, k=1 | 0.36 | 0.41 | 0.41 | 0.49 | 82% |
| Qwen2.5-3B | K3 | Best retriever, k=3 | 0.38 | 0.43 | 0.43 | 0.61 | 73% |
| Qwen2.5-3B | K5 | Best retriever, k=5 | 0.44 | 0.46 | 0.46 | 0.58 | 63% |
| Qwen2.5-3B | D3 | 3 different diagnoses | 0.40 | 0.41 | 0.41 | 0.61 | 47% |
| Qwen2.5-3B | W1 | Compact block | 0.47 | 0.54 | 0.54 | 0.68 | 67% |
| Qwen2.5-3B | W2 | Compact block, k=3 | – | – | – | – | – |
| Qwen2.5-3B | W3 | Compact block, k=5 | – | – | – | – | – |
| Qwen2.5-3B | N1 | All 20 cards | 0.19 | 0.20 | 0.20 | 0.36 | 31% |
| Qwen2.5-3B | N2 | 3 cards by vote | 0.37 | 0.51 | 0.51 | 0.79 | 25% |
| Qwen2.5-3B | N3 | 3 cards by similarity | 0.22 | 0.23 | 0.23 | 0.48 | 25% |
| Qwen2.5-3B | N4 | Patients + cards | 0.43 | 0.49 | 0.49 | 0.64 | 35% |

## 10. RAG experiments: use of RAG

| Model | Run | Setting | Uses CASE | Avg real citation from RAG | Avg real citation from CASE | Avg citation from RAG | Answer unchanged | RAG helps | RAG harms |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | B1 | BM25, k=2 | 99% | 53% | 79% | 45% | 21% | 39% | 3% |
| Qwen3-1.7B | L1 | Random, k=2 | 99% | 42% | 80% | 41% | 34% | 11% | 7% |
| Qwen3-1.7B | L2 | True disease, k=2 | 100% | 48% | 82% | 48% | 19% | 72% | 1% |
| Qwen3-1.7B | L3 | Best retriever, k=2 | 100% | 48% | 81% | 44% | 25% | 46% | 1% |
| Qwen3-1.7B | K1 | Best retriever, k=1 | 100% | 50% | 70% | 42% | 23% | 42% | 3% |
| Qwen3-1.7B | K3 | Best retriever, k=3 | 100% | 67% | 84% | 49% | 27% | 41% | 2% |
| Qwen3-1.7B | K5 | Best retriever, k=5 | 100% | 57% | 84% | 50% | 23% | 49% | 3% |
| Qwen3-1.7B | D3 | 3 different diagnoses | 100% | 60% | 81% | 48% | 29% | 29% | 5% |
| Qwen3-1.7B | W1 | Compact block | 100% | 64% | 81% | 49% | 21% | 46% | 2% |
| Qwen3-1.7B | W2 | Compact block, k=3 | – | – | – | – | – | – | – |
| Qwen3-1.7B | W3 | Compact block, k=5 | – | – | – | – | – | – | – |
| Qwen3-1.7B | N1 | All 20 cards | 99% | 71% | 84% | 61% | 37% | 11% | 5% |
| Qwen3-1.7B | N2 | 3 cards by vote | 100% | 84% | 83% | 74% | 24% | 39% | 5% |
| Qwen3-1.7B | N3 | 3 cards by similarity | 100% | 82% | 81% | 74% | 36% | 17% | 4% |
| Qwen3-1.7B | N4 | Patients + cards | 100% | 75% | 82% | 72% | 22% | 48% | 3% |
| MedPsy-1.7B | B1 | BM25, k=2 | 99% | 16% | 39% | 49% | 47% | 18% | 13% |
| MedPsy-1.7B | L1 | Random, k=2 | 99% | 18% | 36% | 36% | 37% | 8% | 25% |
| MedPsy-1.7B | L2 | True disease, k=2 | 98% | 20% | 33% | 42% | 47% | 29% | 8% |
| MedPsy-1.7B | L3 | Best retriever, k=2 | 97% | 13% | 30% | 45% | 43% | 17% | 17% |
| MedPsy-1.7B | K1 | Best retriever, k=1 | 99% | 16% | 24% | 43% | 42% | 21% | 11% |
| MedPsy-1.7B | K3 | Best retriever, k=3 | 100% | 17% | 45% | 47% | 46% | 19% | 13% |
| MedPsy-1.7B | K5 | Best retriever, k=5 | 97% | 9% | 43% | 44% | 44% | 17% | 15% |
| MedPsy-1.7B | D3 | 3 different diagnoses | 97% | 19% | 40% | 49% | 46% | 13% | 17% |
| MedPsy-1.7B | W1 | Compact block | 99% | 14% | 47% | 55% | 47% | 17% | 11% |
| MedPsy-1.7B | W2 | Compact block, k=3 | – | – | – | – | – | – | – |
| MedPsy-1.7B | W3 | Compact block, k=5 | – | – | – | – | – | – | – |
| MedPsy-1.7B | N1 | All 20 cards | 97% | 5% | 42% | 76% | 40% | 9% | 23% |
| MedPsy-1.7B | N2 | 3 cards by vote | 99% | 25% | 48% | 85% | 49% | 17% | 13% |
| MedPsy-1.7B | N3 | 3 cards by similarity | 98% | 22% | 45% | 80% | 47% | 13% | 16% |
| MedPsy-1.7B | N4 | Patients + cards | 99% | 15% | 46% | 74% | 45% | 22% | 11% |
| Qwen2.5-3B | B1 | BM25, k=2 | 93% | 48% | 67% | 62% | 23% | 31% | 9% |
| Qwen2.5-3B | L1 | Random, k=2 | 89% | 54% | 55% | 57% | 29% | 6% | 15% |
| Qwen2.5-3B | L2 | True disease, k=2 | 97% | 46% | 67% | 68% | 27% | 61% | 3% |
| Qwen2.5-3B | L3 | Best retriever, k=2 | 91% | 44% | 63% | 67% | 27% | 37% | 9% |
| Qwen2.5-3B | K1 | Best retriever, k=1 | 90% | 72% | 59% | 50% | 25% | 35% | 11% |
| Qwen2.5-3B | K3 | Best retriever, k=3 | 93% | 43% | 68% | 62% | 25% | 36% | 11% |
| Qwen2.5-3B | K5 | Best retriever, k=5 | 95% | 43% | 71% | 48% | 31% | 37% | 9% |
| Qwen2.5-3B | D3 | 3 different diagnoses | 91% | 62% | 66% | 61% | 25% | 34% | 10% |
| Qwen2.5-3B | W1 | Compact block | 98% | 63% | 69% | 71% | 23% | 44% | 7% |
| Qwen2.5-3B | W2 | Compact block, k=3 | – | – | – | – | – | – | – |
| Qwen2.5-3B | W3 | Compact block, k=5 | – | – | – | – | – | – | – |
| Qwen2.5-3B | N1 | All 20 cards | 100% | 34% | 80% | 38% | 30% | 13% | 10% |
| Qwen2.5-3B | N2 | 3 cards by vote | 100% | 71% | 71% | 75% | 22% | 39% | 6% |
| Qwen2.5-3B | N3 | 3 cards by similarity | 100% | 68% | 70% | 79% | 18% | 19% | 13% |
| Qwen2.5-3B | N4 | Patients + cards | 99% | 50% | 73% | 83% | 23% | 40% | 9% |

## 11. RAG experiments: decisions

Mean = macro-F1 averaged over Qwen3-1.7B and MedPsy-1.7B (seed 0). Rule: docs/RAG_EXPERIMENT_PLAN.md, "Choosing".

| Stage | Candidates (mean) | Chosen | Why |
|---|---|---|---|
| Thinking mode | off, on | on | mean gain 0.16 (≥ 0.03) |
| Retriever | table 5 | Hybrid, BM25 weight 0.25 | best train MRR@10 (0.63) |
| Patients | L3 0.44, K1 0.46, K3 0.47, K5 0.46, D3 0.34 | L3 | K1, K3, K5, D3 lower than L3 on Qwen3-1.7B |
| Block | L3 0.44, W1 0.48 | L3 | W1 lower on Qwen3-1.7B (0.503 vs 0.508); W2, W3 not run |
| Cards | N1 0.28, N2 0.39, N3 0.31 | N2 | highest mean |
| Final | L3 0.44, N2 0.39, N4 0.50 | N4 | highest mean, not lower on either 1.7B model |

Final setting (N4): 2 patients from the hybrid retriever (full block) + 3 disease cards chosen by vote. Seeds 0–2 (V2): Qwen3-1.7B 0.50, MedPsy-1.7B 0.48.
