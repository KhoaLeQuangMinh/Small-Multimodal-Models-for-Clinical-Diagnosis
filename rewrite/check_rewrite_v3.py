"""Check rewrite-v3 (cut before the first leak) answers and build the vignettes, without any LLM.

    python check_rewrite_v3.py PACKAGE_DIR

For every case:
  1. VALIDATE: the 11 fields; breakpoint 0..N; first_leak is sentence b+1 and its quote is in that sentence;
     diagnostic_reasoning / alternatives_mentioned quotes really in their sentence; reasoning diseases are the
     patient's labels; one caption entry per caption, kept only if "presentation"; rubric and case_type allowed.
  2. BUILD the vignette in code: sentences S1..Sb copied exactly, figure/table references in brackets removed,
     plus the kept captions exactly as written. Nothing the model wrote is shown to the student model.
  3. FLAG (answer kept, needs a look):
       excluded            b = 0 (S1 already leaks)
       too_thin            fewer than 60 words in the vignette
       leak_terms          words of the TARGET disease (name, organism, test, drug) in the vignette or kept captions
       proof_in_vignette   a sentence the labeller quoted as lab proof (final_labels.jsonl) is inside S1..Sb
       figure_refs         a figure/table reference left in the vignette (not in brackets)
       labels_without_reasoning   a label with no diagnostic_reasoning item
Writes reports/<package>_v3_check.jsonl (full record) and reports/<package>_v3_vignettes.jsonl (only what the student
model may see: no label, no reasoning, no notes).
"""
import argparse, collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "Main_Pipeline")
sys.path.insert(0, MAIN)
sys.path.insert(0, HERE)
import disease_terms  # noqa: E402
from check_rewrite import sentences, norm, read_jsonl, quote_ok, quote_in, RUBRIC, CAPTION_USE, FIG_RX  # noqa: E402

LABELS = os.path.join(MAIN, "llm_check", "final_labels.jsonl")
COHORT = os.path.join(MAIN, "cohort.jsonl")
IMAGES = os.path.join(MAIN, "images_filter", "images_final.jsonl")
REPORTS = os.path.join(HERE, "reports")
KEYS = {"case_id", "think", "breakpoint_after_sentence", "first_leak", "diagnostic_reasoning", "alternatives_mentioned",
        "final_diagnosis", "caption_prompts", "case_type", "rubric", "note"}
LEAK_TYPES = {"name", "confirmation", "earlier_or_contact_diagnosis", "clinician_thinking_or_action", "giveaway_finding", "framing"}
FIG_BRACKET = re.compile(r"\s*[\(\[]\s*(?:see\s+)?(?:fig(?:ure)?s?|tables?)\b\.?(?:[^\(\)\[\]]|\([^\(\)]*\))*[\)\]]", re.I)
is_int = lambda x: isinstance(x, int) and not isinstance(x, bool)


