"""Shared settings and helpers for the RAG experiments (docs/RAG_EXPERIMENT_PLAN.md).

Nothing here changes the frozen scorer (docs/METRICS_FROZEN.md); the experiment code only builds inputs, runs models
and calls the frozen scripts.
"""
import hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "runs")
DATA = os.path.join(ROOT, "data")
EXP = os.path.join(RUNS, "exp2")                    # offline retrieval results, decisions, run log
for _p in ("rag", "rewrite", "exp1"):
    sys.path.insert(0, os.path.join(ROOT, _p))

SEED = 0
RRF_K = 60
HYBRID_WEIGHTS = (0.25, 0.5, 0.75)                  # BM25 weight w; the embedder gets 1 - w
TOP_SAVE_TRAIN = 50                                 # ranked library patients kept per train query (val keeps all)
VOTE_TOP = 20                                       # card choice b: patients that vote
N_CARDS = 3
N_CASES = 150
PROMPT = os.path.join(ROOT, "prompts", "v2", "P2_structured.txt")
LIBRARY = os.path.join(DATA, "rag_library_v1.jsonl")
CARDS = os.path.join(DATA, "disease_cards_v1.jsonl")
CASES = os.path.join(DATA, "cases_final.jsonl")
NO_RAG = "val_norag_v2"
EMBED_INPUTS = os.path.join(EXP, "embed_inputs.jsonl")
LEGACY_RUNS = {"val_norag_v2_q25", "val_rag_v2_q25"}  # reused runs from exp1/run_vllm.py (no run manifest)
ALLOW_SIMULATED = bool(os.environ.get("EXP2_ALLOW_SIMULATED"))  # only for pipeline tests in a sandbox copy

