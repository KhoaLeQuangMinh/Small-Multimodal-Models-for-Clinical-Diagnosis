"""Stage 1 (no LLM): retriever comparison R1-R6 and the retriever choice R*.

    python exp2/retrieval.py prepare     # runs/exp2/embed_inputs.jsonl (texts to embed on blackwell)
    python exp2/retrieval.py rank        # needs runs/exp2/emb/{bioclinical,qwen3emb}.npz; --only-bm25 for a BM25-only check

Queries: the 150 validation cases (reported) and the 694 usable train patients, each searching the library without
its own article (leave-one-article-out; used to choose). A query is always a masked case; the library side is the
library's index_text (masked case, or the original text for the 89 patients without a usable masked case).
Relevant = the library patient shares a gold disease with the query.

Writes runs/exp2/: rank_<retriever>_val.jsonl (full ranking), retrieval_metrics.json, cards_choice_val.jsonl, and the
retriever / card-matcher choices in decisions.json. Rules (docs/RAG_EXPERIMENT_PLAN.md): R* = highest train MRR@10,
but a simpler retriever within 0.01 wins (BM25 < one embedder < hybrid); the hybrid uses the embedder with the
higher train MRR@10; the case-card matcher with the most correct cards in the top 3 wins, ties -> simpler.
"""
import argparse, collections, json, os, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CARDS, EMBED_INPUTS, EXP, HYBRID_WEIGHTS, LIBRARY, N_CARDS, RRF_K, TOP_SAVE_TRAIN, VOTE_TOP,  # noqa: E402
                    card_text, load_records, query_text, read_jsonl, sha256, train_queries, val_records, verify_setup,
                    write_json, write_jsonl)
from build_rag_requests import BM25  # noqa: E402  (the same BM25 as RAG v1)

EMB = os.path.join(EXP, "emb")
EMBEDDER_NAMES = ("bioclinical", "neuml", "qwen3emb")
SIMPLICITY = {"bm25": 0, "bioclinical": 1, "neuml": 1, "qwen3emb": 1}          # hybrids: 2
MATCHER_SIMPLICITY = {"sim_bm25": 0, "sim_bioclinical": 1, "sim_neuml": 1, "sim_qwen3emb": 2}   # by model size
KS = (1, 2, 3, 5, 10)


def load_library():
    lib = read_jsonl(LIBRARY)
    return {x["case_id"]: x for x in lib}


def prepare():
    recs, lib = load_records(), load_library()
    rows = [{"id": c, "role": "lib", "text": x["index_text"]} for c, x in sorted(lib.items())]
    rows += [{"id": r["case_id"], "role": "query", "text": query_text(r)} for r in val_records(recs) + train_queries(recs)]
    rows += [{"id": c["disease"], "role": "card", "text": card_text(c)} for c in read_jsonl(CARDS)]
    write_jsonl(EMBED_INPUTS, rows)
    print(f"{EMBED_INPUTS}: {collections.Counter(r['role'] for r in rows)} sha256 {sha256(EMBED_INPUTS)[:12]}")


def ranked(scores, ids):
    """ids sorted by score (high first), ties by id: the same order rule as BM25.rank"""
    return sorted(zip(ids, scores), key=lambda t: (-t[1], t[0]))


