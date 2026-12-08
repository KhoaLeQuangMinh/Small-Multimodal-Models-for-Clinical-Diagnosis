# Teacher prompt

`P2_teacher.txt` = `prompts/v2/P2_structured.txt` unchanged, plus one section ("YOUR REPLY IS A TEACHING EXAMPLE") before LAYOUT.

- Teacher: Claude subagents, no web, never shown the label.
- Input: the masked train case + its N4 context (2 retrieved patients + 3 cards by vote), same user message as the student.
- Training pair for the student (Qwen3-1.7B, thinking off): plain P2 system prompt + the same user message -> the teacher's reply. The teacher-only section is not in the training input.
- One run per case, no retries. The checks (docs/FINETUNING_METRICS.md, Q1) are reported after the run and the outliers are read by hand.
