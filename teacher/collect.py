"""Collect a teacher package's replies into the output file the frozen scorer reads.

    python teacher/collect.py --package ~/Downloads/teacher/package-teacher-pilot30 --run teacher_pilot30 --tag teacher

-> runs/<run>_<tag>/outputs/outputs_P2.jsonl  ({case_id, prompt, reply, out_tokens, finish_reason}, as exp2/run_gen.py)
   runs/<run>_<tag>/collect_manifest.json    (package path, model name from MODEL.txt, sha256 of every reply)
Refuses if a case has no reply, a reply has no case, or the package's case files differ from runs/<run>/requests_P2.jsonl.
"""
import argparse, hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True, nargs="+", help="one or more packages that together hold the run")
    ap.add_argument("--run", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--partial", help="name of a new subset run folder: collect only the cases answered so far")
    a = ap.parse_args()
    reqs = [json.loads(l) for l in open(os.path.join(ROOT, "runs", a.run, "requests_P2.jsonl"), encoding="utf-8")]
    byid = {r["case_id"]: r for r in reqs}
    replies, models, where = {}, {}, {}
    for pkg in map(os.path.expanduser, a.package):
        for f in sorted(os.listdir(os.path.join(pkg, "cases"))):   # every case file must be exactly the built prompt
            if not f.endswith(".txt"):
                continue
            cid = f.split("_", 1)[1][:-4]
            system, user = (m["content"] for m in byid[cid]["messages"])
            text = open(os.path.join(pkg, "cases", f), encoding="utf-8").read()
            assert text == f"=== SYSTEM ===\n{system}\n\n=== USER ===\n{user}\n", f"case file differs: {pkg} {cid}"
            assert cid not in where, f"{cid} is in two packages"
            where[cid] = pkg
        resp = os.path.join(pkg, "responses_1")
        models[pkg] = open(os.path.join(resp, "MODEL.txt"), encoding="utf-8").read().strip()
        for f in os.listdir(resp):
            if f.endswith(".txt") and f != "MODEL.txt":
                assert where.get(f[:-4]) == pkg, f"reply without a case in its package: {pkg} {f}"
                replies[f[:-4]] = open(os.path.join(resp, f), encoding="utf-8").read()
    ids = [r["case_id"] for r in reqs]
    if a.partial:   # check a run in progress: a subset request folder holding only the answered cases
        ids = [c for c in ids if c in replies]
        sub = os.path.join(ROOT, "runs", a.partial)
        if os.path.exists(sub):
            raise SystemExit(f"{sub} exists; not overwriting")
        os.makedirs(sub)
        for fn in ("cases.jsonl", "requests_P2.jsonl", "retrieval.jsonl", "cards.jsonl"):
            rows = [json.loads(l) for l in open(os.path.join(ROOT, "runs", a.run, fn), encoding="utf-8")]
            with open(os.path.join(sub, fn), "w", encoding="utf-8") as f:
                f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows if x["case_id"] in set(ids))
        a.run = a.partial
    missing, extra = sorted(set(ids) - set(replies)), sorted(set(replies) - set(ids))
    if missing or extra or any(not replies[c].strip() for c in ids):
        raise SystemExit(f"missing {missing} | extra {extra} | empty {[c for c in ids if c in replies and not replies[c].strip()]}")
    out = os.path.join(ROOT, "runs", f"{a.run}_{a.tag}", "outputs")
    if os.path.exists(os.path.join(out, "outputs_P2.jsonl")):
        raise SystemExit(f"{out}/outputs_P2.jsonl exists; not overwriting")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "outputs_P2.jsonl"), "w", encoding="utf-8") as f:
        for c in ids:
            f.write(json.dumps({"case_id": c, "prompt": "P2", "reply": replies[c].strip(), "out_tokens": None,
                                "finish_reason": "stop"}, ensure_ascii=False) + "\n")
    json.dump({"packages": models, "n": len(ids), "package_of": where,
               "reply_sha256": {c: hashlib.sha256(replies[c].encode()).hexdigest() for c in ids}},
              open(os.path.join(os.path.dirname(out), "collect_manifest.json"), "w"), indent=1)
    print(f"collected {len(ids)} replies -> {out}/outputs_P2.jsonl (MODEL.txt: {set(models.values())})")


if __name__ == "__main__":
    main()