class Retrievers:
    def __init__(self, lib, recs, only_bm25=False):
        self.lib, self.ids = lib, sorted(lib)
        self.art = {c: x["article_id"] for c, x in lib.items()}
        self.bm25 = BM25({c: x["index_text"] for c, x in lib.items()})
        self.emb, self.cache = {}, {}
        if not only_bm25:
            in_sha = sha256(EMBED_INPUTS)
            for name in EMBEDDER_NAMES:
                npz, man = os.path.join(EMB, f"{name}.npz"), os.path.join(EMB, f"{name}.manifest.json")
                if not (os.path.exists(npz) and os.path.exists(man)):
                    raise SystemExit(f"missing embeddings {npz}: run exp2/embed.py {name} on blackwell and sync down")
                m = json.load(open(man))
                if m["inputs"]["sha256"] != in_sha or m["inputs"]["limit"] or m["output_sha256"] != sha256(npz):
                    raise SystemExit(f"{npz} was not made from the current {EMBED_INPUTS} (or is a test file)")
                z = np.load(npz)
                lib_ids = list(z["lib_ids"])
                assert lib_ids == self.ids, f"{name}: library ids differ from the library file"
                self.emb[name] = {"lib": z["lib"], "q": dict(zip(z["query_patient_ids"], z["query_patient"])),
                                  "qc": dict(zip(z["query_card_ids"], z["query_card"])),
                                  "card": z["card"], "card_ids": list(z["card_ids"])}

    def full(self, name, r):
        """full ranking [(lib id, score)] for query record r, own article excluded (computed once, then cached)"""
        key = (name, r["case_id"])
        if key not in self.cache:
            if name == "bm25":
                out = [(c, s) for s, c in self.bm25.rank(query_text(r))]
            else:
                e = self.emb[name]
                out = ranked((e["lib"] @ e["q"][r["case_id"]]).tolist(), self.ids)
            self.cache[key] = [(c, s) for c, s in out if self.art[c] != r["article_id"]]
        return self.cache[key]

    def hybrid(self, emb_name, w, r):
        rb = {c: i for i, (c, _) in enumerate(self.full("bm25", r), 1)}
        re_ = {c: i for i, (c, _) in enumerate(self.full(emb_name, r), 1)}
        return ranked([w / (RRF_K + rb[c]) + (1 - w) / (RRF_K + re_[c]) for c in rb], list(rb))


def metrics(rankings, gold, lib):
    """rankings {query id: [(lib id, score)]} -> Hit@k, MRR@10, P@1, P@2"""
    rel = {q: [bool(set(lib[c]["gold"]) & set(gold[q])) for c, _ in rk[:10]] for q, rk in rankings.items()}
    n = len(rel)
    m = {f"Hit@{k}": sum(any(v[:k]) for v in rel.values()) / n for k in KS}
    m["MRR@10"] = sum(next((1 / (i + 1) for i, x in enumerate(v) if x), 0.0) for v in rel.values()) / n
    for k in (1, 2):
        m[f"P@{k}"] = sum(sum(v[:k]) / k for v in rel.values()) / n
    return {k: round(v, 4) for k, v in m.items()}


def diverse(rk, lib, k=3):
    shown, out = set(), []
    for c, s in rk:
        if not set(lib[c]["gold"]) & shown:
            out.append((c, s))
            shown |= set(lib[c]["gold"])
            if len(out) == k:
                break
    return out


def vote(rk, lib, top=VOTE_TOP, n=N_CARDS):
    score = collections.Counter()
    for i, (c, _) in enumerate(rk[:top], 1):
        for d in lib[c]["gold"]:
            score[d] += 1 / i
    return [d for d, _ in sorted(score.items(), key=lambda t: (-t[1], t[0].lower()))][:n]


