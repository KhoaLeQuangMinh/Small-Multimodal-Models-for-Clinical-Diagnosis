#!/usr/bin/env python3
"""Create the FINAL, locked train / validation / test split from rewrite/split_v4.csv.

Rules:
  1. Test is taken unchanged from split_v4.csv (244 cases).
  2. Validation is carved out of split_v4 train, grouped by article_id, with the same eligibility rules as test:
     every case of the article is usable (valid v4, non-empty vignette, case_presentation >= 3) and has a main label
     in group A or B (test_eligible_rule in split.csv).
  3. Per disease (main label), validation gets round(VAL_FRAC x usable train cases), at least MIN_VAL, chosen at
     random (SEED), rarest diseases first. Everything else stays train.
  4. The split is LOCKED: the script refuses to overwrite split_final.csv, writes its SHA-256 into the report, and
     makes the file read-only.

Outputs:
  rewrite/split_final.csv          one row per case: split in {train, val, test}
  rewrite/split_final_report.txt   counts per disease, checks, checksum
"""
import collections, csv, hashlib, os, random, stat, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "split_v4.csv")
OLD = os.path.join(HERE, "split.csv")
OUT_CSV = os.path.join(HERE, "split_final.csv")
OUT_REPORT = os.path.join(HERE, "split_final_report.txt")
SEED = 20261203
VAL_TOTAL = 150
MIN_VAL = 3


def main():
    if os.path.exists(OUT_CSV):
        sys.exit(f"{OUT_CSV} already exists and is locked. Delete it on purpose if you really want a new split.")
    rows = {r["case_id"]: r for r in csv.DictReader(open(SRC, encoding="utf-8"))}
    eligible = {r["case_id"]: r["test_eligible_rule"] == "True" for r in csv.DictReader(open(OLD, encoding="utf-8"))}
    main_of = {c: (r["main_diseases"] or r["diseases"]).split(";")[0] for c, r in rows.items()}
    usable = lambda c: rows[c]["usable"] == "True"

    by_art = collections.defaultdict(list)
    for c, r in rows.items():
        by_art[r["article_id"]].append(c)
    train_arts = [a for a, cs in by_art.items() if rows[cs[0]]["split"] == "train"]
    ok = {a: all(usable(c) and eligible[c] for c in by_art[a]) for a in train_arts}

    usable_train = collections.Counter(main_of[c] for a in train_arts for c in by_art[a] if usable(c))
    frac = VAL_TOTAL / sum(usable_train.values())
    target = {d: max(MIN_VAL, round(frac * n)) for d, n in usable_train.items()}

    rng = random.Random(SEED)
    val_arts = set()
    count = lambda d: sum(1 for a in val_arts for c in by_art[a] if main_of[c] == d)
    for d in sorted(target, key=lambda x: (usable_train[x], x)):
        pool = sorted(a for a in train_arts if ok[a] and a not in val_arts and any(main_of[c] == d for c in by_art[a]))
        rng.shuffle(pool)
        for a in pool:
            if count(d) >= target[d]:
                break
            val_arts.add(a)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "article_id", "split", "usable", "case_presentation", "words", "case_type",
                    "main_diseases", "diseases", "roles", "groups"])
        for c in sorted(rows):
            r = rows[c]
            sp = "test" if r["split"] == "test" else ("val" if r["article_id"] in val_arts else "train")
            w.writerow([c, r["article_id"], sp, r["usable"], r["case_presentation"], r["words"], r["case_type"],
                        r["main_diseases"], r["diseases"], r["roles"], r["groups"]])

    # checks
    out = list(csv.DictReader(open(OUT_CSV, encoding="utf-8")))
    arts = collections.defaultdict(set)
    for r in out:
        arts[r["split"]].add(r["article_id"])
    assert not (arts["train"] & arts["val"]) and not (arts["train"] & arts["test"]) and not (arts["val"] & arts["test"]), "article in two splits"
    assert [r["case_id"] for r in out if r["split"] == "test"] == sorted(c for c, r in rows.items() if r["split"] == "test"), "test changed"
    for s in ("val", "test"):
        assert all(r["usable"] == "True" and eligible[r["case_id"]] for r in out if r["split"] == s), f"ineligible case in {s}"
    per = collections.defaultdict(collections.Counter)
    for r in out:
        per[main_of[r["case_id"]]][r["split"]] += 1
        per[main_of[r["case_id"]]][r["split"] + "_usable"] += r["usable"] == "True"
    short = [d for d in per if per[d]["val"] < MIN_VAL]

    os.chmod(OUT_CSV, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)  # read-only: the split is locked
    sha = hashlib.sha256(open(OUT_CSV, "rb").read()).hexdigest()
    n = collections.Counter(r["split"] for r in out)
    nu = collections.Counter(r["split"] for r in out if r["usable"] == "True")
    lines = [
        f"FINAL split (LOCKED) from rewrite/split_v4.csv, SEED={SEED}, grouped by article_id",
        f"  sha256 of split_final.csv: {sha}",
        f"  train: {n['train']:4d} cases ({nu['train']} usable) | {len(arts['train'])} articles",
        f"  val:   {n['val']:4d} cases ({nu['val']} usable) | {len(arts['val'])} articles",
        f"  test:  {n['test']:4d} cases ({nu['test']} usable) | {len(arts['test'])} articles (unchanged from split_v4)",
        "",
        "Checks:",
        "  ok  no article in two splits",
        "  ok  test identical to split_v4 test",
        "  ok  every val and test case is usable and has a main label in group A or B",
        f"  {'ok ' if not short else 'LOW'} diseases with < {MIN_VAL} val cases: {short or 'none'}",
        "",
        f"{'disease (main label)':26s} {'train':>6s} {'(usable)':>9s} {'val':>5s} {'test':>5s}",
    ]
    for d in sorted(per, key=str.lower):
        p = per[d]
        lines.append(f"{d:26s} {p['train']:6d} {p['train_usable']:9d} {p['val']:5d} {p['test']:5d}")
    report = "\n".join(lines) + "\n"
    open(OUT_REPORT, "w", encoding="utf-8").write(report)
    print(report)


if __name__ == "__main__":
    main()
