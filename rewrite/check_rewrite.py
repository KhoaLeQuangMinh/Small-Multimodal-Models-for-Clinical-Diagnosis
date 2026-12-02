"""Check the agent's rewrite answers in a package, without any LLM.

    python check_rewrite.py PACKAGE_DIR                  # report only
    python check_rewrite.py PACKAGE_DIR --move-invalid   # also move invalid answers to rejected_1/

A package has cases/NNNN_<case_id>.txt and responses_1/<case_id>.json. For every case the script:
  1. VALIDATES the answer (invalid = must be redone): JSON, required fields and types, sentence and
     caption numbers in range, every quote really in its sentence, reasoning diseases are the
     patient's labels, rubric values allowed.
  2. FLAGS problems that need a look (the answer is kept): label words in case_prompt or in a
     presentation caption, other diseases named, numbers not in the source, figure references,
     facts from after the breakpoint, a case_prompt much shorter than the text it covers, a label
     with no reasoning entry.
Writes reports/<package>_check.jsonl (one line per case) and prints a summary.

Caption numbering (must match the prompt builder): C1..Cm = the patient's KEPT panels in
Main_Pipeline/images_filter/images_final.jsonl, in panel order.
"""
import argparse, collections, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "Main_Pipeline")
sys.path.insert(0, MAIN)
import disease_terms  # noqa: E402  (Main_Pipeline/disease_terms.py: names, organisms, tests, drugs)

LABELS = os.path.join(MAIN, "llm_check", "final_labels.jsonl")
COHORT = os.path.join(MAIN, "cohort.jsonl")
IMAGES = os.path.join(MAIN, "images_filter", "images_final.jsonl")
REPORTS = os.path.join(HERE, "reports")

TOP_KEYS = {"case_id", "think", "case_prompt", "breakpoint_after_sentence", "diagnostic_reasoning",
            "alternatives_mentioned", "final_diagnosis", "caption_prompts", "rubric", "note"}
RUBRIC = {"case_presentation": {1, 2, 3, 4, 5, "NA"}, "differential_diagnosis": {"Yes", "No", "NA"},
          "integrative_reasoning": {1, 2, 3, 4, 5, "NA"}, "transparency": {1, 2, 3, 4, 5, "NA"},
          "final_diagnosis_stated": {"Yes", "No", "NA"}}
CAPTION_USE = {"presentation", "confirmation", "after_diagnosis"}
FIG_RX = re.compile(r"\b(?:fig(?:ure)?s?\.?\s*\d|table\s*\d)", re.I)
NUM_RX = re.compile(r"\d+(?:[.,]\d+)?")
TOO_SHORT = 0.35     # case_prompt shorter than 35% of the sentences it covers -> flag


# --- same text helpers as Main_Pipeline/llm_check.py, so sentence numbers match ----------------------

def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def sentences(t):
    t = re.sub(r"(?<=[a-z0-9)]\.)(?=[A-Z][a-z]{2,})", " ", norm(t))
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", t) if s]


