"""Build requests: BM25 top-k training patients in the "Retrieved context" block (k=0: no RAG).

    python rag/build_rag_requests.py --part val --out val_norag_v2 --k 0   # no RAG, same cases and case text
    python rag/build_rag_requests.py --part val --out val_rag_v2 --k 2     # RAG v1 retrieval, numbered lines

Query: the patient's masked v4 vignette + kept captions (data/cases_final.jsonl).
Library: data/rag_library_v1.jsonl (train patients only); BM25 over each entry's index_text.
A query never retrieves its own article. The context shows each retrieved patient's "block" as [T1], [T2], ...
The case is shown as numbered lines S1.. (and image descriptions C1..), built by rag/units.py, so the model can cite
[CASE->S3: "..."]. Prompts come from --prompts (default prompts/v2). With --k 0 and --k 2 the requests differ only in
the context block.

Writes runs/<out>/cases.jsonl, runs/<out>/requests_P0..P3.jsonl and runs/<out>/retrieval.jsonl
(per query: rank, case_id, BM25 score, gold of each retrieved patient).
"""
import argparse, collections, json, math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT_FILES = {"P0": "P0_direct.txt", "P1": "P1_structured_notags.txt",
                "P2": "P2_structured.txt", "P3": "P3_thinking.txt"}
sys.path.insert(0, os.path.join(ROOT, "rag"))
from units import user_message  # noqa: E402
STOP = set("the a an of and or in on at to was were with for by from as is are be been had has have this that which "
           "patient patients he she his her him who no not".split())


def tok(t):
    return [w for w in re.findall(r"[a-z][a-z0-9\-]+", t.lower()) if w not in STOP and len(w) > 2]


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.ids = list(docs)
        self.toks = {c: tok(t) for c, t in docs.items()}
        self.tf = {c: collections.Counter(t) for c, t in self.toks.items()}
        n = len(docs)
        self.avg = sum(map(len, self.toks.values())) / n
        df = collections.Counter(w for t in self.toks.values() for w in set(t))
        self.idf = {w: math.log(1 + (n - d + .5) / (d + .5)) for w, d in df.items()}
        self.k1, self.b = k1, b

    def rank(self, query):
        q = set(tok(query))
        scored = []
        for c in self.ids:
            tf, L = self.tf[c], len(self.toks[c])
            s = sum(self.idf[w] * tf[w] * (self.k1 + 1) / (tf[w] + self.k1 * (1 - self.b + self.b * L / self.avg))
                    for w in q if w in tf)
            scored.append((s, c))
        return sorted(scored, key=lambda x: (-x[0], x[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="val", choices=["train", "val", "test"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=2, help="number of retrieved patients; 0 = no RAG")
    ap.add_argument("--prompts", default="prompts/v2", help="prompt folder (prompts/test = the first runs)")
    a = ap.parse_args()
    out = os.path.join(ROOT, "runs", a.out)
    os.makedirs(out, exist_ok=True)

    recs = [json.loads(l) for l in open(os.path.join(ROOT, "data", "cases_final.jsonl"), encoding="utf-8")]
    lib = {x["case_id"]: x for x in map(json.loads, open(os.path.join(ROOT, "data", "rag_library_v1.jsonl"), encoding="utf-8"))}
    bm25 = BM25({c: x["index_text"] for c, x in lib.items()})
    diseases = sorted({d for r in recs for l in r["labels"] for d in [l["disease"]]}, key=str.lower)
    disease_block = "\n".join(f"- {d}" for d in diseases)
    pdir = os.path.join(ROOT, a.prompts)
    systems = {p: open(os.path.join(pdir, f), encoding="utf-8").read().strip().replace("{DISEASES}", disease_block)
               for p, f in PROMPT_FILES.items() if os.path.exists(os.path.join(pdir, f))}

    queries = [r for r in recs if r["split"] == a.part and r["usable"]]
    cases, reqs, retr = [], collections.defaultdict(list), []
    for r in sorted(queries, key=lambda x: x["case_id"]):
        case = {"case_id": r["case_id"], "article_id": r["article_id"], "split": r["split"],
                "main": [l["disease"] for l in r["labels"] if l["role"] == "main"],
                "secondary": [l["disease"] for l in r["labels"] if l["role"] == "secondary"],
                "case_prompt": r["vignette"]["text"], "captions": r["vignette"]["captions"]}
        query = (case["case_prompt"] + " " + " ".join(case["captions"])).strip()
        top = [(s, c) for s, c in bm25.rank(query) if lib[c]["article_id"] != r["article_id"]][:a.k]
        context = "\n\n".join(f"[T{i}] {lib[c]['block']}" for i, (s, c) in enumerate(top, 1)) or None
        cases.append(case)
        retr.append({"case_id": r["case_id"], "gold": r["gold"],
                     "retrieved": [{"rank": i, "case_id": c, "score": round(s, 3), "gold": lib[c]["gold"]}
                                   for i, (s, c) in enumerate(top, 1)]})
        for p, system in systems.items():
            reqs[p].append({"case_id": r["case_id"], "messages": [{"role": "system", "content": system},
                                                                  {"role": "user", "content": user_message(
                                                                      case["case_prompt"], case["captions"], context)}]})

    with open(os.path.join(out, "cases.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in cases)
    with open(os.path.join(out, "retrieval.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in retr)
    for p, rs in reqs.items():
        with open(os.path.join(out, f"requests_{p}.jsonl"), "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rs)
    hit = lambda k: sum(any(set(x["gold"]) & set(y["gold"]) for y in x["retrieved"][:k]) for x in retr) / len(retr)
    print(f"{len(cases)} {a.part} queries, library {len(lib)} train patients, k={a.k}, prompts {a.prompts} "
          f"({', '.join(systems)}) -> {out}")
    if a.k:
        print(f"retrieval: Hit@1 {hit(1):.2f}  Hit@{a.k} {hit(a.k):.2f}")


if __name__ == "__main__":
    main()
