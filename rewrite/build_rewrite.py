"""Build agent packages for the rewrite step (one self-contained prompt file per patient).

A package looks like Main_Pipeline's step-4 packages:
    <package>/RUNNER.md                    paste this into the agent
    <package>/cases/NNNN_<case_id>.txt     system prompt + this patient's data, complete on its own
    <package>/responses_1/MODEL.txt        write the model name here before running
The case list (labels, why picked, sentence/caption counts, prompt hash) goes OUTSIDE the package, to
rewrite/manifests/<package>.csv, so the agent never sees it.

The system prompt is read from rewrite/SYSTEM_PROMPT.txt. If that file does not exist yet, a marked
placeholder is used so the per-case parts can be checked; `all` refuses to build without the real prompt.

    python build_rewrite.py pilot                  # 30 stratified patients -> rewrite/package-pilot
    python build_rewrite.py all --size 300         # every patient not in the pilot -> rewrite/package-1..N
    python build_rewrite.py ids FILE --out NAME    # an explicit list of case_ids (e.g. redos)
    python build_rewrite.py ids FILE --out NAME --system SYSTEM_PROMPT_v2.txt --version rewrite-v2-delete
"""
import argparse, collections, csv, hashlib, json, os, random, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(os.path.dirname(HERE), "Main_Pipeline")
LABELS = os.path.join(MAIN, "llm_check", "final_labels.jsonl")
COHORT = os.path.join(MAIN, "cohort.jsonl")
IMAGES = os.path.join(MAIN, "images_filter", "images_final.jsonl")
CHECKLISTS = os.path.join(MAIN, "checklists_26.md")
SYSTEM_FILE = os.path.join(HERE, "SYSTEM_PROMPT.txt")
MANIFESTS = os.path.join(HERE, "manifests")

PROMPT_VERSION = "rewrite-v1"
SEED = 20261201
PILOT_SIZE = 30
LONG_CHARS = 4800          # ~1,200 tokens
CHUNK = 5                  # files per subagent (rewrite answers are long)
PARALLEL = 20              # subagents per wave
PLACEHOLDER = ("[[ SYSTEM PROMPT NOT WRITTEN YET. Put it in rewrite/SYSTEM_PROMPT.txt and rebuild. "
               "Do not run this package. ]]")

