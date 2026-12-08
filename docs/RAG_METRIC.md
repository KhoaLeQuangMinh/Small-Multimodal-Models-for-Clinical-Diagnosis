# RAG Metrics

How we compare RAG setups. Fixed before any RAG is built, so the metrics cannot be tuned to the results.

The evaluation answers three questions:

1. Is the model + RAG diagnosing well?
2. Is the RAG retrieving relevant information?
3. Does the model actually use the retrieved information?

**Macro-F1 decides which setup wins.** Every other metric explains why a setup wins or loses.

---

## Q1. Is the model + RAG diagnosing well?

| Metric | Meaning |
|---|---|
| **Macro-F1** | F1 per disease, then averaged, so all 26 diseases count equally. **Main metric.** |
| **Micro-F1** | F1 over all cases pooled, so common diseases weigh more. With one answer per case, this equals top-1 accuracy. |
| **Top-k accuracy** (k = 1, 3) | The true disease is among the model's first k answers. |

A prediction is correct if it matches any of the case's `main_diagnoses`.

## Q2. Is the RAG retrieving relevant information?

Every retrieved item has a disease tag:
- textbook chunks and KG triples are tagged when the library is built;
- retrieved patients carry their own labels.

An item is **relevant** if its disease tag matches the case's label.

| Metric | Question |
|---|---|
| **Hit@k** | Is there at least one relevant item in the top k? (Can the model reach the answer at all?) |
| **MRR** | How high is the first relevant item ranked? (1 / its rank) |
| **Precision@k** | What share of the top k items are relevant? (How much is noise?) |
| **Patient match@k** | What share of the retrieved similar patients have the same disease as this patient? |

Hit@k, MRR and Precision@k are reported for the textbook branch, the patient branch, and all items together. A setup without a branch gets N/A for that branch.

## Q3. Does the model actually use the retrieved information?

The model writes its reasoning as short steps and tags the source of each step:

```
[CASE: "exact quote"]   patient fact from the case text
[G12] / [T3]            textbook chunk / similar patient from RAG
[OWN]                   the model's own medical knowledge
```

Patient facts must come from the case. RAG and OWN are where the knowledge to interpret those facts comes from.

| Metric | Question |
|---|---|
| **Citations are real** | Was each cited ID actually in the context? Is each case quote actually in the case? (If not, the model invented them.) |
| **Reliance** | Among knowledge steps only, what share cite RAG rather than OWN? This describes the model, not a target: read it together with accuracy. |
| **Answer change vs no RAG** | Compared with the no-RAG baseline, how often does the answer change? Of the changes, how many go wrong → right (**help**) and right → wrong (**harm**)? |

Citations show how the model *says* it used RAG. The answer change shows whether RAG *really* changed the answer.

> **To check first:** before any RAG is built, run the no-RAG baseline with and without this citation format to test whether the format itself affects the model's performance.

---

## Rules for a fair comparison

- **Same library for every setup:** same textbook sources, same training patients.
- **Same context budget** (token limit) for every setup.
- **Same model and prompt template:** the no-RAG baseline just has an empty context.
- **Deterministic generation** (temperature 0), so a changed answer is caused by RAG, not by chance.
- **No leakage:** a case never retrieves itself or another case from the same article, and test cases are never in the library.
- **Same cases:** all setups run on the same cases, and are compared case by case.

## What each run must save

One JSON line per case, per setup:

- `case_id`, `setup`
- `retrieved`: for each item, its ID, branch (textbook / patient), rank, score and disease tag
- `output`: the reasoning steps with their source tags, the top-3 diseases, and the final diagnosis
