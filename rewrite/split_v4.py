#!/usr/bin/env python3
"""Redo the train/test split after the v4 masking, changing the old split (rewrite/split.csv) as little as possible.

Rules:
  1. Two splits only, grouped by article_id (no article in both).
  2. A case is USABLE if its v4 answer is valid and its vignette is non-empty with case_presentation >= 3
     (rewrite/reports/package-v4-*_v4_check.jsonl).
  3. An article can be in test only if EVERY case in it is usable AND test-eligible as before (a main label in group
     A or B). Other articles go to train.
  4. Old test articles that still qualify stay in test. Old test articles that no longer qualify move to train.
  5. Per disease (main label), test is refilled up to its old test count and at least MIN_TEST cases, with
     qualifying train articles, chosen at random (SEED). Train cases that were used in the experiment-1 prompt
     tests (runs/exp1*/cases.jsonl) are never moved to test.
  6. Known-disease cases (relapses, complications of a known disease) may be in test; they are marked.

Outputs:
  rewrite/split_v4.csv         one row per case
  rewrite/split_v4_report.txt  per-disease counts, moves and integrity checks
"""
import collections, csv, glob, json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OLD = os.path.join(HERE, "split.csv")
OUT_CSV = os.path.join(HERE, "split_v4.csv")
OUT_REPORT = os.path.join(HERE, "split_v4_report.txt")
SEED = 20261202
MIN_TEST = 4


def main():
    old = {r["case_id"]: r for r in csv.DictReader(open(OLD, encoding="utf-8"))}
    v4 = {}
    for f in sorted(glob.glob(os.path.join(HERE, "reports", "package-v4-*_v4_check.jsonl"))):
        if "selftest" in f:
            continue
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            v4[r["case_id"]] = r
    missing = set(old) - set(v4)
    assert not missing, f"{len(missing)} cases have no v4 check record"

    def usable(c):
        r = v4[c]
        return r["valid"] and r["words"] > 0 and r["rubric"]["case_presentation"] in (3, 4, 5)

    used_in_exp1 = set()
    for f in glob.glob(os.path.join(ROOT, "runs", "exp1*", "cases.jsonl")):
        used_in_exp1 |= {json.loads(l)["case_id"] for l in open(f, encoding="utf-8")}

    by_art = collections.defaultdict(list)
    for c, r in old.items():
        by_art[r["article_id"]].append(c)
    main_of = {c: (r["main_diseases"] or r["diseases"]).split(";")[0] for c, r in old.items()}
    art_ok = {a: all(usable(c) and old[c]["test_eligible_rule"] == "True" for c in cs) for a, cs in by_art.items()}
    art_old_test = {a for a, cs in by_art.items() if old[cs[0]]["split"] == "test"}

    test_arts = {a for a in art_old_test if art_ok[a]}
    old_test_n = collections.Counter(main_of[c] for a in art_old_test for c in by_art[a])

    def test_n(d):
        return sum(1 for a in test_arts for c in by_art[a] if main_of[c] == d)

    rng = random.Random(SEED)
    added = []
    for d in sorted(old_test_n, key=lambda x: (old_test_n[x], x)):
        target = max(MIN_TEST, old_test_n[d])
        pool = sorted(a for a, cs in by_art.items()
                      if a not in test_arts and art_ok[a] and not (set(cs) & used_in_exp1)
                      and any(main_of[c] == d for c in cs))
        rng.shuffle(pool)
        for a in pool:
            if test_n(d) >= target:
                break
            test_arts.add(a)
            added.append((d, a))

    # write split_v4.csv
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "article_id", "split", "old_split", "move", "usable", "case_presentation", "words",
                    "case_type", "main_diseases", "diseases", "roles", "groups"])
        for c in sorted(old):
            r, v = old[c], v4[c]
            sp = "test" if r["article_id"] in test_arts else "train"
            move = "stay" if sp == r["split"] else f"{r['split']}->{sp}"
            w.writerow([c, r["article_id"], sp, r["split"], move, usable(c), v["rubric"]["case_presentation"],
                        v["words"], v["case_type"], r["main_diseases"], r["diseases"], r["roles"], r["groups"]])

    # integrity checks
    rows = list(csv.DictReader(open(OUT_CSV, encoding="utf-8")))
    test = [r for r in rows if r["split"] == "test"]
    train = [r for r in rows if r["split"] == "train"]
    assert not ({r["article_id"] for r in test} & {r["article_id"] for r in train}), "article in both splits"
    assert all(r["usable"] == "True" for r in test), "unusable case in test"
    assert all(old[r["case_id"]]["test_eligible_rule"] == "True" for r in test), "non-eligible case in test"
    assert not ({r["case_id"] for r in rows if r["move"] == "train->test"} & used_in_exp1), "exp1 case moved to test"
    per = collections.defaultdict(lambda: [0, 0, 0])
    for r in rows:
        d = main_of[r["case_id"]]
        per[d][0 if r["split"] == "train" else 1] += 1
        per[d][2] += r["split"] == "test" and r["usable"] == "True"
    short = [d for d in old_test_n if per[d][1] < MIN_TEST]

    moves = collections.Counter(r["move"] for r in rows)
    lines = [
        f"Train/test split v4 (from rewrite/split.csv, SEED={SEED}, grouped by article_id)",
        f"  train: {len(train):4d} cases | test: {len(test):4d} cases | total {len(rows)}",
        f"  usable cases: {sum(r['usable'] == 'True' for r in rows)} (train {sum(r['usable'] == 'True' for r in train)}, test {len(test)})",
        f"  moves: " + ", ".join(f"{k} {v}" for k, v in sorted(moves.items())),
        f"  known_disease cases in test: {sum(r['case_type'] == 'known_disease' for r in test)}",
        f"  train cases used in exp1 prompt tests (never moved to test): {len(used_in_exp1)}",
        "",
        "Checks:",
        "  ok  no article in both splits",
        "  ok  every test case is usable (valid v4, non-empty, case_presentation >= 3)",
        "  ok  every test case has a main label in group A or B",
        "  ok  no exp1 prompt-test case moved to test",
        f"  {'ok ' if not short else 'LOW'} diseases with < {MIN_TEST} test cases: {short or 'none'}",
        "",
        f"{'disease (main label)':26s} {'old test':>8s} {'train':>6s} {'test':>5s} {'test%':>6s}",
    ]
    for d in sorted(per, key=str.lower):
        tr, te, _ = per[d]
        lines.append(f"{d:26s} {old_test_n.get(d, 0):8d} {tr:6d} {te:5d} {100 * te / (tr + te):5.1f}%")
    lines += ["", "Articles added to test:"] + [f"  {d}: {a}" for d, a in added]
    report = "\n".join(lines) + "\n"
    open(OUT_REPORT, "w", encoding="utf-8").write(report)
    print(report)


if __name__ == "__main__":
    main()
