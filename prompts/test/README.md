# Test prompts: experiment 1 (no RAG)

Model: **Qwen3.5-4B**, no fine-tuning. The same test cases go through all four prompts and are compared case by case.

| ID | File | Thinking | What the model writes |
|---|---|---|---|
| P0 | `P0_direct.txt` | off | Only the answer lines |
| P1 | `P1_structured_notags.txt` | off | Key findings → Candidates → Conclusion, **without** source tags, then the answer lines |
| P2 | `P2_structured.txt` | off | The same as P1 **plus** `[CASE: "..."]` / `[OWN]` tags. This is the format the student will be trained on. |
| P3 | `P3_thinking.txt` | **on** | Hidden `<think>` reasoning, then the answer lines. A reference point only: accuracy and token count. |

Experiment 2 uses the same four prompts plus the similar-patient context. P2 then also allows `[T#]` tags for retrieved patients.

## Messages

- **System:** the prompt file, with `{DISEASES}` replaced by the 20 diseases, one per line as `- <name>`, sorted A–Z, written exactly as in `final_labels.jsonl`.
- **User:**

  ```
  Retrieved context:
  (no retrieved context for this case)

  Case:
  <case_prompt from the rewrite JSON>

  Image descriptions (taken before the diagnosis was made):
  - <caption_prompts[i].text, only those with use == "presentation">
  ```

  The image block is left out when a patient has no presentation captions. Images themselves are not sent in this experiment.

## The retrieved-context slot

The slot is in the template from the start, so **experiment 1 is the no-RAG baseline for every later RAG setup**. RAG setups change only the text of this block; the system prompts never change. This is what `RAG_METRIC.md` asks for ("the no-RAG baseline just has an empty context"), and it keeps the prompt the same at training and test time.

| Setup | Block content |
|---|---|
| No RAG (experiment 1) | `(no retrieved context for this case)` |
| Similar patients | `[T1] Past patient, confirmed diagnosis: <disease>` then the patient's text; same for `[T2]` |
| Reference notes (later) | `[G1] <source>` then the chunk text |

Items are numbered in rank order and separated by a blank line. With no retrieved context, any `[G#]` or `[T#]` in a reply is an invented citation, counted by the "citations are real" check.

## Generation settings

Qwen3.5 **thinks by default**, so the setting has to be explicit in every run.

| | P0, P1, P2 | P3 |
|---|---|---|
| `enable_thinking` | `False` | `True` |
| Sampling | greedy (temperature 0) | temperature 0.6, top_p 0.95, top_k 20 (Qwen's thinking preset; greedy decoding can loop) |
| Max new tokens | P0 64 · P1 1024 · P2 1024 | 16384 (was 8192 until 2026-12-02) |
| Runs | 1 | 1, fixed seed |

## Reading the answer

1. Remove any `<think>...</think>` block.
2. Take the **last** line starting with `Final diagnosis:` and the last line starting with `Top 3:`.
3. Match each name to the list: ignore case and extra spaces; nothing else is forgiven.
4. **Format failure** = either line is missing, a name is not on the list, Top 3 does not have 3 different names, or the Top 3 does not start with the final diagnosis. Each one is counted and the reason saved. For accuracy, the parsed final diagnosis is still used where it exists; otherwise the case counts as wrong.
5. Correct = the final diagnosis is one of the case's `main` diseases (some cases have two). A case with no `main` label (only `secondary`) is correct when the diagnosis is one of its `secondary` diseases.

## Metrics (generation only)

Macro-F1 (main metric), micro-F1, top-1 and top-3 accuracy, format-failure rate, and mean output tokens. P2 also reports how many `[CASE: "..."]` quotes are really in the case text.

## What each comparison answers

- **P0 vs P1:** does structured reasoning help over answering directly?
- **P1 vs P2:** do the citation tags themselves change accuracy? The prompts are word-for-word the same apart from the tags and the lines that explain them, as `RAG_METRIC.md` asks to check before any RAG is built.
- **P2 vs P3:** how far is the trainable format from the model's own hidden thinking, and at what token cost?

## Design choices

- **A fixed list of 20 diseases is given.** Every test case has a main label among them, and a fixed list makes macro-F1 and the format checks exact.
- **The worked example uses a disease outside the list (brucellosis).** A real example from the list would push the model toward that one disease and distort its F1. The example only shows the layout.
- **All four prompts share the same system text, case text and answer lines.** The only difference is how the model reasons, so a change in score comes from the reasoning style.

## Changes

- 2026-12-02: the empty context line `None.` became `(no retrieved context for this case)` (Qwen2.5-3B copied "None" as its answer); the worked example's Top 3 `tuberculosis` became `tularemia` (models copied tuberculosis), plus a rule that every Top 3 name must come from the list (a first version also said 'never write "none"'; removed the same day because it made Qwen2.5-3B answer "none" in 277/500 cases); P3 token cap 8192 -> 16384.
