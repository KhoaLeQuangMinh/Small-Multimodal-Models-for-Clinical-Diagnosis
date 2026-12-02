"""Fill the result tables 4-10 of docs/EXPERIMENT_RUNBOOK.md from the frozen scorers (no number is typed by hand).

    python exp2/fill_runbook.py            # fills every cell whose run exists; others stay empty
    python exp2/fill_runbook.py --final    # also writes "–" in rows that were not run (skipped or conditional)

Tables 4, 8, 9, 10: rag/score_v2.py (frozen) is run for each run and model and its printed lines are parsed; "Uses
CASE" comes from rag/score_extra.py (frozen). Table 8's macro-F1 and mean use the frozen exp1/score.macro_f1 on the
per-case files, as exp2/choose.py does. Tables 5-7: runs/exp2/retrieval_metrics.json.
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import EXP, NO_RAG, ROOT, RUNS, check_run, verify_setup  # noqa: E402
from build import SPECS  # noqa: E402
from choose import load_dec, mf1  # noqa: E402

RUNBOOK = os.path.join(ROOT, "docs", "EXPERIMENT_RUNBOOK.md")
GEN = re.compile(r"^\s+(No RAG|RAG)\s+P2\s+(\d\.\d\d)\s+(\d\.\d\d)\s+(\d\.\d\d)\s+(\d\.\d\d)\s+(\d+)%\s*$")
USE = re.compile(r"^\s+RAG\s+P2\s+(\S+) \(n=\d+\)\s+(\S+) \(n=\d+\)\s+(\d+)%\s+(\d+)%\s+(\d+)%\s+(\d+)%\s*$")
EXTRA = re.compile(r"^(\S+)\s+150\s+(\d+)% \(\d+\)")
MODELS = {"Qwen3-1.7B": "q17", "MedPsy-1.7B": "mp17", "Qwen2.5-3B": "q25"}
RUN_IDS = ["B1", "L1", "L2", "L3", "K1", "K3", "K5", "D3", "W1", "W2", "W3", "N1", "N2", "N3", "N4"]
pct = lambda s: "–" if s.startswith("nan") else s


def folder(run_id):
    return SPECS[run_id]["folder"]


def done(fold, tag):
    return os.path.exists(os.path.join(RUNS, f"{fold}_{tag}", "outputs", "outputs_P2.jsonl"))


def score(rag, tag):
    check_run(NO_RAG, tag)
    if rag:
        check_run(rag, tag)
    cmd = [sys.executable, os.path.join(ROOT, "rag", "score_v2.py"), "--norag", "val_norag_v2", "--model", tag, "--prompts", "P2"]
    if rag:
        cmd += ["--rag", rag]
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, check=True).stdout
    gen = {m.group(1): list(m.groups()[1:]) for m in map(GEN.match, out.splitlines()) if m}
    use = next((list(m.groups()) for m in map(USE.match, out.splitlines()) if m), None)
    return gen, use


def uses_case(fold, tag):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "rag", "score_extra.py"), "--runs", fold, "--models", tag],
                         capture_output=True, text=True, cwd=ROOT, check=True).stdout
    return next(m.group(2) + "%" for m in map(EXTRA.match, out.splitlines()) if m)


class Book:
    def __init__(self):
        self.lines = open(RUNBOOK, encoding="utf-8").read().split("\n")

    def set(self, heading, key, values):
        start = next(i for i, l in enumerate(self.lines) if l.startswith("## ") and heading in l)
        for i in range(start + 1, len(self.lines)):
            l = self.lines[i]
            if l.startswith("## "):
                break
            if not l.startswith("|"):
                continue
            cells = [c.strip() for c in l.strip().strip("|").split("|")]
            if cells[:len(key)] == key:
                assert len(cells) == len(key) + len(values), (heading, key, values)
                self.lines[i] = "| " + " | ".join(key + [str(v) for v in values]) + " |"
                return
        raise KeyError((heading, key))

    def blank_to_dash(self, heading, key):
        start = next(i for i, l in enumerate(self.lines) if l.startswith("## ") and heading in l)
        for i in range(start + 1, len(self.lines)):
            if self.lines[i].startswith("## "):
                break
            cells = [c.strip() for c in self.lines[i].strip().strip("|").split("|")]
            if self.lines[i].startswith("|") and cells[:len(key)] == key:
                self.lines[i] = "| " + " | ".join(c if c else "–" for c in cells) + " |"

    def save(self):
        open(RUNBOOK, "w", encoding="utf-8").write("\n".join(self.lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    verify_setup()
    book, dec, filled = Book(), load_dec(), []

    # 4. thinking mode
    for name, base in (("Qwen3-1.7B", "q17"), ("MedPsy-1.7B", "mp17")):
        for on in (False, True):
            tag = base + ("t" if on else "")
            if done("val_norag_v2", tag):
                gen, _ = score(None, tag)
                book.set("4. Thinking mode", [name, "on" if on else "off"], gen["No RAG"][:4] + [gen["No RAG"][4] + "%"])
                filled.append(f"T4 {name} {tag}")

    # 5-7. retrieval
    mpath = os.path.join(EXP, "retrieval_metrics.json")
    if os.path.exists(mpath):
        m = json.load(open(mpath))
        names = {"BM25": "bm25", "BioClinical-ModernBERT-base": "bioclinical",
                 "BioClinical-ModernBERT embeddings (NeuML)": "neuml", "Qwen3-Embedding-0.6B": "qwen3emb"}
        for w in ("0.25", "0.5", "0.75"):
            names[f"Hybrid, BM25 weight {w}"] = next(k for k in m["retrievers"] if k.startswith("hybrid_") and k.endswith(f"_w{w}"))
        for row, k in names.items():
            t, v = m["retrievers"][k]["train"], m["retrievers"][k]["val"]
            book.set("5. Retrievers", [row], [f"{t['MRR@10']:.2f}", f"{v['MRR@10']:.2f}"] +
                     [f"{v[x]:.2f}" for x in ("Hit@1", "Hit@2", "Hit@3", "Hit@5", "Hit@10", "P@1", "P@2")])
        for row, k in (("Plain", "plain"), ("Diverse", "diverse")):
            book.set("6. Plain vs diverse", [row], [f"{m['R5'][k]['Hit@3']:.2f}", f"{m['R5'][k]['different_diseases']:.2f}"])
        for row, k in (("Disease vote over the top 20 patients", "vote"), ("Case vs card, BM25", "sim_bm25"),
                       ("Case vs card, BioClinical-ModernBERT-base", "sim_bioclinical"),
                       ("Case vs card, BioClinical-ModernBERT embeddings (NeuML)", "sim_neuml"),
                       ("Case vs card, Qwen3-Embedding-0.6B", "sim_qwen3emb")):
            book.set("7. Card choice", [row], [f"{m['R6'][k]:.2f}"])
        filled.append("T5-T7")

    # 8-10. RAG experiments
    if "mode" in dec:
        tagof = {"Qwen3-1.7B": dec["mode"]["tags"]["q17"], "MedPsy-1.7B": dec["mode"]["tags"]["mp17"], "Qwen2.5-3B": "q25"}
        t17 = [tagof["Qwen3-1.7B"], tagof["MedPsy-1.7B"]]
        rows8 = {}
        for name, tag in tagof.items():
            if done("val_norag_v2", tag):
                gen, _ = score(None, tag)
                book.set("9. RAG experiments: diagnosis", [name, "–", "No RAG"], gen["No RAG"][:4] + [gen["No RAG"][4] + "%"])
                rows8.setdefault("–", {})[name] = mf1("val_norag_v2", tag)
            for rid in RUN_IDS:
                fold = folder(rid)
                if not done(fold, tag):
                    continue
                gen, use = score(fold, tag)
                setting = next(c.strip() for c in [l for l in book.lines if l.startswith(f"| {name} | {rid} |")][0].split("|")[3:4])
                book.set("9. RAG experiments: diagnosis", [name, rid, setting], gen["RAG"][:4] + [gen["RAG"][4] + "%"])
                book.set("10. RAG experiments: use of RAG", [name, rid, setting],
                         [uses_case(fold, tag), pct(use[0]), pct(use[1]), use[2] + "%", use[3] + "%", use[4] + "%", use[5] + "%"])
                rows8.setdefault(rid, {})[name] = mf1(fold, tag)
                filled.append(f"{rid} {tag}")
        for rid, vals in rows8.items():
            q17v, mpv, q25v = (vals.get(n) for n in ("Qwen3-1.7B", "MedPsy-1.7B", "Qwen2.5-3B"))
            mean = f"{(q17v + mpv) / 2:.2f}" if q17v is not None and mpv is not None else ""
            f = lambda x: "" if x is None else f"{x:.2f}"
            key = ["–", "No RAG"] if rid == "–" else [rid, next(c.strip() for c in [l for l in book.lines if l.startswith(f"| {rid} |")][0].split("|")[2:3])]
            book.set("8. RAG experiments: macro-F1", key, [f(q17v), f(mpv), mean, f(q25v)])
        # seeds (thinking on): mean of seeds 0-2
        if dec["mode"]["thinking"]:
            for rid, fold in (("V1", NO_RAG), ("V2", dec["final"]["winner_folder"] if "final" in dec else None)):
                if fold and all(done(fold, f"{t}{s}") for t in t17 for s in ("", "_s1", "_s2")):
                    v = [sum(mf1(fold, f"{t}{s}") for s in ("", "_s1", "_s2")) / 3 for t in t17]
                    setting = "No RAG, seeds 0–2 (mean)" if rid == "V1" else "Final, seeds 0–2 (mean)"
                    book.set("8. RAG experiments: macro-F1", [rid, setting], [f"{v[0]:.2f}", f"{v[1]:.2f}", f"{sum(v) / 2:.2f}", "–"])
    if a.final:
        for rid in RUN_IDS + ["V1", "V2"]:
            row = [l for l in book.lines if l.startswith(f"| {rid} |")]
            if row:
                book.blank_to_dash("8. RAG experiments: macro-F1", [rid])
            for name in MODELS:
                book.blank_to_dash("9. RAG experiments: diagnosis", [name, rid])
                book.blank_to_dash("10. RAG experiments: use of RAG", [name, rid])
        for name in ("Qwen3-1.7B", "MedPsy-1.7B"):
            book.blank_to_dash("4. Thinking mode", [name])
    book.save()
    print("filled:", ", ".join(filled) or "nothing yet")


if __name__ == "__main__":
    main()
