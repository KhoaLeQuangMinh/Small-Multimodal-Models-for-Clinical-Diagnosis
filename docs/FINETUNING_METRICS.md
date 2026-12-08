# Fine-tuning Metrics

How we judge the teacher's reasoning and the fine-tuned student. Fixed before any training, so the metrics cannot be tuned to the results.

**Goal:** the student learns *how to reason*. The facts come from the case and the retrieved context, not from memory.

The evaluation answers four questions:

1. Is the teacher's reasoning good enough to train on?
2. Is the student diagnosing correctly?
3. Does the student reason like the teacher?
4. Did fine-tuning cost anything?

---

## Reasoning format (same for teacher and student)

One reasoning step per line. Each step tags its sources:

```
[CASE: "exact quote"]   patient fact from the case text
[G12] / [T3]            textbook chunk / similar patient from RAG
[OWN]                   the model's own medical knowledge
```

The last line is `Final diagnosis: <disease>`.

[OWN] is allowed only for general medical reasoning, such as bridging steps and basic physiology. Specific facts (criteria, thresholds, incubation periods, test characteristics) must be cited from the context.

---

## Q1. Is the teacher's reasoning good enough to train on?

Teacher traces on the usable training cases, one run per case. No pass/fail thresholds and no retries: the metrics are reported, the outliers are read by hand later, and only then do we decide which traces to train on.

The teacher is scored with the same frozen scripts and columns as the RAG runs (`docs/EXPERIMENT_RUNBOOK.md`), so teacher and student numbers are comparable.

**1. Generation** (`rag/score_v2.py`, as in runbook table 1)

Macro-F1, Micro-F1, Top-1, Top-3, Format failures.

**2. Use of RAG** (`rag/score_v2.py` + `rag/score_extra.py`, as in runbook table 3)

Uses CASE, Avg real citation from RAG, Avg real citation from CASE, Avg citation from RAG, Answer unchanged, RAG helps, RAG harms.

Answer unchanged / helps / harms need the teacher's own answer without context. Skipped for now (no teacher no-RAG run).

**3. Added for the teacher**

| Metric | Meaning |
|---|---|
| **[OWN] share** | Per trace, [OWN] tags / all source tags (CASE + T + G + OWN). Mean, and share of traces above 30%. |
| **Followed a wrong context** | When the top retrieved patient has another disease, the share of traces whose final diagnosis is that disease. |

**Read by hand (later):** traces with [OWN] above 30%, traces that followed a wrong context, wrong diagnoses, and about 30 random others.

## Q2. Is the student diagnosing correctly?

On the test set. Compare base and fine-tuned student, each with and without RAG.

| Metric | Meaning |
|---|---|
| **Macro-F1, top-k accuracy** | Same as in [RAG_METRIC.md](RAG_METRIC.md). Macro-F1 is the main metric. |
| **Citations are real** | Same check as for the teacher. |
| **[OWN] share** | Share of steps using the model's own knowledge. Low means it is not inventing facts. |
| **Reasoning ↔ answer consistency** | The conclusion of the reasoning is the same disease as the final diagnosis. |

## Q3. Does the student reason like the teacher?

On the test set. The teacher also writes reasoning for the test cases, as a reference only. These traces are never used for training.

An LLM judge gets the case, the teacher's steps (R1, R2, …) and the student's steps (C1, C2, …). It is not told which model wrote which.

| Metric | Meaning |
|---|---|
| **Step recall** | Share of the teacher's steps that have a student step with the same meaning (same evidence, same conclusion). |
| **Unsupported / contradicting steps** | Share of student steps not backed by the case or the context, or contradicting the case. |

Rules:
- Compare only on test cases where the teacher's trace passes the Q1 checks.
- Use the same judge prompt for the base and the fine-tuned student.
- A person checks about 30 judged pairs and reports how often they agree with the judge.

## Q4. Did fine-tuning cost anything?

| Metric | Meaning |
|---|---|
| **Medical knowledge kept** | Accuracy on about 500 MedQA questions, base vs fine-tuned. A large drop means the fine-tuning was too aggressive. |
| **Length and time** | Average output tokens and seconds per case, to catch rambling. |
