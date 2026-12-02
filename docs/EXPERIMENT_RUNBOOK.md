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
| Qwen3-1.7B | off | | | | | |
| Qwen3-1.7B | on | | | | | |
| MedPsy-1.7B | off | | | | | |
| MedPsy-1.7B | on | | | | | |

## 5. Retrievers (no LLM)

| Retriever | Train MRR@10 | Val MRR@10 | Val Hit@1 | Val Hit@2 | Val Hit@3 | Val Hit@5 | Val Hit@10 | Val P@1 | Val P@2 |
|---|---|---|---|---|---|---|---|---|---|
| BM25 | | | | | | | | | |
| BioClinical-ModernBERT-base | | | | | | | | | |
| BioClinical-ModernBERT embeddings (NeuML) | | | | | | | | | |
| Qwen3-Embedding-0.6B | | | | | | | | | |
| Hybrid, BM25 weight 0.25 | | | | | | | | | |
| Hybrid, BM25 weight 0.5 | | | | | | | | | |
| Hybrid, BM25 weight 0.75 | | | | | | | | | |

## 6. Plain vs diverse top 3 (no LLM)

| Top 3 | Val Hit@3 | Different diseases (mean) |
|---|---|---|
| Plain | | |
| Diverse | | |

## 7. Card choice (no LLM)

| Cards chosen by | Correct card in the 3 (val) |
|---|---|
| Disease vote over the top 20 patients | |
| Case vs card, BM25 | |
| Case vs card, BioClinical-ModernBERT-base | |
| Case vs card, BioClinical-ModernBERT embeddings (NeuML) | |
| Case vs card, Qwen3-Embedding-0.6B | |

## 8. RAG experiments: macro-F1

| Run | Setting | Qwen3-1.7B | MedPsy-1.7B | Mean (1.7B) | Qwen2.5-3B |
|---|---|---|---|---|---|
| – | No RAG | | | | 0.12 |
| B1 | BM25, k=2 | | | | 0.34 |
| L1 | Random, k=2 | | | | |
| L2 | True disease, k=2 | | | | |
| L3 | Best retriever, k=2 | | | | |
| K1 | Best retriever, k=1 | | | | |
| K3 | Best retriever, k=3 | | | | |
| K5 | Best retriever, k=5 | | | | |
| D3 | 3 different diagnoses | | | | |
| W1 | Compact block | | | | |
| W2 | Compact block, k=3 | | | | |
| W3 | Compact block, k=5 | | | | |
| N1 | All 20 cards | | | | |
| N2 | 3 cards by vote | | | | |
| N3 | 3 cards by similarity | | | | |
| N4 | Patients + cards | | | | |
| V1 | No RAG, seeds 0–2 (mean) | | | | – |
| V2 | Final, seeds 0–2 (mean) | | | | – |

## 9. RAG experiments: diagnosis

| Model | Run | Setting | Macro-F1 | Micro-F1 | Top-1 | Top-3 | Format failures |
|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | – | No RAG | | | | | |
| Qwen3-1.7B | B1 | BM25, k=2 | | | | | |
| Qwen3-1.7B | L1 | Random, k=2 | | | | | |
| Qwen3-1.7B | L2 | True disease, k=2 | | | | | |
| Qwen3-1.7B | L3 | Best retriever, k=2 | | | | | |
| Qwen3-1.7B | K1 | Best retriever, k=1 | | | | | |
| Qwen3-1.7B | K3 | Best retriever, k=3 | | | | | |
| Qwen3-1.7B | K5 | Best retriever, k=5 | | | | | |
| Qwen3-1.7B | D3 | 3 different diagnoses | | | | | |
| Qwen3-1.7B | W1 | Compact block | | | | | |
| Qwen3-1.7B | W2 | Compact block, k=3 | | | | | |
| Qwen3-1.7B | W3 | Compact block, k=5 | | | | | |
| Qwen3-1.7B | N1 | All 20 cards | | | | | |
| Qwen3-1.7B | N2 | 3 cards by vote | | | | | |
| Qwen3-1.7B | N3 | 3 cards by similarity | | | | | |
| Qwen3-1.7B | N4 | Patients + cards | | | | | |
| MedPsy-1.7B | – | No RAG | | | | | |
| MedPsy-1.7B | B1 | BM25, k=2 | | | | | |
| MedPsy-1.7B | L1 | Random, k=2 | | | | | |
| MedPsy-1.7B | L2 | True disease, k=2 | | | | | |
| MedPsy-1.7B | L3 | Best retriever, k=2 | | | | | |
| MedPsy-1.7B | K1 | Best retriever, k=1 | | | | | |
| MedPsy-1.7B | K3 | Best retriever, k=3 | | | | | |
| MedPsy-1.7B | K5 | Best retriever, k=5 | | | | | |
| MedPsy-1.7B | D3 | 3 different diagnoses | | | | | |
| MedPsy-1.7B | W1 | Compact block | | | | | |
| MedPsy-1.7B | W2 | Compact block, k=3 | | | | | |
| MedPsy-1.7B | W3 | Compact block, k=5 | | | | | |
| MedPsy-1.7B | N1 | All 20 cards | | | | | |
| MedPsy-1.7B | N2 | 3 cards by vote | | | | | |
| MedPsy-1.7B | N3 | 3 cards by similarity | | | | | |
| MedPsy-1.7B | N4 | Patients + cards | | | | | |
| Qwen2.5-3B | – | No RAG | 0.12 | 0.17 | 0.17 | 0.35 | 65% |
| Qwen2.5-3B | B1 | BM25, k=2 | 0.34 | 0.39 | 0.39 | 0.52 | 74% |
| Qwen2.5-3B | L1 | Random, k=2 | | | | | |
| Qwen2.5-3B | L2 | True disease, k=2 | | | | | |
| Qwen2.5-3B | L3 | Best retriever, k=2 | | | | | |
| Qwen2.5-3B | K1 | Best retriever, k=1 | | | | | |
| Qwen2.5-3B | K3 | Best retriever, k=3 | | | | | |
| Qwen2.5-3B | K5 | Best retriever, k=5 | | | | | |
| Qwen2.5-3B | D3 | 3 different diagnoses | | | | | |
| Qwen2.5-3B | W1 | Compact block | | | | | |
| Qwen2.5-3B | W2 | Compact block, k=3 | | | | | |
| Qwen2.5-3B | W3 | Compact block, k=5 | | | | | |
| Qwen2.5-3B | N1 | All 20 cards | | | | | |
| Qwen2.5-3B | N2 | 3 cards by vote | | | | | |
| Qwen2.5-3B | N3 | 3 cards by similarity | | | | | |
| Qwen2.5-3B | N4 | Patients + cards | | | | | |