# Laboratory items that confirm each disease: LAB_PROOF_ITEMS in Main_Pipeline/llm_check.py, 20 final diseases.
LAB_PROOF_ITEMS = {
    "Chagas disease": ["Cg1", "Cg2", "Cg3", "Cg4"],
    "Zika fever": ["Z2", "Z3", "Z4", "Z7", "Z8"],
    "amebiasis": ["Ao1", "Ao2", "Ao3", "Ao4", "Ao5", "Ao7"],
    "ascariasis": ["As1", "As2", "As3"],
    "chikungunya": ["Ck5", "Ck6", "Ck7", "Ck8"],
    "cutaneous leishmaniasis": ["CL2", "CL3", "CL4"],
    "cysticercosis": ["NA1", "NA2", "NA3", "NE1", "Cy1", "Cy2"],
    "dengue disease": ["D1", "D2", "D3", "D4"],
    "echinococcosis": ["E1", "E2", "E3", "E4", "E5", "E8"],
    "leprosy": ["Lp3", "Lp4"],
    "leptospirosis": ["L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "L9"],
    "malaria": ["M1", "M2", "M3"],
    "melioidosis": ["B1", "B2", "B3", "B4"],
    "paracoccidioidomycosis": ["F1", "F2", "F3", "F5"],
    "scabies": ["A1", "A2", "A3"],
    "schistosomiasis": ["Sc1", "Sc2", "Sc6", "Sc9", "Sc10"],
    "scrub typhus": ["S4", "S6", "S7"],
    "strongyloidiasis": ["St1", "St2", "St3"],
    "typhoid fever": ["Ty1", "Ty2"],
    "visceral leishmaniasis": ["VL6", "VL7", "VL8", "VL9"],
}


# --- same text helpers as Main_Pipeline/llm_check.py and check_rewrite.py ----------------------------

def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def sentences(t):
    t = re.sub(r"(?<=[a-z0-9)]\.)(?=[A-Z][a-z]{2,})", " ", norm(t))
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", t) if s]


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def checklist_items():
    """{disease: {item_id: item text}} parsed from checklists_26.md (same table format as llm_check.py)"""
    with open(CHECKLISTS, encoding="utf-8") as fh:
        md = fh.read()
    out = {}
    for section in re.split(r"^#### ", md, flags=re.M)[1:]:
        name = section.split(" (DOID")[0]
        items = {}
        for line in section.splitlines():
            m = re.match(r"^\| ([A-Za-z]+\d+|NX) \| (.+) \|$", line)
            if m:
                text = re.split(r"(?<!\\) \| ", m.group(2))[0]
                items[m.group(1)] = norm(text.replace("**(J)**", "").replace("**(recorded)**", ""))
        out[name] = items
    return out


# --- data ----------------------------------------------------------------------------------------------

def load():
    labels = collections.defaultdict(list)
    for row in read_jsonl(LABELS):
        labels[row["case_id"]].append(row)
    cohort = {r["case_id"]: r for r in read_jsonl(COHORT)}
    captions = {r["case_id"]: [p for p in r["panels"] if p["keep"]] for r in read_jsonl(IMAGES)}
    items = checklist_items()
    for d in {row["disease"] for v in labels.values() for row in v}:
        missing = [i for i in LAB_PROOF_ITEMS[d] if i not in items.get(d, {})]
        if missing:
            raise SystemExit(f"checklists_26.md has no item {missing} for {d}")
    return labels, cohort, captions, items


def system_prompt():
    if os.path.exists(SYSTEM_FILE):
        with open(SYSTEM_FILE, encoding="utf-8") as fh:
            text = fh.read().strip()
        if text:
            return text, True
    return PLACEHOLDER, False


def mask_targets(rows):
    """diseases to hide: the main one(s); only if there is no main, the secondary one(s)"""
    main = [r["disease"] for r in rows if r["role"] == "main"]
    return main or [r["disease"] for r in rows if r["role"] == "secondary"]


def case_file(cid, labels, cohort, captions, items, system):
    rows = sorted(labels[cid], key=lambda r: (r["role"] != "main", r["disease"]))
    lines = [f"=== SYSTEM PROMPT ({PROMPT_VERSION}) ===", system, "", "=== CASE ===", f"case_id: {cid}", "",
             "DIAGNOSES:"]
    for r in rows:
        lines.append(f"- {r['disease']} ({r['role']})")
        lines.append("  confirmed by, for example:")
        lines += [f"    {i}: {items[r['disease']][i]}" for i in LAB_PROOF_ITEMS[r["disease"]]]
    if PROMPT_VERSION.startswith("rewrite-v4"):
        lines += ["", "MASK: " + "; ".join(mask_targets(rows))]
    sents = sentences(cohort[cid]["case_text"])
    lines += ["", "SENTENCES:"] + [f"S{i}: {s}" for i, s in enumerate(sents, 1)]
    caps = captions.get(cid, [])
    lines += ["", "CAPTIONS:"] + ([f"C{i}: {norm(p['caption'] or '')}" for i, p in enumerate(caps, 1)] or ["none"])
    return "\n".join(lines) + "\n", len(sents), len(caps)


# --- selection -----------------------------------------------------------------------------------------

def pick_pilot(labels, cohort, captions):
    """30 patients covering every disease and the hard cases, fixed by SEED"""
    rng = random.Random(SEED)
    ids = sorted(labels)
    rng.shuffle(ids)
    chosen, why = [], {}

    def take(pred, n, reason):
        for cid in ids:
            if n == 0:
                return
            if cid not in why and pred(cid):
                chosen.append(cid)
                why[cid] = reason
                n -= 1

    diseases = lambda c: {r["disease"] for r in labels[c]}
    take(lambda c: len(labels[c]) > 1, 2, "two labels")
    take(lambda c: all(r["role"] == "secondary" for r in labels[c]), 3, "secondary role only")
    take(lambda c: "echinococcosis" in diseases(c), 2, "imaging-heavy (echinococcosis)")
    take(lambda c: "cysticercosis" in diseases(c), 2, "imaging-heavy (cysticercosis)")
    take(lambda c: len(cohort[c]["case_text"]) > LONG_CHARS, 3, "long text")
    take(lambda c: len(captions.get(c, [])) >= 2, 2, "several captions")
    for d in sorted({d for c in ids for d in diseases(c)}):
        if not any(d in diseases(c) for c in chosen):
            take(lambda c, d=d: d in diseases(c) and any(r["group"] in "AB" for r in labels[c]), 1, f"covers {d}")
    take(lambda c: any(r["group"] in "AB" for r in labels[c]), PILOT_SIZE - len(chosen), "random A/B")
    return chosen, why


def already_packaged():
    done = set()
    if os.path.isdir(MANIFESTS):
        for f in os.listdir(MANIFESTS):
            if f.endswith(".csv"):
                with open(os.path.join(MANIFESTS, f), encoding="utf-8") as fh:
                    done |= {row["case_id"] for row in csv.DictReader(fh)}
    return done


# --- writing a package ---------------------------------------------------------------------------------

RUNNER = """You are running a case-rewrite job over the files in this folder.

SCOPE
  `cases/` holds {n} .txt files. Each file is a COMPLETE, self-contained prompt: a system prompt and
  one patient case. Each file asks for one JSON object.

WHAT IS ALREADY DONE
  A file is finished when `responses_1/<id>.json` exists and contains valid JSON. The id is the part
  of the filename after the sequence number:
      0001_PMC10018284_01.txt  ->  responses_1/PMC10018284_01.json
  Before you start, compare `cases/` against `responses_1/*.json` (one fast read-only check of
  filenames and JSON validity is fine). If a `*.json` file is empty or not valid JSON, delete it and
  treat that id as not done. NEVER delete `MODEL.txt` or `*.raw.txt`.
  Work only on the files that are not done. Never redo a finished file.

HOW TO RUN IT
  Sort the remaining files by filename and split them into chunks of {chunk}. Launch up to {parallel}
  subagents at the same time, one chunk each. After each wave finishes, wait 45 seconds before
  launching the next wave. Repeat until no chunks remain.

EACH SUBAGENT
  Give each subagent ONLY its chunk of explicit `./cases/...txt` file paths and the matching output
  `./responses_1/<id>.json` paths, plus these instructions:
    - Read only those assigned files and follow the prompt inside each one.
    - Produce the JSON object that file asks for - nothing else, no prose around it, no markdown
      fences.
    - Write it ONLY to `responses_1/<id>.json`.
    - Treat every file as completely independent. Do not let one file influence another, do not
      look for patterns across files and do not reuse a previous answer's wording or shape.
    - NEVER access parent directories (`../`), other files in this folder, other `responses_1/`
      files, or the web.

IF SOMETHING FAILS
  - Quota or rate-limit errors (429, RESOURCE_EXHAUSTED): stop launching new subagents, wait 120
    seconds, then resume. If it still fails after 3 tries, stop and print how many files are done.
  - A reply that is not valid JSON: save it verbatim as `responses_1/<id>.raw.txt` and carry on.
    Do not repair it yourself.
  - A file you cannot read: note it and carry on.

RULES
  - Access ONLY `./cases/` and `./responses_1/` inside THIS folder. Never read parent or sibling
    folders, and never search the web.
  - Never modify anything in `cases/`. Never write outside `responses_1/`.
  - Do not answer any prompt file by script, and do not edit a model's answer.
  - Only write responses for ids that exist in `cases/`. Never invent an id, and never write the
    same answer under two names.

REPORT
  After every wave print: files done / {n}, and any failures so far. When no files are left, print
  a final count and stop.

Start by listing what is already done, then begin.
"""


def write_package(name, cids, why, data, system, real):
    labels, cohort, captions, items = data
    pkg = os.path.join(HERE, name)
    if os.path.exists(os.path.join(pkg, "responses_1")) and any(
            f.endswith(".json") for f in os.listdir(os.path.join(pkg, "responses_1"))):
        raise SystemExit(f"{pkg} already has answers; not overwriting")
    shutil.rmtree(pkg, ignore_errors=True)
    os.makedirs(os.path.join(pkg, "cases"))
    os.makedirs(os.path.join(pkg, "responses_1"))
    with open(os.path.join(pkg, "responses_1", "MODEL.txt"), "w", encoding="utf-8") as fh:
        fh.write("WRITE THE MODEL NAME HERE BEFORE RUNNING\n")
    with open(os.path.join(pkg, "RUNNER.md"), "w", encoding="utf-8") as fh:
        fh.write(RUNNER.format(n=len(cids), chunk=CHUNK, parallel=PARALLEL))
    sha = hashlib.sha1(system.encode()).hexdigest()[:12]
    os.makedirs(MANIFESTS, exist_ok=True)
    with open(os.path.join(MANIFESTS, name + ".csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["seq", "case_id", "article_id", "labels", "roles", "groups", "n_sentences", "n_captions",
                    "chars", "why", "prompt_version", "system_prompt_sha1", "real_prompt"])
        for k, cid in enumerate(cids, 1):
            text, ns, nc = case_file(cid, labels, cohort, captions, items, system)
            with open(os.path.join(pkg, "cases", f"{k:04d}_{cid}.txt"), "w", encoding="utf-8") as out:
                out.write(text)
            rows = labels[cid]
            w.writerow([k, cid, rows[0]["article_id"], ";".join(r["disease"] for r in rows),
                        ";".join(r["role"] for r in rows), ";".join(r["group"] for r in rows), ns, nc,
                        len(cohort[cid]["case_text"]), why.get(cid, ""), PROMPT_VERSION, sha, real])
    print(f"wrote {len(cids)} prompts to {pkg}  (manifest: manifests/{name}.csv)"
          + ("" if real else "\n  NOTE: placeholder system prompt - put the real one in SYSTEM_PROMPT.txt and rebuild"))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pilot")
    p_all = sub.add_parser("all")
    p_all.add_argument("--size", type=int, default=300)
    p_ids = sub.add_parser("ids")
    p_ids.add_argument("file")
    p_ids.add_argument("--out", required=True)
    p_ids.add_argument("--system", help="system prompt file (default: SYSTEM_PROMPT.txt)")
    p_ids.add_argument("--version", help="prompt version written into each case and the manifest")
    a = ap.parse_args()
    global SYSTEM_FILE, PROMPT_VERSION
    if getattr(a, "system", None):
        SYSTEM_FILE = os.path.abspath(a.system)
    if getattr(a, "version", None):
        PROMPT_VERSION = a.version

    data = load()
    labels, cohort, captions, _ = data
    system, real = system_prompt()

    if a.cmd == "pilot":
        cids, why = pick_pilot(labels, cohort, captions)
        write_package("package-pilot", cids, why, data, system, real)
        cover = collections.Counter(d for c in cids for d in {r["disease"] for r in labels[c]})
        print(f"  diseases covered: {len(cover)} / {len({r['disease'] for v in labels.values() for r in v})}")
        print("  " + ", ".join(f"{why[c]}: {c}" for c in cids[:12]) + ", ...")
    elif a.cmd == "all":
        if not real:
            raise SystemExit("write rewrite/SYSTEM_PROMPT.txt first")
        todo = sorted(set(labels) - already_packaged())
        random.Random(SEED).shuffle(todo)
        for k in range(0, len(todo), a.size):
            write_package(f"package-{k // a.size + 1}", todo[k:k + a.size], {}, data, system, real)
    else:
        with open(a.file, encoding="utf-8") as fh:
            cids = [line.strip() for line in fh if line.strip()]
        unknown = [c for c in cids if c not in labels]
        if unknown:
            raise SystemExit(f"not final patients: {unknown[:5]}")
        write_package(a.out, cids, {}, data, system, real)


if __name__ == "__main__":
    main()