def validate(j, cid, sents, labels, m):
    if not isinstance(j, dict):
        return ["answer is not a JSON object"]
    if set(j) != KEYS:
        return [f"fields must be exactly the 11 keys; missing {sorted(KEYS - set(j))}, extra {sorted(set(j) - KEYS)}"]
    err, n = [], len(sents)
    if j["case_id"] != cid:
        err.append(f"case_id is {j['case_id']!r}")
    if not (isinstance(j["think"], dict) and {"core_tension", "breakpoint"} <= set(j["think"])):
        err.append("think must have core_tension and breakpoint")
    b = j["breakpoint_after_sentence"]
    if not (is_int(b) and 0 <= b <= n):
        err.append(f"breakpoint_after_sentence {b!r} not in 0..{n}")
        b = None
    fl = j["first_leak"]
    if not (isinstance(fl, dict) and {"s", "type", "quote"} <= set(fl)):
        err.append("first_leak needs s, type and quote")
    elif b is not None:
        if b == n:
            if fl["s"] is not None:
                err.append("first_leak.s must be null when b = N")
        elif fl["s"] != b + 1:
            err.append(f"first_leak.s is {fl['s']!r}, must be b+1 = {b + 1}")
        elif not (isinstance(fl["quote"], str) and quote_ok(fl["quote"], sents[b])):
            err.append(f"first_leak quote not found in S{b + 1}")
        if fl.get("type") not in LEAK_TYPES and fl["s"] is not None:
            err.append(f"first_leak.type {fl.get('type')!r} not allowed")
    for name, need in [("diagnostic_reasoning", {"disease", "summary", "s", "quote"}), ("alternatives_mentioned", {"disease", "s", "quote"})]:
        if not isinstance(j[name], list):
            err.append(f"{name} is not a list")
            continue
        for k, it in enumerate(j[name], 1):
            if not (isinstance(it, dict) and need <= set(it)):
                err.append(f"{name}[{k}] needs {sorted(need)}")
            elif not (is_int(it["s"]) and 1 <= it["s"] <= n):
                err.append(f"{name}[{k}] sentence {it['s']!r} not in 1..{n}")
            elif not (isinstance(it["quote"], str) and quote_in(it["quote"], sents, it["s"])):
                err.append(f"{name}[{k}] quote not found in S{it['s']}")
    if isinstance(j["diagnostic_reasoning"], list):
        bad = {it.get("disease") for it in j["diagnostic_reasoning"] if isinstance(it, dict)} - set(labels)
        if bad:
            err.append(f"diagnostic_reasoning names diseases that are not this patient's labels: {sorted(map(str, bad))}")
    if not (isinstance(j["final_diagnosis"], str) and j["final_diagnosis"].strip()):
        err.append("final_diagnosis is empty")
    caps = j["caption_prompts"]
    if not isinstance(caps, list) or [c.get("c") if isinstance(c, dict) else None for c in caps] != list(range(1, m + 1)):
        err.append(f"caption_prompts must be exactly c=1..{m} in order")
    else:
        for c in caps:
            if c.get("use") not in CAPTION_USE or not isinstance(c.get("keep"), bool):
                err.append(f"caption C{c['c']} needs use in {sorted(CAPTION_USE)} and keep true/false")
            elif c["keep"] and c["use"] != "presentation":
                err.append(f"caption C{c['c']} kept but use is {c['use']!r}")
    if j["case_type"] not in ("first_presentation", "known_disease"):
        err.append(f"case_type {j['case_type']!r}")
    r = j["rubric"]
    if not (isinstance(r, dict) and set(r) == set(RUBRIC)):
        err.append(f"rubric must have exactly {sorted(RUBRIC)}")
    else:
        for k, allowed in RUBRIC.items():
            if r[k] not in allowed:
                err.append(f"rubric {k}={r[k]!r} not allowed")
    if not isinstance(j["note"], str):
        err.append("note must be a string")
    return err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    a = ap.parse_args()
    pkg = os.path.abspath(a.package)
    name = os.path.basename(pkg)

    labels = collections.defaultdict(list)
    for row in read_jsonl(LABELS):
        labels[row["case_id"]].append(row)
    cohort = {r["case_id"]: r for r in read_jsonl(COHORT)}
    caps = {r["case_id"]: [norm(p["caption"] or "") for p in r["panels"] if p["keep"]] for r in read_jsonl(IMAGES)}
    find = disease_terms.finder(sorted({r["disease"] for v in labels.values() for r in v}))
    nums = lambda sid: {int(x) for x in re.findall(r"S(\d+)", sid)}

    ids = sorted(re.sub(r"^\d+_", "", f[:-4]) for f in os.listdir(os.path.join(pkg, "cases")) if f.endswith(".txt"))
    os.makedirs(REPORTS, exist_ok=True)
    counts, flag_counts, invalid, leak_types = collections.Counter(), collections.Counter(), [], collections.Counter()
    with open(os.path.join(REPORTS, f"{name}_v3_check.jsonl"), "w", encoding="utf-8") as rep, \
         open(os.path.join(REPORTS, f"{name}_v3_vignettes.jsonl"), "w", encoding="utf-8") as out:
        for cid in ids:
            path = os.path.join(pkg, "responses_1", cid + ".json")
            if not os.path.exists(path):
                counts["not answered"] += 1
                continue
            s, c = sentences(cohort[cid]["case_text"]), caps.get(cid, [])
            lab_names = [r["disease"] for r in labels[cid]]
            try:
                j = json.loads(open(path, encoding="utf-8").read().lstrip("﻿"))
                errors = validate(j, cid, s, lab_names, len(c))
            except json.JSONDecodeError as e:
                j, errors = None, [f"not valid JSON: {e}"]
            rec = {"case_id": cid, "labels": lab_names, "valid": not errors, "errors": errors}
            if errors:
                counts["invalid"] += 1
                invalid.append((cid, errors))
                rep.write(json.dumps(rec, ensure_ascii=False) + "\n")
                continue
            counts["valid"] += 1
            b = j["breakpoint_after_sentence"]
            text = FIG_BRACKET.sub("", " ".join(s[:b])).strip()
            kept_caps = [FIG_BRACKET.sub("", c[x["c"] - 1]).strip() for x in j["caption_prompts"] if x["keep"]]
            proof = set().union(*[nums(r["quotes"][i][0]) for r in labels[cid] for i in r["lab_proof_met"] if i in r["quotes"]] or [set()])
            f = {
                "excluded": b == 0,
                "too_thin": len(text.split()) < 60,
                "leak_terms": {d: v for d, v in find(text + " " + " ".join(kept_caps)).items() if d in lab_names},
                "proof_in_vignette": sorted(i for i in proof if i <= b),
                "figure_refs": FIG_RX.findall(text) + [x for k in kept_caps for x in FIG_RX.findall(k)],
                "labels_without_reasoning": sorted(set(lab_names) - {it["disease"] for it in j["diagnostic_reasoning"]}),
            }
            for k, v in f.items():
                flag_counts[k] += bool(v)
            if j["first_leak"]["s"] is not None:
                leak_types[j["first_leak"]["type"]] += 1
            rec.update(flags=f, breakpoint=b, n_sentences=len(s), words=len(text.split()), first_leak=j["first_leak"],
                       case_type=j["case_type"], rubric=j["rubric"], final_diagnosis=j["final_diagnosis"],
                       think=j["think"], note=j["note"])
            rep.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.write(json.dumps({"case_id": cid, "case_prompt": text, "captions": kept_caps, "breakpoint": b,
                                  "case_type": j["case_type"], "case_presentation": j["rubric"]["case_presentation"]},
                                 ensure_ascii=False) + "\n")

    print(f"{len(ids)} cases | " + " | ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    for cid, errs in invalid[:20]:
        print(f"  INVALID {cid}: " + "; ".join(errs[:3]))
    if counts["valid"]:
        print("first leak types: " + ", ".join(f"{k} {v}" for k, v in leak_types.most_common()))
        print("flags among valid answers (look at these):")
        for k in ["excluded", "too_thin", "leak_terms", "proof_in_vignette", "figure_refs", "labels_without_reasoning"]:
            print(f"  {k}: {flag_counts[k]}")
    print(f"report: reports/{name}_v3_check.jsonl | vignettes: reports/{name}_v3_vignettes.jsonl")


if __name__ == "__main__":
    main()