# generation: model tag -> model and pinned revision (q25 = the snapshot the earlier runs used)
MODELS = {
    "q25": {"hf": "Qwen/Qwen2.5-3B-Instruct", "revision": "aa8e72537993ba99e69dfaafa59ed015b17504d1", "thinking": False},
    "q17": {"hf": "Qwen/Qwen3-1.7B", "revision": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e", "thinking": False},
    "q17t": {"hf": "Qwen/Qwen3-1.7B", "revision": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e", "thinking": True},
    "mp17": {"hf": "qvac/MedPsy-1.7B", "revision": "a5c305c5d100f469febe0c8f74a229b7edd0f259", "thinking": False,
             "chat_template_from": "q17"},
    "mp17t": {"hf": "qvac/MedPsy-1.7B", "revision": "a5c305c5d100f469febe0c8f74a229b7edd0f259", "thinking": True,
              "chat_template_from": "q17"},
}
# MedPsy's own template = Qwen3-1.7B's + one added system line ("You are MedPsy, ..."); same vocabulary. It runs with
# Qwen3-1.7B's template so both 1.7B models get byte-identical prompts (run_gen.py checks this for every request).
MAX_MODEL_LEN = 32768
GPU_UTIL = 0.9
GREEDY = {"temperature": 0.0}                                         # thinking off, and q25
THINKING = {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0.0}  # thinking on (Qwen3 guidance: no greedy)

# retrieval embedders: pinned revisions; pooling and query instruction as in each model card
EMBEDDERS = {
    "bioclinical": {"hf": "thomas-sounack/BioClinical-ModernBERT-base",
                    "revision": "c3648aa87af95837c809e6f0c5f85d08160db437", "pooling": "mean", "max_len": 8192,
                    "task_patient": None, "task_card": None},
    "neuml": {"hf": "NeuML/bioclinical-modernbert-base-embeddings",
              "revision": "048ad4491de0fb4e2695bfe4705da67caf4804b8", "pooling": "mean", "max_len": 8192,
              "task_patient": None, "task_card": None},
    "qwen3emb": {"hf": "Qwen/Qwen3-Embedding-0.6B", "revision": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
                 "pooling": "last", "max_len": 8192,
                 "task_patient": "Given a patient case, retrieve past patients with the same diagnosis",
                 "task_card": "Given a patient case, retrieve the description of the disease the patient most likely has"},
}


def model_cfg(tag):
    """'q17t_s1' -> settings of q17t with sampling seed 1 (seed 0 when there is no _s suffix)"""
    m = re.fullmatch(r"([a-z0-9]+?)(?:_s(\d+))?", tag)
    if not m or m.group(1) not in MODELS:
        raise SystemExit(f"unknown model tag {tag!r}; known: {sorted(MODELS)} (+ _s<seed>)")
    cfg = dict(MODELS[m.group(1)], base_tag=m.group(1), seed=int(m.group(2) or 0))
    if cfg["seed"] and not cfg["thinking"]:
        raise SystemExit(f"{tag}: seed runs only make sense with thinking on (greedy decoding has no seed)")
    return cfg


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def load_records():
    return read_jsonl(CASES)


def val_records(recs):
    """the 150 validation cases (all usable); the test split is never read by the experiment code"""
    val = sorted((r for r in recs if r["split"] == "val" and r["usable"]), key=lambda r: r["case_id"])
    assert len(val) == N_CASES, len(val)
    return val


def train_queries(recs):
    """usable train patients: their masked case is the query in the leave-one-article-out retrieval check"""
    return sorted((r for r in recs if r["split"] == "train" and r["usable"]), key=lambda r: r["case_id"])


def query_text(r):
    """the retrieval query: masked case + kept image captions (identical to rag/build_rag_requests.py)"""
    return (r["vignette"]["text"] + " " + " ".join(r["vignette"]["captions"])).strip()


def card_text(card):
    """a disease card as one text, for matching cases against cards"""
    return f"Disease note: {card['disease']}. " + " ".join(card["lines"])


def card_block(card, i):
    return f"[G{i}] Disease note: {card['disease']}\n" + "\n".join(f"S{j}: {x}" for j, x in enumerate(card["lines"], 1))


def verify_frozen():
    """the frozen scorer files must match docs/METRICS_FROZEN.md before any scoring"""
    doc = open(os.path.join(ROOT, "docs", "METRICS_FROZEN.md"), encoding="utf-8").read()
    pinned = re.findall(r"^\| `([^`]+)` \| ([0-9a-f]{12}) \|$", doc, re.M)
    if len(pinned) != 5:
        raise SystemExit(f"expected 5 frozen files in docs/METRICS_FROZEN.md, found {len(pinned)}")
    bad = [p for p, h in pinned if sha256(os.path.join(ROOT, p))[:12] != h]
    if bad:
        raise SystemExit(f"FROZEN FILES CHANGED: {bad} (see docs/METRICS_FROZEN.md)")
    return dict(pinned)


def check_outputs(rfile, ofile):
    """an outputs file is complete: one valid row per request, same case ids in the same order -> (ok, reason)"""
    try:
        outs, reqs = read_jsonl(ofile), read_jsonl(rfile)
    except (OSError, ValueError) as e:
        return False, f"unreadable ({e})"
    if [o.get("case_id") for o in outs] != [r["case_id"] for r in reqs]:
        return False, f"{len(outs)} rows / case ids do not match the {len(reqs)} requests"
    if not all(isinstance(o.get("reply"), str) and isinstance(o.get("out_tokens"), int) for o in outs):
        return False, "a row has no reply text or token count"
    return True, ""


def check_run(folder, tag):
    """outputs of runs/<folder>_<tag> are complete and are exactly what the run manifest recorded, made from the local
    request file. Legacy runs (no manifest) are accepted only from LEGACY_RUNS. Returns the manifest (or {"legacy": True})."""
    rdir = os.path.join(RUNS, f"{folder}_{tag}")
    rfile = os.path.join(RUNS, folder, "requests_P2.jsonl")
    ofile = os.path.join(rdir, "outputs", "outputs_P2.jsonl")
    if not os.path.exists(ofile):
        raise SystemExit(f"missing outputs: {ofile}")
    ok, why = check_outputs(rfile, ofile)
    if not ok:
        raise SystemExit(f"{ofile}: {why}")
    mpath = os.path.join(rdir, "run_manifest.json")
    if not os.path.exists(mpath):
        if f"{folder}_{tag}" not in LEGACY_RUNS:
            raise SystemExit(f"{rdir}: no run_manifest.json")
        return {"legacy": True}
    m = json.load(open(mpath))
    if m.get("tag") != tag:
        raise SystemExit(f"{mpath}: manifest is for tag {m.get('tag')}, not {tag}")
    if m["outputs"]["sha256"] != sha256(ofile):
        raise SystemExit(f"{ofile}: changed since the run (checksum differs from the manifest)")
    if m["requests"]["sha256"] != sha256(rfile):
        raise SystemExit(f"{rfile}: differs from the request file the run used")
    if m.get("simulated") and not ALLOW_SIMULATED:
        raise SystemExit(f"{rdir}: SIMULATED outputs (pipeline test), not a real run")
    return m


# --- setup pin: every input the experiment depends on, checked before each local step --------------------------------
SETUP_FILE = os.path.join(ROOT, "exp2", "SETUP.sha256.json")
SETUP_PATHS = [
    "data/cases_final.jsonl", "data/rag_library_v1.jsonl", "data/disease_cards_v1.jsonl", "prompts/v2/P2_structured.txt",
    "runs/val_norag_v2/requests_P2.jsonl", "runs/val_rag_v2/requests_P2.jsonl",              # existing request folders
    "runs/val_norag_v2_q25/outputs/outputs_P2.jsonl", "runs/val_rag_v2_q25/outputs/outputs_P2.jsonl",  # reused runs
    "rag/build_rag_requests.py", "rewrite/check_rewrite.py", "rewrite/build_rewrite.py",     # imported by the code
    "Main_Pipeline/disease_terms.py", "Main_Pipeline/verified_74_doid_keywords.csv",         # read by check_rewrite
    "Main_Pipeline/checklists_26.md", "Main_Pipeline/llm_check.py", "Main_Pipeline/lookalike_map.csv",  # card sources
    "exp2/common.py", "exp2/make_cards.py", "exp2/retrieval.py", "exp2/embed.py", "exp2/build.py", "exp2/run_gen.py",
    "exp2/choose.py", "exp2/fill_runbook.py", "exp2/fetch.py", "exp2/remote.sh", "exp2/sync.sh",
]


def setup_hashes():
    return {p: sha256(os.path.join(ROOT, p)) for p in SETUP_PATHS}


def verify_setup():
    """frozen scorer + every pinned input unchanged since exp2/pin_setup.py; refuses to continue otherwise"""
    verify_frozen()
    if not os.path.exists(SETUP_FILE):
        raise SystemExit("the setup is not pinned yet: python exp2/pin_setup.py")
    pinned = json.load(open(SETUP_FILE))["sha256"]
    now = setup_hashes()
    bad = sorted(p for p in set(pinned) | set(now) if pinned.get(p) != now.get(p))
    if bad:
        raise SystemExit(f"SETUP CHANGED since it was pinned: {bad} (see {os.path.relpath(SETUP_FILE, ROOT)})")
