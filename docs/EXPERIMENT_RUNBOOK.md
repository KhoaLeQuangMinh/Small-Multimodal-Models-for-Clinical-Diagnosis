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
