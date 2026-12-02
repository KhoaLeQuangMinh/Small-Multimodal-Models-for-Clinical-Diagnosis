"""Check rewrite-v4 (per-sentence keep / delete_part / delete_whole) answers and build the vignettes, without any LLM.

    python check_rewrite_v4.py PACKAGE_DIR

For every case:
  1. VALIDATE: the 11 fields; one entry per sentence S1..SN in order with a valid action; every "delete" string is an
     exact substring of its sentence (non-overlapping, in order); reasons start with KEEP or L1-L8 to match the action;
     diagnosis_point in 1..N or null; diagnostic_reasoning / alternatives_mentioned quotes really in their sentence;
     reasoning diseases are the patient's labels; one caption entry per caption, kept only if "presentation";
     rubric and case_type allowed.
  2. BUILD the vignette in code: kept sentences as written, partly kept sentences with the listed words removed and
     spaces/commas tidied, bracketed figure/table references removed, plus kept captions as written. Then verify that
     every word of the vignette comes from its source sentence (nothing added).
  3. FLAG (answer kept, needs a look):
       empty / too_thin        nothing kept / fewer than 60 words
       leak_terms              words of a MASKED disease (main label(s); secondary only if there is no main) in the
                               vignette or kept captions: name, organism, test, drug
       proof_kept              a sentence the labeller quoted as lab proof (final_labels.jsonl) is kept whole
       proof_partly_kept       ... or kept in part (check that the confirming words are really gone)
       kept_after_dx           text kept at or after the diagnosis point (allowed only for pre-diagnosis facts)
       meaning_risk            a partial deletion removes a negation or a number (could change the remaining fact)
       figure_refs             a figure/table reference left in the vignette (not in brackets)
       labels_without_reasoning   a label with no diagnostic_reasoning item
Answers listed in accepted_v4.json were reviewed by hand: they count as valid and keep their errors under
"accepted_errors". Writes reports/<package>_v4_check.jsonl (full record) and reports/<package>_v4_vignettes.jsonl (only what the student
model may see: no label, no reasoning, no notes).
"""
import argparse, collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "Main_Pipeline")
sys.path.insert(0, MAIN)
sys.path.insert(0, HERE)
import disease_terms  # noqa: E402
from check_rewrite import sentences, norm, read_jsonl, quote_in, RUBRIC, CAPTION_USE, FIG_RX  # noqa: E402

LABELS = os.path.join(MAIN, "llm_check", "final_labels.jsonl")
COHORT = os.path.join(MAIN, "cohort.jsonl")
IMAGES = os.path.join(MAIN, "images_filter", "images_final.jsonl")
REPORTS = os.path.join(HERE, "reports")
ACCEPTED = os.path.join(HERE, "accepted_v4.json")  # {case_id: why its validation errors were reviewed and accepted}
KEYS = {"case_id", "think", "diagnosis_point", "sentences", "diagnostic_reasoning", "alternatives_mentioned",
        "final_diagnosis", "caption_prompts", "case_type", "rubric", "note"}
ACTIONS = {"keep", "delete_part", "delete_whole"}
REASON = re.compile(r"^(KEEP|L[1-8])\b")
FIG_BRACKET = re.compile(r"\s*[\(\[]\s*(?:see\s+)?(?:fig(?:ure)?s?|tables?)\b\.?(?:[^\(\)\[\]]|\([^\(\)]*\))*[\)\]]", re.I)
MEANING = re.compile(r"\b(?:no|not|non|without|negative|denied|denies|never|absent|absence)\b|\d", re.I)
WORD = re.compile(r"[A-Za-z0-9]+")
is_int = lambda x: isinstance(x, int) and not isinstance(x, bool)