## 10. RAG experiments: use of RAG

| Model | Run | Setting | Uses CASE | Avg real citation from RAG | Avg real citation from CASE | Avg citation from RAG | Answer unchanged | RAG helps | RAG harms |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B | B1 | BM25, k=2 | | | | | | | |
| Qwen3-1.7B | L1 | Random, k=2 | | | | | | | |
| Qwen3-1.7B | L2 | True disease, k=2 | | | | | | | |
| Qwen3-1.7B | L3 | Best retriever, k=2 | | | | | | | |
| Qwen3-1.7B | K1 | Best retriever, k=1 | | | | | | | |
| Qwen3-1.7B | K3 | Best retriever, k=3 | | | | | | | |
| Qwen3-1.7B | K5 | Best retriever, k=5 | | | | | | | |
| Qwen3-1.7B | D3 | 3 different diagnoses | | | | | | | |
| Qwen3-1.7B | W1 | Compact block | | | | | | | |
| Qwen3-1.7B | W2 | Compact block, k=3 | | | | | | | |
| Qwen3-1.7B | W3 | Compact block, k=5 | | | | | | | |
| Qwen3-1.7B | N1 | All 20 cards | | | | | | | |
| Qwen3-1.7B | N2 | 3 cards by vote | | | | | | | |
| Qwen3-1.7B | N3 | 3 cards by similarity | | | | | | | |
| Qwen3-1.7B | N4 | Patients + cards | | | | | | | |
| MedPsy-1.7B | B1 | BM25, k=2 | | | | | | | |
| MedPsy-1.7B | L1 | Random, k=2 | | | | | | | |
| MedPsy-1.7B | L2 | True disease, k=2 | | | | | | | |
| MedPsy-1.7B | L3 | Best retriever, k=2 | | | | | | | |
| MedPsy-1.7B | K1 | Best retriever, k=1 | | | | | | | |
| MedPsy-1.7B | K3 | Best retriever, k=3 | | | | | | | |
| MedPsy-1.7B | K5 | Best retriever, k=5 | | | | | | | |
| MedPsy-1.7B | D3 | 3 different diagnoses | | | | | | | |
| MedPsy-1.7B | W1 | Compact block | | | | | | | |
| MedPsy-1.7B | W2 | Compact block, k=3 | | | | | | | |
| MedPsy-1.7B | W3 | Compact block, k=5 | | | | | | | |
| MedPsy-1.7B | N1 | All 20 cards | | | | | | | |
| MedPsy-1.7B | N2 | 3 cards by vote | | | | | | | |
| MedPsy-1.7B | N3 | 3 cards by similarity | | | | | | | |
| MedPsy-1.7B | N4 | Patients + cards | | | | | | | |
| Qwen2.5-3B | B1 | BM25, k=2 | 93% | 48% | 67% | 62% | 23% | 31% | 9% |
| Qwen2.5-3B | L1 | Random, k=2 | | | | | | | |
| Qwen2.5-3B | L2 | True disease, k=2 | | | | | | | |
| Qwen2.5-3B | L3 | Best retriever, k=2 | | | | | | | |
| Qwen2.5-3B | K1 | Best retriever, k=1 | | | | | | | |
| Qwen2.5-3B | K3 | Best retriever, k=3 | | | | | | | |
| Qwen2.5-3B | K5 | Best retriever, k=5 | | | | | | | |
| Qwen2.5-3B | D3 | 3 different diagnoses | | | | | | | |
| Qwen2.5-3B | W1 | Compact block | | | | | | | |
| Qwen2.5-3B | W2 | Compact block, k=3 | | | | | | | |
| Qwen2.5-3B | W3 | Compact block, k=5 | | | | | | | |
| Qwen2.5-3B | N1 | All 20 cards | | | | | | | |
| Qwen2.5-3B | N2 | 3 cards by vote | | | | | | | |
| Qwen2.5-3B | N3 | 3 cards by similarity | | | | | | | |
| Qwen2.5-3B | N4 | Patients + cards | | | | | | | |
