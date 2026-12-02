"""Build the RAG v1 library: one entry per TRAIN patient (data/rag_library_v1.jsonl).

    python rag/build_library.py

Each entry has two texts:
  index_text   what BM25 searches: the masked v4 vignette + kept captions (original case text for the patients
               without a usable vignette). Queries are masked vignettes too.
  block        what the model sees when this patient is retrieved (the "[T#] " prefix is added at retrieval time):
                 Past patient, confirmed diagnosis: <gold>
                 Case text:            the ORIGINAL report, numbered S1, S2, ... (the labeller's sentence split, with
                                       pieces cut at "(Fig." joined back: rag/units.split_sentences; the labeller's
                                       and rewriter's sentence references are moved to these numbers); never altered
                 How the diagnosis was confirmed (case definition criteria met):
                                       K1, K2, ...: every MET criterion of the gold disease, wording copied by code from
                                       Main_Pipeline/checklists_26.md, laboratory proof first and marked, cited [S#]
                 Findings that supported the diagnosis:
                                       K#, continuing: the rewriter's diagnostic_reasoning summaries, cited [S#]
               The model cites any numbered line as [T1->S7: "..."], [T1->I1: "..."] or [T1->K2: "..."].
Criteria whose evidence is an image caption (labeller reference C#) show that caption text as I1, I2, ... after the
case text and cite it [I#]. Fallbacks: no quoted criterion -> "Diagnosis stated by the authors [S<diagnosis point>]"; criteria but no laboratory
proof -> an extra line saying no laboratory criterion of the case definition was met. Other captions are not included.

Sources: data/cases_final.jsonl, Main_Pipeline/checklists_26.md. Their SHA-256 go into data/rag_library_v1.manifest.json.
"""
import collections, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rewrite"))
sys.path.insert(0, os.path.join(ROOT, "rag"))
from units import split_sentences  # noqa: E402  (the labeller's split, abbreviation pieces joined back)
from build_rewrite import checklist_items, CHECKLISTS  # noqa: E402

CASES = os.path.join(ROOT, "data", "cases_final.jsonl")
OUT = os.path.join(ROOT, "data", "rag_library_v1.jsonl")
MANIFEST = os.path.join(ROOT, "data", "rag_library_v1.manifest.json")
VERSION = "rag-library-v1"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()


def block(r, items):
    s, old2new = split_sentences(r["source"]["case_text"])
    S = lambda n: f"S{old2new[int(n) - 1]}"  # labeller / rewriter sentence number -> number shown here
    gold = r["gold"]
    lines = [f"Past patient, confirmed diagnosis: {'; '.join(gold)}", "Case text:"]
    lines += [f"S{i}: {x}" for i, x in enumerate(s, 1)]
    crit, any_proof, captions = [], False, []

    def cite(sid, quote):
        """[S#] for sentences; evidence from an image caption is shown as I# (caption text quoted by the labeller)"""
        refs = list(dict.fromkeys(S(n) for n in re.findall(r"S(\d+)", sid)))
        if re.search(r"C\d+", sid):
            text = " ".join(quote.split())
            if text not in captions:
                captions.append(text)
            refs.append(f"I{captions.index(text) + 1}")
        return f" [{', '.join(refs)}]" if refs else ""

    for lab in r["labels"]:
        if lab["disease"] not in gold:
            continue
        for code in sorted(lab["met"], key=lambda k: (k not in lab["lab_proof_met"], k)):
            if code not in lab["quotes"] or code not in items[lab["disease"]]:
                continue
            proof = code in lab["lab_proof_met"]
            any_proof |= proof
            sid, quote = lab["quotes"][code]
            crit.append(f"- {items[lab['disease']][code]}{' (laboratory proof)' if proof else ''}{cite(sid, quote)}")
    if captions:
        lines.append("Image captions (cited below):")
        lines += [f"I{i}: {t}" for i, t in enumerate(captions, 1)]
    lines.append("How the diagnosis was confirmed (case definition criteria met):")
    if crit:
        lines += crit
        if not any_proof:
            lines.append("- No laboratory criterion of the case definition was met in the report.")
    else:
        dp = r["rewrite"]["diagnosis_point"]
        lines.append(f"- Diagnosis stated by the authors{f' [{S(dp)}]' if dp else ''}.")
    finds = [f"- {it['summary']} [{S(it['s'])}]" for it in r["rewrite"]["diagnostic_reasoning"] if it["disease"] in gold]
    lines.append("Findings that supported the diagnosis:")
    lines += finds
    k = iter(range(1, len(lines) + 1))
    lines = [f"K{next(k)}: {x[2:]}" if x.startswith("- ") else x for x in lines]  # number the K lines
    kind = "lab_proof" if any_proof else ("criteria_no_lab" if crit else "stated_by_authors")
    return "\n".join(lines), len(s), kind, len(crit), len(finds), len(captions)


def main():
    items = checklist_items()
    recs = [json.loads(l) for l in open(CASES, encoding="utf-8")]
    train = [r for r in recs if r["split"] == "train"]
    counts = collections.Counter()
    with open(OUT, "w", encoding="utf-8") as fh:
        for r in sorted(train, key=lambda x: x["case_id"]):
            text, n_sent, kind, n_crit, n_find, n_caps = block(r, items)
            index_text = (r["vignette"]["text"] + " " + " ".join(r["vignette"]["captions"])).strip() if r["usable"] \
                else r["source"]["case_text"]
            fh.write(json.dumps({
                "case_id": r["case_id"], "article_id": r["article_id"], "gold": r["gold"],
                "index_from": "vignette" if r["usable"] else "original_text",
                "index_text": index_text,
                "block": text,
                "meta": {"n_sentences": n_sent, "n_captions": n_caps, "block_words": len(text.split()), "confirmation": kind,
                         "n_criteria": n_crit, "n_findings": n_find,
                         "groups": [l["group"] for l in r["labels"] if l["disease"] in r["gold"]]},
            }, ensure_ascii=False) + "\n")
            counts[kind] += 1
            counts["index_" + ("vignette" if r["usable"] else "original_text")] += 1
    manifest = {"version": VERSION, "n_patients": len(train), "split_source": "rewrite/split_final.csv",
                "sha256": {"data/cases_final.jsonl": sha(CASES), "Main_Pipeline/checklists_26.md": sha(CHECKLISTS),
                           "data/rag_library_v1.jsonl": sha(OUT)},
                "counts": dict(counts)}
    json.dump(manifest, open(MANIFEST, "w"), indent=2)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
