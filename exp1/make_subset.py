"""Pick a fixed, disease-stratified subset of usable TRAIN cases for the prompt tests.

    python exp1/make_subset.py --n 500            # -> exp1/subset_500.txt

Rules: only train cases with usable=True in rewrite/split_v4.csv; at least MIN_PER disease (main label, or the
secondary label when there is no main), or all of a disease's cases if it has fewer; the rest in proportion to
each disease's size. Fixed SEED, so the same list comes out every time.
"""
import argparse, collections, csv, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
SPLIT = os.path.join(os.path.dirname(HERE), "rewrite", "split_v4.csv")
SEED = 20261202
MIN_PER = 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(SPLIT)) if r["split"] == "train" and r["usable"] == "True"]
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["main_diseases"] or r["diseases"]).split(";")[0]].append(r["case_id"])
    rng = random.Random(SEED)
    for d in by:
        by[d].sort()
        rng.shuffle(by[d])
    take = {d: min(MIN_PER, len(cs)) for d, cs in by.items()}
    left = a.n - sum(take.values())
    rest = {d: len(cs) - take[d] for d, cs in by.items()}
    total_rest = sum(rest.values())
    for d in by:
        take[d] += int(left * rest[d] / total_rest)
    d_sorted = sorted(by, key=lambda d: -(rest[d] / total_rest * left) % 1)  # hand out rounding leftovers
    for d in d_sorted:
        if sum(take.values()) >= a.n:
            break
        if take[d] < len(by[d]):
            take[d] += 1
    ids = sorted(c for d, cs in by.items() for c in cs[:take[d]])
    out = os.path.join(HERE, f"subset_{a.n}.txt")
    open(out, "w").write("\n".join(ids) + "\n")
    print(f"{len(ids)} usable train cases -> {out}")
    for d in sorted(by, key=lambda d: -take[d]):
        print(f"  {d:26s}{take[d]:4d} of {len(by[d])}")


if __name__ == "__main__":
    main()
