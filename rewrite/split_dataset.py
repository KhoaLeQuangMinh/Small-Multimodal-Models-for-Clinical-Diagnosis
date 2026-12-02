#!/usr/bin/env python3
"""Create a deterministic, stratified article-level train/test split (no val).

Rules:
  1. Only two splits: `train` and `test`.
  2. Split strictly by `article_id` (zero article leakage between train and test).
  3. Any article containing a Group C-only case or a secondary-only case goes to `train`.
     Every `test` case has at least one `main` label in Group A or B.
  4. Stratified by rarest `main` A/B disease (~20% of each disease's total cases, minimum 4)
     with image balance so every disease with >= 2 eligible image cases has images in both splits.

Outputs:
  rewrite/split.csv          one row per case (1,177 rows)
  rewrite/split_report.txt   per-disease counts and integrity checks
"""
import collections
import csv
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "Main_Pipeline")
LABELS = os.path.join(MAIN, "llm_check", "final_labels.jsonl")
IMAGES = os.path.join(MAIN, "images_filter", "images_final.jsonl")
OUT_CSV = os.path.join(HERE, "split.csv")
OUT_REPORT = os.path.join(HERE, "split_report.txt")

SEED = 20261201
TEST_RATIO = 0.20
MIN_TEST_PER_DISEASE = 4
MIN_TRAIN_PURE_CASES = 4


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def main():
    rows = read_jsonl(LABELS)
    imgs = {r["case_id"]: r["n_kept"] for r in read_jsonl(IMAGES)}

    by_case = collections.defaultdict(list)
    by_art_cases = collections.defaultdict(list)
    for r in rows:
        by_case[r["case_id"]].append(r)
        if r["case_id"] not in by_art_cases[r["article_id"]]:
            by_art_cases[r["article_id"]].append(r["case_id"])

    def is_case_test_eligible(cid):
        return any(r["role"] == "main" and r["group"] in ("A", "B") for r in by_case[cid])

    pure_arts = sorted(
        aid for aid, cids in by_art_cases.items()
        if all(is_case_test_eligible(c) for c in cids)
    )
    tot_d = collections.Counter(r["disease"] for r in rows)
    pure_d_freq = collections.Counter(
        r["disease"]
        for a in pure_arts
        for c in by_art_cases[a]
        for r in by_case[c]
        if r["role"] == "main" and r["group"] in ("A", "B")
    )

    art_primary = {}
    for a in pure_arts:
        ds = {
            r["disease"]
            for c in by_art_cases[a]
            for r in by_case[c]
            if r["role"] == "main" and r["group"] in ("A", "B")
        }
        art_primary[a] = min(ds, key=lambda d: (pure_d_freq[d], d))

    rng = random.Random(SEED)
    by_prim = collections.defaultdict(list)
    for a in pure_arts:
        by_prim[art_primary[a]].append(a)

    test_arts = set()
    for d in sorted(by_prim, key=lambda x: (pure_d_freq[x], x)):
        pool = list(by_prim[d])
        rng.shuffle(pool)
        pool_cases = sum(len(by_art_cases[a]) for a in pool)
        target_cases = min(
            max(MIN_TEST_PER_DISEASE, round(TEST_RATIO * tot_d[d])),
            max(MIN_TEST_PER_DISEASE, pool_cases - MIN_TRAIN_PURE_CASES),
        )

        cur_cases = sum(
            len(by_art_cases[a])
            for a in test_arts
            if any(r["disease"] == d for c in by_art_cases[a] for r in by_case[c])
        )
        cur_img = sum(
            1
            for a in test_arts
            for c in by_art_cases[a]
            if imgs.get(c, 0) > 0 and any(r["disease"] == d for r in by_case[c])
        )

        with_img = [a for a in pool if any(imgs.get(c, 0) > 0 for c in by_art_cases[a])]
        without_img = [a for a in pool if a not in set(with_img)]
        if len(with_img) >= 2 and cur_img == 0:
            rest = with_img[1:] + without_img
            rng.shuffle(rest)
            ordered = [with_img[0]] + rest
        else:
            ordered = pool

        for a in ordered:
            if cur_cases >= target_cases:
                break
            test_arts.add(a)
            cur_cases += sum(
                1 for c in by_art_cases[a]
                if any(r["disease"] == d for r in by_case[c])
            )

    # Write split.csv
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "case_id", "article_id", "split", "test_eligible_rule",
            "diseases", "main_diseases", "groups", "roles", "n_kept_images",
        ])
        for cid in sorted(by_case):
            c_rows = sorted(by_case[cid], key=lambda r: (r["role"] != "main", r["disease"]))
            aid = c_rows[0]["article_id"]
            split = "test" if aid in test_arts else "train"
            w.writerow([
                cid,
                aid,
                split,
                is_case_test_eligible(cid),
                ";".join(r["disease"] for r in c_rows),
                ";".join(r["disease"] for r in c_rows if r["role"] == "main"),
                ";".join(r["group"] for r in c_rows),
                ";".join(r["role"] for r in c_rows),
                imgs.get(cid, 0),
            ])

    # Integrity checks
    train_arts = set(by_art_cases) - test_arts
    assert not (train_arts & test_arts), "Article overlap between train and test!"
    test_cases = {c for a in test_arts for c in by_art_cases[a]}
    train_cases = set(by_case) - test_cases
    assert len(train_cases) + len(test_cases) == len(by_case)
    assert all(is_case_test_eligible(c) for c in test_cases), "Non-eligible case in test!"

    # Write report
    lines = [
        f"Train/test split (SEED={SEED}, grouped by article_id)",
        f"  train: {len(train_cases):4d} cases across {len(train_arts):4d} articles",
        f"  test:  {len(test_cases):4d} cases across {len(test_arts):4d} articles",
        f"  total: {len(by_case):4d} cases across {len(by_art_cases):4d} articles",
        "",
        "Checks:",
        "  ok  article overlap between train and test: 0",
        "  ok  Group C-only or secondary-only cases in test: 0",
        f"  ok  all {len(by_case)} cases assigned to train or test",
        "",
        f"{'disease':28s} {'train':>6s} {'test':>6s} {'test%':>6s} {'tr_img':>6s} {'te_img':>6s}",
    ]
    for d in sorted(tot_d):
        tr_c = {c for c in train_cases if any(r["disease"] == d for r in by_case[c])}
        te_c = {c for c in test_cases if any(r["disease"] == d for r in by_case[c])}
        tr_i = sum(1 for c in tr_c if imgs.get(c, 0) > 0)
        te_i = sum(1 for c in te_c if imgs.get(c, 0) > 0)
        pct = 100.0 * len(te_c) / (len(tr_c) + len(te_c))
        lines.append(f"{d:28s} {len(tr_c):6d} {len(te_c):6d} {pct:5.1f}% {tr_i:6d} {te_i:6d}")

    report = "\n".join(lines) + "\n"
    with open(OUT_REPORT, "w", encoding="utf-8") as fh:
        fh.write(report)
    print(report)
    print(f"wrote {OUT_CSV}")
    print(f"wrote {OUT_REPORT}")


if __name__ == "__main__":
    main()