def quote_ok(q, sent):
    parts = [p.strip(" .,;").lower() for p in re.split(r"\.\.\.|…", norm(q))]
    long_parts = [p for p in parts if len(p) >= 4]
    if long_parts:
        return all(p in norm(sent).lower() for p in long_parts)
    # a short quote such as "HIV" or "TTP": accept it only as a whole word of the sentence
    short = [p for p in parts if len(p) >= 2]
    return bool(short) and all(re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", norm(sent).lower()) for p in short)


def quote_in(q, sents, s):
    return quote_ok(q, sents[s - 1]) or quote_ok(q, " ".join(sents[max(0, s - 3):s + 2]))


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def numbers(text):
    """numbers worth checking: decimals, or integers above 10 (small counts are too common)"""
    out = set()
    for n in NUM_RX.findall(text or ""):
        n = n.replace(",", ".")
        if "." in n or int(n) > 10:
            out.add(n)
    return out


# --- validation --------------------------------------------------------------------------------------

def validate(j, case_id, sents, labels, n_captions):
    """list of reasons the answer is invalid ([] = valid)"""
    err = []
    if not isinstance(j, dict):
        return ["answer is not a JSON object"]
    missing, extra = TOP_KEYS - set(j), set(j) - TOP_KEYS
    if missing:
        err.append(f"missing fields {sorted(missing)}")
    if extra:
        err.append(f"unexpected fields {sorted(extra)}")
    if err:
        return err
    n = len(sents)
    if j["case_id"] != case_id:
        err.append(f"case_id is {j['case_id']!r}, expected {case_id!r}")
    if not (isinstance(j["think"], dict) and {"core_tension", "breakpoint"} <= set(j["think"])):
        err.append("think must have core_tension and breakpoint")
    if not (isinstance(j["case_prompt"], str) and j["case_prompt"].strip()):
        err.append("case_prompt is empty")
    b = j["breakpoint_after_sentence"]
    if not (isinstance(b, int) and not isinstance(b, bool) and 1 <= b <= n):
        err.append(f"breakpoint_after_sentence {b!r} not in 1..{n}")
    if not isinstance(j["final_diagnosis"], str) or not j["final_diagnosis"].strip():
        err.append("final_diagnosis is empty")
    if not isinstance(j["note"], str):
        err.append("note must be a string")

    def check_items(name, items, need):
        if not isinstance(items, list):
            err.append(f"{name} is not a list")
            return
        for i, it in enumerate(items, 1):
            if not (isinstance(it, dict) and need <= set(it)):
                err.append(f"{name}[{i}] needs {sorted(need)}")
                continue
            s = it["s"]
            if not (isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= n):
                err.append(f"{name}[{i}] sentence {s!r} not in 1..{n}")
            elif not (isinstance(it["quote"], str) and quote_in(it["quote"], sents, s)):
                err.append(f"{name}[{i}] quote not found in S{s}")

    check_items("diagnostic_reasoning", j["diagnostic_reasoning"], {"disease", "summary", "s", "quote"})
    if isinstance(j["diagnostic_reasoning"], list):
        bad = {it.get("disease") for it in j["diagnostic_reasoning"] if isinstance(it, dict)} - set(labels)
        if bad:
            err.append(f"diagnostic_reasoning names diseases that are not this patient's labels: {sorted(map(str, bad))}")
    check_items("alternatives_mentioned", j["alternatives_mentioned"], {"disease", "s", "quote"})

    caps = j["caption_prompts"]
    if not isinstance(caps, list):
        err.append("caption_prompts is not a list")
    else:
        if [c.get("c") if isinstance(c, dict) else None for c in caps] != list(range(1, n_captions + 1)):
            err.append(f"caption_prompts must be exactly C1..C{n_captions} in order")
        for c in caps:
            if isinstance(c, dict) and (c.get("use") not in CAPTION_USE or not isinstance(c.get("text"), str)):
                err.append(f"caption C{c.get('c')} needs text and use in {sorted(CAPTION_USE)}")

    r = j["rubric"]
    if not (isinstance(r, dict) and set(r) == set(RUBRIC)):
        err.append(f"rubric must have exactly {sorted(RUBRIC)}")
    else:
        for k, allowed in RUBRIC.items():
            if r[k] not in allowed:
                err.append(f"rubric {k}={r[k]!r} not allowed")
    return err


# --- flags (answer kept, needs a look) -----------------------------------------------------------------

def flags(j, sents, labels, captions, find_label, find_other):
    cp = j["case_prompt"]
    b = j["breakpoint_after_sentence"]
    before, after = " ".join(sents[:b]), " ".join(sents[b:])
    label_hits = {k: v for k, v in find_label(cp).items() if k in labels}
    other_hits = {k: v for k, v in find_other(cp).items() if k not in labels}
    pres_caps = [c for c in j["caption_prompts"] if c["use"] == "presentation"]
    cap_hits = {f"C{c['c']}": h for c in pres_caps
                if (h := {k: v for k, v in find_label(c["text"]).items() if k in labels})}
    src_nums = numbers(" ".join(sents) + " " + " ".join(captions))
    covered = {d for d in labels if any(it["disease"] == d for it in j["diagnostic_reasoning"])}
    return {
        "leak_label_terms": label_hits,
        "leak_label_terms_captions": cap_hits,
        "leak_other_terms": other_hits,
        "new_numbers": sorted(numbers(cp) - src_nums),
        "figure_refs": FIG_RX.findall(cp) + [m for c in j["caption_prompts"] for m in FIG_RX.findall(c["text"])],
        "content_after_breakpoint": sorted((numbers(cp) & numbers(after)) - numbers(before)),
        "too_short": len(cp) < TOO_SHORT * len(before),
        "labels_without_reasoning": sorted(set(labels) - covered),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--move-invalid", action="store_true")
    a = ap.parse_args()
    pkg = os.path.abspath(a.package)
    cases_dir, resp_dir = os.path.join(pkg, "cases"), os.path.join(pkg, "responses_1")

    labels = collections.defaultdict(list)
    for row in read_jsonl(LABELS):
        labels[row["case_id"]].append(row["disease"])
    cohort = {r["case_id"]: r for r in read_jsonl(COHORT)}
    kept_caps = {r["case_id"]: [p["caption"] or "" for p in r["panels"] if p["keep"]] for r in read_jsonl(IMAGES)}
    all_diseases = sorted({d for v in labels.values() for d in v})
    find_all = disease_terms.finder(all_diseases)

    ids = sorted(re.sub(r"^\d+_", "", f[:-4]) for f in os.listdir(cases_dir) if f.endswith(".txt"))
    os.makedirs(REPORTS, exist_ok=True)
    out_path = os.path.join(REPORTS, os.path.basename(pkg) + "_check.jsonl")
    counts, flag_counts, invalid = collections.Counter(), collections.Counter(), []
    with open(out_path, "w", encoding="utf-8") as out:
        for cid in ids:
            path = os.path.join(resp_dir, cid + ".json")
            if not os.path.exists(path):
                counts["not answered"] += 1
                continue
            sents = sentences(cohort[cid]["case_text"])
            caps = kept_caps.get(cid, [])
            try:
                with open(path, encoding="utf-8") as fh:
                    j = json.loads(fh.read().lstrip("﻿"))
                errors = validate(j, cid, sents, labels[cid], len(caps))
            except json.JSONDecodeError as e:
                j, errors = None, [f"not valid JSON: {e}"]
            rec = {"case_id": cid, "labels": labels[cid], "valid": not errors, "errors": errors}
            if errors:
                counts["invalid"] += 1
                invalid.append((cid, errors))
            else:
                counts["valid"] += 1
                f = flags(j, sents, labels[cid], caps, find_all, find_all)
                rec["flags"] = f
                for k, v in f.items():
                    flag_counts[k] += bool(v)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")

    if a.move_invalid and invalid:
        rej = os.path.join(pkg, "rejected_1")
        os.makedirs(rej, exist_ok=True)
        for cid, _ in invalid:
            shutil.move(os.path.join(resp_dir, cid + ".json"), os.path.join(rej, cid + ".json"))

    print(f"{len(ids)} cases | " + " | ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    for cid, errs in invalid[:20]:
        print(f"  INVALID {cid}: " + "; ".join(errs[:3]))
    if counts["valid"]:
        print("flags among valid answers (answer kept, look at these):")
        for k in ["leak_label_terms", "leak_label_terms_captions", "leak_other_terms", "new_numbers",
                  "figure_refs", "content_after_breakpoint", "too_short", "labels_without_reasoning"]:
            print(f"  {k}: {flag_counts[k]}")
    print(f"report: {out_path}")


if __name__ == "__main__":
    main()
