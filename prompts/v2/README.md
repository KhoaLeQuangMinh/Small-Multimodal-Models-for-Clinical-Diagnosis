# Prompts v2: traceable citations

The format the student will be trained on. `prompts/test/` (v1) stays as it was for the first runs.

## Input
- The case is numbered: `S1: ...` per sentence, `I1: ...` per image description (`rag/units.py`).
- Each retrieved patient `[T#]` has `S#` (its original case text), `I#` (image captions) and `K#` (how the diagnosis was confirmed, findings that supported it).
- Sentences are the labeller's split, with pieces cut at "(Fig." joined back.

## Output (P2)
```
Reasoning for the case:
R1. [CASE->S3: "exact words"] what it means
R2. [T1->K2: "exact words"] what it means
R3. [OWN] own knowledge
Candidates:
C1. <disease>: reasoning lines it explains / not. [source] knowledge
C2. ...
C3. ...
Final diagnosis: <disease>
```
- A citation is one source + one line + a short exact quote from that line. Reference notes `[G#]` (later) have `S#` lines only: `[G1->S2: "..."]`.
- Top 3 = C1-C3; C1 must be the final diagnosis.
- P1 is the same without tags. P0 answers directly (`Final diagnosis:` + `Top 3:`).
- All three share the same example input (one retrieved patient), using diseases outside the list.

## Checking (`rag/cite_check.py`)
- The quote is compared with the line it names: exact, or close (>= 80% of content words, same numbers, no negation lost).
- Not real: wrong line, no such line or source, or no address/quote (`[T1]`, `[G1]`, `[CASE: "..."]`).

## Build and score
```
python rag/build_library.py
python rag/build_rag_requests.py --part val --out val_norag_v2 --k 0
python rag/build_rag_requests.py --part val --out val_rag_v2 --k 2
python rag/score_v2.py --norag val_norag_v2 --rag val_rag_v2 --model q25   # outputs in runs/val_*_v2_q25/outputs
```
