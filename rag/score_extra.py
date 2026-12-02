"""Extra metrics, added after the metrics were frozen. Reads the per-case files of the frozen scorer
(runs/<run>_<model>/scored_P2.jsonl from rag/score_v2.py) and never changes them.

    python rag/score_extra.py --runs val_norag_v2 val_rag_v2 --models q35 q25

Uses CASE: share of replies with at least one [CASE->...] citation (any; and real only).
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--prompt", default="P2")
    a = ap.parse_args()
    print(f"{'run':22s}{'n':>5s}{'uses CASE (any)':>17s}{'uses CASE (real)':>18s}")
    for run in a.runs:
        for m in a.models:
            path = os.path.join(ROOT, "runs", f"{run}_{m}", f"scored_{a.prompt}.jsonl")
            if not os.path.exists(path):
                continue
            rows = [json.loads(l) for l in open(path, encoding="utf-8")]
            n = len(rows)
            anyc = sum(bool(r["citations"]["case"]) for r in rows)
            real = sum(any(c["real"] for c in r["citations"]["case"]) for r in rows)
            print(f"{run + '_' + m:22s}{n:5d}{f'{anyc / n:.0%} ({anyc})':>17s}{f'{real / n:.0%} ({real})':>18s}")


if __name__ == "__main__":
    main()