def rank_stage(only_bm25):
    recs, lib = load_records(), load_library()
    val, train = val_records(recs), train_queries(recs)
    for r in val:
        assert r["gold"] == ([l["disease"] for l in r["labels"] if l["role"] == "main"]
                             or [l["disease"] for l in r["labels"] if l["role"] == "secondary"]), r["case_id"]
    gold = {r["case_id"]: r["gold"] for r in val + train}
    R = Retrievers(lib, recs, only_bm25)
    names = ["bm25"] + ([] if only_bm25 else list(EMBEDDER_NAMES))
    rank_val, rank_train, res = {}, {}, {}
    for name in names:
        rank_val[name] = {r["case_id"]: R.full(name, r) for r in val}
        rank_train[name] = {r["case_id"]: R.full(name, r)[:TOP_SAVE_TRAIN] for r in train}
        print(f"ranked {name}", flush=True)
    if not only_bm25:
        best_emb = max(EMBEDDER_NAMES, key=lambda e: (metrics(rank_train[e], gold, lib)["MRR@10"], -SIMPLICITY[e], e))
        for w in HYBRID_WEIGHTS:
            name = f"hybrid_{best_emb}_w{w}"
            rank_val[name] = {r["case_id"]: R.hybrid(best_emb, w, r) for r in val}
            rank_train[name] = {r["case_id"]: R.hybrid(best_emb, w, r)[:TOP_SAVE_TRAIN] for r in train}
            print(f"ranked {name}", flush=True)
    for name in rank_val:
        res[name] = {"train": metrics(rank_train[name], gold, lib), "val": metrics(rank_val[name], gold, lib)}

    # R*: highest train MRR@10; a simpler retriever within 0.01 wins
    simp = {n: SIMPLICITY.get(n, 2) for n in res}
    best = max(res[n]["train"]["MRR@10"] for n in res)
    near = [n for n in res if res[n]["train"]["MRR@10"] >= best - 0.01]
    r_star = min(near, key=lambda n: (simp[n], -res[n]["train"]["MRR@10"], n))

    # R5: plain vs diverse top 3 (validation, with R*)
    def r5(pick):
        hit = dist = 0
        for q, rk in rank_val[r_star].items():
            top = pick(rk)
            hit += any(set(lib[c]["gold"]) & set(gold[q]) for c, _ in top)
            dist += len(set().union(*(set(lib[c]["gold"]) for c, _ in top)))
        return {"Hit@3": round(hit / len(val), 4), "different_diseases": round(dist / len(val), 3)}
    r5res = {"plain": r5(lambda rk: rk[:3]), "diverse": r5(lambda rk: diverse(rk, lib))}

    # R6: card choice (validation)
    cards = read_jsonl(CARDS)
    card_bm25 = BM25({c["disease"]: card_text(c) for c in cards})
    choice = []
    for r in val:
        q = r["case_id"]
        row = {"case_id": q, "vote": vote(rank_val[r_star][q], lib),
               "sim_bm25": [d for _, d in card_bm25.rank(query_text(r))][:N_CARDS]}
        for e in ([] if only_bm25 else EMBEDDER_NAMES):
            E = R.emb[e]
            row[f"sim_{e}"] = [d for d, _ in ranked((E["card"] @ E["qc"][q]).tolist(), E["card_ids"])][:N_CARDS]
        choice.append(row)
    r6 = {k: round(sum(bool(set(row[k]) & set(gold[row["case_id"]])) for row in choice) / len(val), 4)
          for k in choice[0] if k != "case_id"}
    matchers = [k for k in r6 if k.startswith("sim_")]
    top6 = max(r6[k] for k in matchers)
    card_matcher = min((k for k in matchers if r6[k] == top6), key=lambda k: MATCHER_SIMPLICITY[k])

    os.makedirs(EXP, exist_ok=True)
    tag = "_bm25only" if only_bm25 else ""
    for name, rk in rank_val.items():
        write_jsonl(os.path.join(EXP, f"rank_{name}_val{tag}.jsonl"),
                    [{"case_id": q, "ranking": [[c, round(s, 6)] for c, s in v]} for q, v in rk.items()])
    write_jsonl(os.path.join(EXP, f"cards_choice_val{tag}.jsonl"), choice)
    out = {"retrievers": res, "R_star": r_star, "rule": "max train MRR@10; simpler within 0.01 wins (bm25 < embedder < hybrid)",
           "R5": r5res, "R6": r6, "card_matcher": card_matcher,
           "n_queries": {"val": len(val), "train": len(train)},
           "inputs": {os.path.relpath(p, os.path.dirname(EXP)): sha256(p) for p in
                      [LIBRARY, CARDS] + [os.path.join(EMB, f"{e}.npz") for e in ([] if only_bm25 else EMBEDDER_NAMES)]}}
    write_json(os.path.join(EXP, f"retrieval_metrics{tag}.json"), out)
    if not only_bm25:
        dpath = os.path.join(EXP, "decisions.json")
        dec = json.load(open(dpath)) if os.path.exists(dpath) else {}
        dec["retriever"] = {"R_star": r_star, "card_matcher": card_matcher}
        write_json(dpath, dec)
    print(json.dumps({k: out[k] for k in ("R_star", "R5", "R6", "card_matcher")}, indent=1))
    for n, v in res.items():
        print(f"{n:32s} train MRR@10 {v['train']['MRR@10']:.3f} | val " + " ".join(f"{k} {x:.2f}" for k, x in v["val"].items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["prepare", "rank"])
    ap.add_argument("--only-bm25", action="store_true", help="BM25 only (no embeddings needed): a check, not the result")
    a = ap.parse_args()
    if a.step == "rank" and not a.only_bm25:
        verify_setup()
    prepare() if a.step == "prepare" else rank_stage(a.only_bm25)


if __name__ == "__main__":
    main()
