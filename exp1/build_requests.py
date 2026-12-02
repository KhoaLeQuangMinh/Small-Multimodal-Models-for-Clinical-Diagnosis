"""Build experiment 1 inputs: the eval cases and one request file per prompt.

    python exp1/build_requests.py ~/Downloads/v1/package-pilot ~/Downloads/v1/package-1          # v1 rewrites
    python exp1/build_requests.py --out exp1_v3 rewrite/reports/package-v3-1_v3_vignettes.jsonl  # v3 vignettes
    python exp1/build_requests.py --out exp1_v4 rewrite/reports/package-v4-1_v4_vignettes.jsonl  # v4 vignettes

Inputs are v1 package folders (valid answers per rewrite/check_rewrite.py report) or v3 vignette files written by
rewrite/check_rewrite_v3.py / check_rewrite_v4.py (empty vignettes are skipped: nothing to show). Uses one split (--part, default train).
Writes runs/<out>/cases.jsonl and runs/<out>/requests_P{0..3}.jsonl ({"case_id", "messages"}).
"""
import argparse, csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROMPTS = os.path.join(ROOT, "prompts", "test")
PROMPT_FILES = {"P0": "P0_direct.txt", "P1": "P1_structured_notags.txt",
                "P2": "P2_structured.txt", "P3": "P3_thinking.txt"}


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def user_message(case):
    parts = ["Retrieved context:\n(no retrieved context for this case)", "Case:\n" + case["case_prompt"].strip()]
    if case["captions"]:
        parts.append("Image descriptions (taken before the diagnosis was made):\n"
                     + "\n".join(f"- {t}" for t in case["captions"]))
    return "\n\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="exp1")
    ap.add_argument("--split", default="split_v4.csv", help="split file in rewrite/ (old runs used split.csv)")
    ap.add_argument("--ids", help="optional file with one case_id per line: only these cases (e.g. a fixed subset)")
    ap.add_argument("--usable-only", action="store_true", help="skip cases whose split row says usable=False")
    ap.add_argument("--part", default="train", choices=["train", "val", "test"], help="which split to build (test: only at the very end)")
    a = ap.parse_args()
    OUT = os.path.join(ROOT, "runs", a.out)
    split = {r["case_id"]: r for r in csv.DictReader(open(os.path.join(ROOT, "rewrite", a.split)))}
    only = {l.strip() for l in open(a.ids) if l.strip()} if a.ids else None
    diseases = sorted({d for r in split.values() for d in r["diseases"].split(";")}, key=str.lower)

    cases = []

    def add(cid, case_prompt, captions):
        s = split[cid]
        if s["split"] != a.part or (only is not None and cid not in only) or (a.usable_only and s.get("usable") == "False"):
            return
        roles = dict(zip(s["diseases"].split(";"), s["roles"].split(";")))
        cases.append({"case_id": cid, "article_id": s["article_id"], "split": s["split"],
                      "main": [d for d, r in roles.items() if r == "main"],
                      "secondary": [d for d, r in roles.items() if r == "secondary"],
                      "case_prompt": case_prompt, "captions": captions})

    for pkg in a.inputs:
        if pkg.endswith("_vignettes.jsonl"):
            for r in read_jsonl(pkg):
                if r["case_prompt"].strip():
                    add(r["case_id"], r["case_prompt"], r["captions"])
            continue
        report = os.path.join(ROOT, "rewrite", "reports", os.path.basename(os.path.normpath(pkg)) + "_check.jsonl")
        valid = {r["case_id"] for r in read_jsonl(report) if r["valid"]}
        for cid in sorted(valid):
            j = json.load(open(os.path.join(pkg, "responses_1", cid + ".json"), encoding="utf-8"))
            add(cid, j["case_prompt"],
                [c["text"] for c in j["caption_prompts"] if c["use"] == "presentation" and c["text"].strip()])

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "cases.jsonl"), "w", encoding="utf-8") as fh:
        for c in cases:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")

    disease_block = "\n".join(f"- {d}" for d in diseases)
    for pid, fname in PROMPT_FILES.items():
        system = open(os.path.join(PROMPTS, fname), encoding="utf-8").read().strip().replace("{DISEASES}", disease_block)
        with open(os.path.join(OUT, f"requests_{pid}.jsonl"), "w", encoding="utf-8") as fh:
            for c in cases:
                msgs = [{"role": "system", "content": system}, {"role": "user", "content": user_message(c)}]
                fh.write(json.dumps({"case_id": c["case_id"], "messages": msgs}, ensure_ascii=False) + "\n")

    print(f"{len(cases)} train cases, {len(diseases)} diseases -> {OUT}")


if __name__ == "__main__":
    main()
