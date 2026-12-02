"""Join everything about each patient into ONE record: data/cases_final.jsonl (1,177 lines).

    python rewrite/build_cases_final.py

Sources (all read-only here):
  rewrite/split_final.csv                              locked train / val / test split
  Main_Pipeline/llm_check/final_labels.jsonl           labels + the labeller's checklist evidence
  Main_Pipeline/cohort.jsonl                           original case text
  Main_Pipeline/images_filter/images_final.jsonl       kept image captions
  ~/Downloads/v4/package-v4-*/responses_1/<id>.json    rewrite v4 answers (Gemini Hydrogen High)
  rewrite/reports/package-v4-*_v4_check.jsonl          checker results (valid, flags, accepted errors)
  rewrite/reports/package-v4-*_v4_vignettes.jsonl      the vignette built by code

Record layout:
  case_id, article_id, split, usable
  gold          the disease(s) a prediction must match: main label(s), or secondary label(s) if there is no main
  vignette      ONLY what a model may see: text, captions, words, case_presentation, case_type
  labels        one entry per label: disease, role, group, level, the labeller's checklist evidence (met / not met,
                lab proof, quotes per item), note, labeller model
  rewrite       v4 answer: think, diagnosis_point, per-sentence actions, diagnostic_reasoning, alternatives,
                final_diagnosis, rubric, note, caption decisions, checker flags, prompt version, model
  source        original case text, sentence count, kept image captions
"""
import collections, csv, glob, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "Main_Pipeline")
PKG_GLOB = os.path.expanduser("~/Downloads/v4/package-v4-*")
OUT = os.path.join(ROOT, "data", "cases_final.jsonl")
sys.path.insert(0, HERE)
from check_rewrite import sentences, norm, read_jsonl  # noqa: E402

REWRITE_MODEL = "Gemini Hydrogen (High)"  # as reported by the user; MODEL.txt in the packages was left unfilled


def main():
    split = {r["case_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "split_final.csv"), encoding="utf-8"))}
    labels = collections.defaultdict(list)
    for r in read_jsonl(os.path.join(MAIN, "llm_check", "final_labels.jsonl")):
        labels[r["case_id"]].append(r)
    cohort = {r["case_id"]: r for r in read_jsonl(os.path.join(MAIN, "cohort.jsonl"))}
    caps = {r["case_id"]: [norm(p["caption"] or "") for p in r["panels"] if p["keep"]]
            for r in read_jsonl(os.path.join(MAIN, "images_filter", "images_final.jsonl"))}

    answers, version = {}, {}
    for pkg in sorted(glob.glob(PKG_GLOB)):
        man = os.path.join(HERE, "manifests", os.path.basename(pkg) + ".csv")
        ver = {r["case_id"]: (r["prompt_version"], r["system_prompt_sha1"]) for r in csv.DictReader(open(man))}
        for f in glob.glob(os.path.join(pkg, "responses_1", "*.json")):
            cid = os.path.basename(f)[:-5]
            answers[cid] = json.load(open(f, encoding="utf-8"))
            version[cid] = ver[cid]
    check, vig = {}, {}
    for f in glob.glob(os.path.join(HERE, "reports", "package-v4-*_v4_check.jsonl")):
        if "selftest" not in f:
            check.update({r["case_id"]: r for r in read_jsonl(f)})
    for f in glob.glob(os.path.join(HERE, "reports", "package-v4-*_v4_vignettes.jsonl")):
        if "selftest" not in f:
            vig.update({r["case_id"]: r for r in read_jsonl(f)})

    missing = {k: len(set(split) - set(d)) for k, d in [("labels", labels), ("cohort", cohort), ("answers", answers),
                                                         ("check", check), ("vignettes", vig)]}
    assert not any(missing.values()), f"missing records: {missing}"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    counts = collections.Counter()
    with open(OUT, "w", encoding="utf-8") as fh:
        for cid in sorted(split):
            s, j, c, v = split[cid], answers[cid], check[cid], vig[cid]
            rows = sorted(labels[cid], key=lambda r: (r["role"] != "main", r["disease"]))
            gold = [r["disease"] for r in rows if r["role"] == "main"] or [r["disease"] for r in rows]
            rec = {
                "case_id": cid,
                "article_id": s["article_id"],
                "split": s["split"],
                "usable": s["usable"] == "True",
                "gold": gold,
                "vignette": {
                    "text": v["case_prompt"],
                    "captions": v["captions"],
                    "words": len(v["case_prompt"].split()),
                    "case_presentation": j["rubric"]["case_presentation"],
                    "case_type": j["case_type"],
                },
                "labels": [{
                    "disease": r["disease"], "role": r["role"], "group": r["group"],
                    "final_level": r["final_level"], "source_label": r["source_label"],
                    "lab_proof_met": r["lab_proof_met"], "met": r["met"], "not_met": r["not_met"],
                    "quotes": r["quotes"], "note": r["note"],
                    "labeller_model": r["model"], "labeller_prompt": r["prompt_version"],
                } for r in rows],
                "rewrite": {
                    "prompt_version": version[cid][0], "prompt_sha1": version[cid][1], "model": REWRITE_MODEL,
                    "valid": c["valid"], "accepted_errors": c.get("accepted_errors", []),
                    "masked": c.get("mask", gold),
                    "think": j["think"], "diagnosis_point": j["diagnosis_point"],
                    "sentences": j["sentences"], "kept_sentences": v["kept_sentences"],
                    "diagnostic_reasoning": j["diagnostic_reasoning"],
                    "alternatives_mentioned": j["alternatives_mentioned"],
                    "final_diagnosis": j["final_diagnosis"],
                    "caption_prompts": j["caption_prompts"],
                    "rubric": j["rubric"], "note": j["note"], "flags": c.get("flags", {}),
                },
                "source": {
                    "case_text": cohort[cid]["case_text"],
                    "n_sentences": len(sentences(cohort[cid]["case_text"])),
                    "captions": caps.get(cid, []),
                },
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            counts[s["split"]] += 1
            counts["usable"] += rec["usable"]
    sha = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    mb = os.path.getsize(OUT) / 1e6
    print(f"wrote {OUT} ({mb:.1f} MB) | {sum(counts[k] for k in ('train', 'val', 'test'))} cases: "
          f"train {counts['train']}, val {counts['val']}, test {counts['test']}, usable {counts['usable']} | sha256 {sha[:16]}...")


if __name__ == "__main__":
    main()