def remove_spans(sentence, spans):
    """remove the listed exact substrings in order, then tidy spaces and punctuation left behind"""
    out, pos = [], 0
    for sp in spans:
        i = sentence.find(sp, pos)
        out.append(sentence[pos:i])
        pos = i + len(sp)
    t = "".join(out) + sentence[pos:]
    t = re.sub(r"\(\s*[,;:]?\s*\)|\[\s*\]", "", t)          # empty brackets
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s+([,.;:!?)\]])", r"\1", t)              # no space before punctuation
    t = re.sub(r"([(\[])\s+", r"\1", t)
    t = re.sub(r"([,;:])\s*(?=[,;:.!?])", "", t)           # ", ," / ",." -> keep the last mark
    t = re.sub(r"^[\s,;:.]+", "", t).strip()
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t if WORD.search(t) else ""


def validate(j, cid, sents, labels, m):
    if not isinstance(j, dict):
        return ["answer is not a JSON object"]
    if set(j) != KEYS:
        return [f"fields must be exactly the 11 keys; missing {sorted(KEYS - set(j))}, extra {sorted(set(j) - KEYS)}"]
    err, n = [], len(sents)
    if j["case_id"] != cid:
        err.append(f"case_id is {j['case_id']!r}")
    if not (isinstance(j["think"], dict) and {"core_tension", "current_illness", "leak_check"} <= set(j["think"])):
        err.append("think must have core_tension, current_illness and leak_check")
    dp = j["diagnosis_point"]
    if not (dp is None or (is_int(dp) and 1 <= dp <= n)):
        err.append(f"diagnosis_point {dp!r} not in 1..{n} or null")
    items = j["sentences"]
    if not isinstance(items, list) or [it.get("s") if isinstance(it, dict) else None for it in items] != list(range(1, n + 1)):
        err.append(f"sentences must be exactly s=1..{n} in order")
    else:
        for it in items:
            k, a, d, r = it["s"], it.get("action"), it.get("delete"), it.get("reason")
            if a not in ACTIONS:
                err.append(f"S{k}: action {a!r}")
                continue
            if not (isinstance(r, str) and REASON.match(r)) or (a == "keep") != r.startswith("KEEP"):
                err.append(f"S{k}: reason must start with KEEP for keep and L1-L8 for a deletion")
            if not isinstance(d, list) or (a == "delete_part") != bool(d):
                err.append(f"S{k}: 'delete' must be a non-empty list only for delete_part")
                continue
            pos = 0
            for sp in d:
                i = sents[k - 1].find(sp, pos) if isinstance(sp, str) and sp else -1
                if i < 0:
                    err.append(f"S{k}: delete {sp!r} is not an exact substring (after the previous one)")
                    break
                pos = i + len(sp)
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
    accepted = json.load(open(ACCEPTED, encoding="utf-8")) if os.path.exists(ACCEPTED) else {}
    nums = lambda sid: {int(x) for x in re.findall(r"S(\d+)", sid)}

    ids = sorted(re.sub(r"^\d+_", "", f[:-4]) for f in os.listdir(os.path.join(pkg, "cases")) if f.endswith(".txt"))
    os.makedirs(REPORTS, exist_ok=True)
    counts, flag_counts, invalid, actions, reasons = (collections.Counter(), collections.Counter(), [],
                                                      collections.Counter(), collections.Counter())
    with open(os.path.join(REPORTS, f"{name}_v4_check.jsonl"), "w", encoding="utf-8") as rep, \
         open(os.path.join(REPORTS, f"{name}_v4_vignettes.jsonl"), "w", encoding="utf-8") as out:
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
            if errors and cid in accepted:  # reviewed by hand: keep the answer, record what was wrong
                rec_accepted = {"accepted_errors": errors, "accepted_note": accepted[cid]}
                errors = []
            else:
                rec_accepted = {}
            rec = {"case_id": cid, "labels": lab_names, "valid": not errors, "errors": errors, **rec_accepted}
            if rec_accepted:
                counts["accepted after review"] += 1
            if errors:
                counts["invalid"] += 1
                invalid.append((cid, errors))
                rep.write(json.dumps(rec, ensure_ascii=False) + "\n")
                continue
            counts["valid"] += 1

            pieces, kept_ids, added = [], [], []
            for it in j["sentences"]:
                actions[it["action"]] += 1
                if it["action"] != "keep":
                    reasons[it["reason"][:2]] += 1
                if it["action"] == "delete_whole":
                    continue
                src = s[it["s"] - 1]
                t = FIG_BRACKET.sub("", remove_spans(src, it["delete"]) if it["action"] == "delete_part" else src).strip()
                if not t:
                    continue
                extra = collections.Counter(w.lower() for w in WORD.findall(t)) - collections.Counter(w.lower() for w in WORD.findall(src))
                if extra:
                    added.append((it["s"], sorted(extra)))
                pieces.append(t)
                kept_ids.append(it["s"])
            # strip figure/table references again on the joined text: the splitter can cut "(Fig." | "1a)." into two pieces
            text = re.sub(r"\s+([,.;:])", r"\1", FIG_BRACKET.sub("", " ".join(pieces))).strip()
            kept_caps = [FIG_BRACKET.sub("", c[x["c"] - 1]).strip() for x in j["caption_prompts"] if x["keep"]]
            mask = [r["disease"] for r in labels[cid] if r["role"] == "main"] or [r["disease"] for r in labels[cid]]
            proof = set().union(*[nums(r["quotes"][i][0]) for r in labels[cid] if r["disease"] in mask
                                  for i in r["lab_proof_met"] if i in r["quotes"]] or [set()])
            act = {it["s"]: it["action"] for it in j["sentences"]}
            dp = j["diagnosis_point"]
            f = {
                "empty": not text,
                "too_thin": len(text.split()) < 60,
                "leak_terms": {d: v for d, v in find(text + " " + " ".join(kept_caps)).items() if d in mask},
                "proof_kept": sorted(i for i in proof if act.get(i) == "keep"),
                "proof_partly_kept": sorted(i for i in proof if act.get(i) == "delete_part"),
                "kept_after_dx": sorted(i for i in kept_ids if dp is not None and i >= dp),
                "meaning_risk": sorted(it["s"] for it in j["sentences"] if it["action"] == "delete_part"
                                       and any(MEANING.search(sp) for sp in it["delete"])),
                "figure_refs": FIG_RX.findall(text) + [x for k in kept_caps for x in FIG_RX.findall(k)],
                "labels_without_reasoning": sorted(set(lab_names) - {it["disease"] for it in j["diagnostic_reasoning"]}),
            }
            if added:  # should never happen: code only removes text
                f["words_added"] = added
            for k, v in f.items():
                flag_counts[k] += bool(v)
            rec.update(flags=f, mask=mask, n_sentences=len(s), kept_sentences=kept_ids, words=len(text.split()), diagnosis_point=dp,
                       actions=dict(collections.Counter(it["action"] for it in j["sentences"])),
                       case_type=j["case_type"], rubric=j["rubric"], final_diagnosis=j["final_diagnosis"],
                       think=j["think"], note=j["note"])
            rep.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.write(json.dumps({"case_id": cid, "case_prompt": text, "captions": kept_caps, "kept_sentences": kept_ids,
                                  "case_type": j["case_type"], "case_presentation": j["rubric"]["case_presentation"]},
                                 ensure_ascii=False) + "\n")

    print(f"{len(ids)} cases | " + " | ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    for cid, errs in invalid[:20]:
        print(f"  INVALID {cid}: " + "; ".join(errs[:3]))
    if counts["valid"]:
        print("sentence actions: " + ", ".join(f"{k} {v}" for k, v in actions.most_common()))
        print("deletion reasons: " + ", ".join(f"{k} {v}" for k, v in sorted(reasons.items())))
        print("flags among valid answers (look at these):")
        for k in ["empty", "too_thin", "leak_terms", "proof_kept", "proof_partly_kept", "kept_after_dx", "meaning_risk",
                  "figure_refs", "labels_without_reasoning", "words_added"]:
            print(f"  {k}: {flag_counts[k]}")
    print(f"report: reports/{name}_v4_check.jsonl | vignettes: reports/{name}_v4_vignettes.jsonl")


if __name__ == "__main__":
    main()
