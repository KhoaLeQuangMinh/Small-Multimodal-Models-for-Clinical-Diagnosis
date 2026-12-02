# Frozen metrics (2026-12-02)

All runbook results are scored with this exact code. Do not edit these files; check before scoring:
`shasum -a 256 rag/score_v2.py rag/cite_check.py rag/units.py exp1/score.py rag/score_extra.py`

| File | SHA-256 (first 12) |
|---|---|
| `rag/score_v2.py` | 6ccb9380b241 |
| `rag/cite_check.py` | d5ef79e388d8 |
| `rag/units.py` | ed6be4d8ca13 |
| `exp1/score.py` | 3fcb804dbdb6 |
| `rag/score_extra.py` | 584834079b2c |

Score: `python rag/score_v2.py --norag val_norag_v2 --rag val_rag_v2 --model q35`, then `python rag/score_extra.py --runs val_norag_v2 val_rag_v2 --models q35 q25`.
