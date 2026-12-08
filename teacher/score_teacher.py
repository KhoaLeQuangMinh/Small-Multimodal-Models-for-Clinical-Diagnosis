"""The two metrics added for the teacher (docs/FINETUNING_METRICS.md, Q1.3). Reads the frozen scorer's per-case file
(runs/<run>_<tag>/scored_P2.jsonl from rag/score_v2.py) and the run's retrieval.jsonl; never changes them.

    python teacher/score_teacher.py --run teacher_pilot30 --tag teacher

[OWN] share         per trace: [OWN] tags / all source tags (CASE + T + G + OWN citations as counted by cite_check).
Followed a wrong context   cases whose top retrieved patient (T1) has another disease: share whose final = T1's disease.
Also lists the cases to read by hand.
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWN_LIMIT = 0.30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    rd = lambda *p: [json.loads(l) for l in open(os.path.join(ROOT, "runs", *p), encoding="utf-8")]
    rows = rd(f"{a.run}_{a.tag}", "scored_P2.jsonl")
    retr = {x["case_id"]: x for x in rd(a.run, "retrieval.jsonl")}
    n = len(rows)

    own = {}
    for r in rows:
        c = r["citations"]
        tags = len(c["case"]) + len(c["rag"]) + c["own"]
        own[r["case_id"]] = c["own"] / tags if tags else 0.0
    high = sorted(c for c, s in own.items() if s > OWN_LIMIT)

    wrong_t1 = [r for r in rows if not set(retr[r["case_id"]]["retrieved"][0]["gold"]) & set(r["gold"])]
    followed = [r["case_id"] for r in wrong_t1 if r["final"] in retr[r["case_id"]]["retrieved"][0]["gold"]]

    print(f"{a.run}_{a.tag} | {n} traces")
    print(f"[OWN] share: mean {sum(own.values()) / n:.0%} | traces above {OWN_LIMIT:.0%}: {len(high) / n:.0%} ({len(high)})")
    print(f"Followed a wrong context: {len(followed)}/{len(wrong_t1)} cases with a wrong T1"
          + (f" ({len(followed) / len(wrong_t1):.0%})" if wrong_t1 else ""))
    print("\nTo read by hand")
    print(f"  [OWN] above {OWN_LIMIT:.0%}: " + (", ".join(f"{c} ({own[c]:.0%})" for c in high) or "none"))
    print("  followed a wrong context: " + (", ".join(followed) or "none"))
    print("  wrong diagnosis: " + (", ".join(f"{r['case_id']} (gold {'/'.join(r['gold'])}, said {r['final']})"
                                            for r in rows if not r["correct"]) or "none"))


if __name__ == "__main__":
    main()
