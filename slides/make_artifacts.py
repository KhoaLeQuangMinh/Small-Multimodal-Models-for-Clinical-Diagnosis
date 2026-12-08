#!/usr/bin/env python3
"""Extract the real artifacts shown on the slides (slides/weekly_report.tex) into slides/artifacts/.

    python slides/make_artifacts.py

Nothing on a slide is typed by hand: prompts, checklist, labeller answer, masking decisions, replies and numbers are read
from the project files (Main_Pipeline/, rewrite/, prompts/, runs/, data/, docs/EXPERIMENT_RUNBOOK.md) and written as
plain-text listings (.txt, wrapped to the column width) or LaTeX fragments (.tex). Re-run it after new results arrive.
Long texts are shortened only where a line says so: "[... n more lines ...]".
"""
import collections, csv, glob, json, os, re, statistics, subprocess, sys, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "slides", "artifacts")
os.makedirs(OUT, exist_ok=True)
for _f in os.listdir(OUT):          # regenerate from scratch: no stale chunks from an earlier layout
    os.remove(os.path.join(OUT, _f))

TRAIN_EX = "PMC3664867_02"      # running example for data, masking and teacher (train case, echinococcosis)
VAL_EX = "PMC12148331_01"       # running example for prompts, RAG and fine-tuning results (validation, leptospirosis)

# characters per line for a listing in a column of the frame (two columns) at the three listing sizes
W2 = {"t": 70, "s": 60, "m": 52}      # tiny 5.6pt, small 6.6pt, medium 7.6pt (two columns)
W1 = {"t": 144, "s": 124, "m": 106}   # full width
W3 = {"t": 47}                         # three tiny columns
LN = {"t": 26, "s": 22, "m": 18}      # lines per column that fit on a frame

SUBS = {"\u202f": " ", "\u00a0": " ", "\u2009": " ", "\u200b": "", "\u2212": "-", "\u2011": "-", "\u2010": "-"}


def clean(t):
    for a, b in SUBS.items():
        t = t.replace(a, b)
    return t


def read(p):
    return clean(open(os.path.join(ROOT, p), encoding="utf-8").read())


def jl(p):
    return [json.loads(l) for l in open(os.path.join(ROOT, p), encoding="utf-8") if l.strip()]


def wrap(text, width, hang=2):
    out = []
    for line in clean(text).split("\n"):
        if not line.strip():
            out.append("")
            continue
        indent = len(line) - len(line.lstrip(" "))
        out += textwrap.wrap(line, width=width, subsequent_indent=" " * (indent + hang), break_long_words=True,
                             break_on_hyphens=False, expand_tabs=False, replace_whitespace=False) or [""]
    return "\n".join(out)


STATS = {}


def put(name, text, width=None, hang=2):
    if width:
        text = wrap(text, width, hang)
    text = clean(text).rstrip("\n") + "\n"
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(text)
    STATS[name] = text.count("\n")
    return STATS[name]


def cols(name, text, width, per_col, hang=2):
    """wrap, then cut into files name_1.txt, name_2.txt, ... (one per column): as few columns as fit, balanced in length"""
    lines = wrap(text, width, hang).split("\n")
    k = -(-len(lines) // per_col)
    per = -(-len(lines) // k)
    for n in range(k):
        put(f"{name}_{n + 1}.txt", "\n".join(lines[n * per:(n + 1) * per]))
    return k


def tex_esc(s):
    s = clean(s)
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}"}
    return "".join(rep.get(c, c) for c in s)


def trunc(l, n=96):
    return l if len(l) <= n else l[:n].rstrip() + " [...]"


def shrink_quotes(l, qmax=28):
    """cut the copied quote inside [CASE->S#: "..."] / [T1->..] / [G1->..] to qmax characters (the meaning text stays)"""
    def f(m):
        q = m.group(2)
        return m.group(1) + (q if len(q) <= qmax else q[:qmax].rstrip() + "...") + m.group(3)
    return re.sub(r'(\[(?:CASE|T\d+|G\d+)->[^:\]]+: ")(.*?)("\])', f, l)


def short_reply(reply, r_max=150, c_max=330, qmax=28):
    out = []
    for l in clean(reply.strip()).split("\n"):
        if l.strip():
            l = shrink_quotes(l, qmax)
            out.append(trunc(l, r_max if re.match(r"R\d+\.", l) else c_max if re.match(r"C\d+\.", l) else 400))
    return "\n".join(out)


def focus_reply(reply, qmax=22, c_max=300):
    """caption-free view: R lines that cite the retrieved context are kept, runs of case-only R lines are collapsed into one
    marker, candidates and the final line are kept (quotes shortened, [...] marks every cut)"""
    out, run = [], []

    def flush():
        if run:
            out.append(f"[... {run[0]}-{run[-1]}: facts from the case, [CASE] citations only ...]" if len(run) > 1
                       else f"[... {run[0]}: fact from the case ...]")
            run.clear()
    for l in clean(reply.strip()).split("\n"):
        if not l.strip():
            continue
        m = re.match(r"(R\d+)\.", l)
        if m:
            if re.search(r"\[(T\d+|G\d+)->", l):
                flush()
                out.append(trunc(shrink_quotes(l, qmax), 120))
            else:
                run.append(m.group(1))
            continue
        flush()
        out.append(trunc(shrink_quotes(l, qmax), c_max) if re.match(r"C\d+\.", l) else l)
    flush()
    return "\n".join(out)


def reflow_wrap(text, width):
    """re-flow a prompt that was hand-wrapped at ~90 columns: a deeper-indented line continues the item above it (unless that
    line is a header); each item is wrapped again with a hanging indent equal to the original continuation indent"""
    lines = clean(text).split("\n")
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            out.append("")
            i += 1
            continue
        ind = len(l) - len(l.lstrip(" "))
        header = l.rstrip().endswith(":") or (len(l.strip()) < 45 and not l.rstrip().endswith("."))
        parts, hang, j = [l.rstrip()], None, i + 1
        while not header and j < len(lines) and lines[j].strip() and len(lines[j]) - len(lines[j].lstrip(" ")) > ind:
            if hang is None:
                hang = len(lines[j]) - len(lines[j].lstrip(" "))
            parts.append(lines[j].strip())
            j += 1
        if hang is None:
            lab = re.match(r"^(\s*\S+\s{2,})\S", l)          # "  SENTENCES   text": wrapped lines align with the text
            hang = len(lab.group(1)) if lab else None
        out += textwrap.wrap(" ".join(parts), width=width, subsequent_indent=" " * (hang if hang is not None else ind + 2),
                             break_long_words=True, break_on_hyphens=False, expand_tabs=False, replace_whitespace=False) or [""]
        i = j
    return "\n".join(out)


def md_table(heading, path="docs/EXPERIMENT_RUNBOOK.md"):
    lines = read(path).split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith(heading))
    rows = []
    for l in lines[i + 1:]:
        if l.startswith("|"):
            rows.append([c.strip() for c in l.strip().strip("|").split("|")])
        elif rows:
            break
    head, body = rows[0], rows[2:]
    return [dict(zip(head, r)) for r in body]


# ------------------------------------------------------------------------------------------------------ records
recs = {r["case_id"]: r for r in jl("data/cases_final.jsonl")}
ex = recs[TRAIN_EX]

# ================================================================================ 1. DATA (Main_Pipeline)
# -- regex stage
row = next(r for r in csv.DictReader(open(os.path.join(ROOT, "Main_Pipeline/verified_74_doid_keywords.csv"), encoding="utf-8-sig"))
           if r["Disease_Name"] == "echinococcosis" and r["Role"] == "Parent_Base")
put("regex_row.txt",
    f"verified_74_doid_keywords.csv  (1 of 74 rows)\n"
    f"Disease_Name       : {row['Disease_Name']}   ({row['DOID']})\n"
    f"Label_Resolution   : {row['Label_Resolution_Rule']}   (subtypes roll up into the parent label)\n"
    f"Keyword_Count      : {row['Keyword_Count']}\n"
    f"Cleaned_Keywords   : {row['Cleaned_Keywords']}", W2["s"], 20)
coh = next(json.loads(l) for l in open(os.path.join(ROOT, "Main_Pipeline/cohort.jsonl"), encoding="utf-8") if f'"{TRAIN_EX}"' in l[:80])
cand = coh["candidates"]
cand = json.loads(cand) if isinstance(cand, str) else cand
mesh = coh["mesh_terms"] if isinstance(coh["mesh_terms"], list) else eval(coh["mesh_terms"])
kws = coh["keywords"] if isinstance(coh["keywords"], list) else eval(coh["keywords"])
put("regex_case.txt",
    f"cohort.jsonl  (patient {coh['case_index']} of {coh['n_cases']} in the article)\n"
    f"case_id      : {coh['case_id']}\n"
    f"title        : {coh['title']}\n"
    f"journal      : {coh['journal']} ({coh['year']})\n"
    f"MeSH terms   : {'; '.join(mesh)}\n"
    f"keywords     : {' | '.join(kws)}\n"
    f"candidates   : " + "; ".join(f"{c['disease']} [matched '{c['matched_keyword']}' in {c['match_source']}]" for c in cand), W2["s"], 15)

# -- checklist (echinococcosis) as in checklists_26.md
ck = read("Main_Pipeline/checklists_26.md")
sec = re.search(r"#### echinococcosis \(DOID:1496\).*?(?=\n#### )", ck, re.S).group(0)
items = re.findall(r"^\| (E\d) \| (.*?) \| .*? \|$", sec, re.M)
levels = re.findall(r"^\| (Strong|Medium|Weak) \| (.*?) \| `(.*?)` \|", sec, re.M)
srcs = [re.sub(r"\[(.*?)\]\(.*?\)", r"\1", s) for s in re.findall(r"^- Source: (.*)$", sec, re.M)]
txt = "checklists_26.md : echinococcosis (grade B-)\n\nITEMS  (what the LLM judge ticks)\n"
txt += "\n".join(f"{i}  {re.sub(r'[*][*]|[*][*]', '', t)}" for i, t in items)
txt += "\n\nRULES  (applied by code, never by the LLM)\n" + "\n".join(f"{lv:7s}{lab:20s}{rule}" for lv, lab, rule in levels)
txt += "\n\nSOURCES\n" + "\n".join("- " + s.split(" (verified")[0] for s in srcs)
cols("checklist", txt, W2["t"], LN["t"], 4)

# -- labelling prompt (one prompt = one case + one disease checklist) and the judge's answer
pf = glob.glob(os.path.join(ROOT, f"Main_Pipeline/llm_check/package-*/cases/*_{TRAIN_EX}__echinococcosis.txt"))[0]
lp = clean(open(pf, encoding="utf-8").read())
sys_part, case_part = lp.split("=== CASE ===")
head_txt, json_txt = sys_part.strip().split("Return ONLY this JSON object", 1)
n_sys = cols("label_sys", reflow_wrap(head_txt, W2["t"]) + "\nReturn ONLY this JSON object" + json_txt, W2["t"], LN["t"], 4)
cols("label_case3", case_part.strip(), W3["t"], LN["t"], 4)
resp = json.load(open(os.path.join(os.path.dirname(os.path.dirname(pf)), "responses_1", f"{TRAIN_EX}__echinococcosis.json")))
d = resp["diseases"][0]
js = ('{"case_id": "%s",\n "patient": %s,\n "diseases": [{"disease": "%s", "role": "%s",\n  "items": [\n'
      % (resp["case_id"], json.dumps(resp["patient"]), d["disease"], d["role"]))
js += ",\n".join("   " + json.dumps(it, ensure_ascii=False, separators=(",", ":")) for it in d["items"]) + "],\n"
js += '  "note": ' + json.dumps(d["note"], ensure_ascii=False) + "}]}"
cols("label_out", js, W2["t"], LN["t"], 6)
look = []
for dz in ("amebiasis", "cysticercosis"):
    r2 = json.load(open(os.path.join(os.path.dirname(os.path.dirname(pf)), "responses_1", f"{TRAIN_EX}__{dz}.json")))["diseases"][0]
    st = collections.Counter(i["status"] for i in r2["items"])
    look.append(f'"disease": "{r2["disease"]}", "role": "{r2["role"]}", {len(r2["items"])} items, all {dict(st)}')
put("label_lookalike.txt", "look-alike prompts of the same case (same format, items abbreviated):\n" + "\n".join(look), W2["s"], 4)
fl = next(json.loads(l) for l in open(os.path.join(ROOT, "Main_Pipeline/llm_check/final_labels.jsonl"), encoding="utf-8")
          if json.loads(l)["case_id"] == TRAIN_EX and json.loads(l)["disease"] == "echinococcosis")
put("label_final.txt",
    "final_labels.jsonl  (after `apply` and `finalize`)\n"
    f"case_id        : {fl['case_id']}\ndisease        : {fl['disease']}\nrole           : {fl['role']}\n"
    f"final_level    : {fl['final_level']}   (source label: {fl['source_label']})\ngroup          : {fl['group']}   (A = official Strong/Medium)\n"
    f"keep           : {fl['keep']}\nlab_proof_met  : {fl['lab_proof_met']}\nmet            : {fl['met']}\nnot_met        : {fl['not_met']}\n"
    f"species/type   : {fl['species']} / {fl['text_type']}\njudge          : {fl['model']}  ({fl['prompt_version']})", W2["s"], 18)

# ================================================================================ 2. MASKING
mp = read("rewrite/SYSTEM_PROMPT_v4.txt")
mlines = mp.split("\n")
idx = {l: i for i, l in enumerate(mlines)}
i0, i1 = idx["THINK LIKE THE DOCTOR WHO MEETS THIS PATIENT"], idx["INPUT FORMAT"]
cols("mask_goal", "\n".join(mlines[i0:i1]).strip(), W2["t"], LN["t"], 2)
j0, j1 = idx["WHAT THE VIGNETTE MUST BE"], idx["WHY LEAKAGE MATTERS"]
put("mask_goal2.txt", "\n".join(mlines[j0:j1]).strip(), W2["t"], 2)
k0, k1 = idx["THE LEAK TEST: ONE DISEASE OR A GROUP?"], idx["STRICT RULES (NO EXCEPTIONS)"]
put("mask_test.txt", "\n".join(mlines[k0:k1]).strip(), W2["t"], 2)
codes = [l for l in mlines if re.match(r"- L[1-8] ", l)]
assert len(codes) == 8
notleak = next(l for l in mlines if l.startswith("NOT leaks (keep them)"))
cols("mask_codes", "\n".join(codes), W2["t"], LN["t"], 4)
put("mask_notleak.txt", notleak, W2["t"], 2)
a0 = next(i for i, l in enumerate(mlines) if l.startswith("4. THREE ACTIONS"))
put("mask_actions.txt", "\n".join(mlines[a0:a0 + 5]).strip(), W2["t"], 2)

# decisions of the example and before/after
sent = {int(m.group(1)): m.group(2) for m in re.finditer(r"^S(\d+): (.*)$", case_part, re.M)}
acts = {s["s"]: s for s in ex["rewrite"]["sentences"]}
assert len(sent) == len(acts), (len(sent), len(acts))
rows, before = [], []
for n in sorted(sent):
    a = acts[n]
    code = a["reason"].split(":")[0]
    act = {"keep": "keep", "delete_part": "delete part", "delete_whole": "delete whole"}[a["action"]]
    dele = "; ".join(x.strip() for x in a["delete"]) if a["action"] == "delete_part" else ("whole sentence" if a["action"] == "delete_whole" else "")
    why = a["reason"].split(":", 1)[1].strip() if ":" in a["reason"] else a["reason"]
    why = re.sub(r"^KEEP:\s*", "", a["reason"]) if code == "KEEP" else why
    rows.append(f"S{n} & {act} & {tex_esc(code if code != 'KEEP' else '')} & \\textit{{{tex_esc(dele)}}} & {tex_esc(why)} \\\\")
    s = sent[n]
    if a["action"] == "keep":
        before.append(f"\\textbf{{S{n}}} {tex_esc(s)}")
    elif a["action"] == "delete_whole":
        before.append(f"\\textbf{{S{n}}} \\textcolor{{red}}{{\\sout{{{tex_esc(s)}}}}}")
    else:
        t = tex_esc(s)
        for x in a["delete"]:
            assert x in s, (n, x)
            t = t.replace(tex_esc(x), f"\\textcolor{{red}}{{\\sout{{{tex_esc(x)}}}}}", 1)
        before.append(f"\\textbf{{S{n}}} {t}")
open(os.path.join(OUT, "mask_table.tex"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
open(os.path.join(OUT, "mask_before.tex"), "w", encoding="utf-8").write(" ".join(before) + "\n")
open(os.path.join(OUT, "mask_after.tex"), "w", encoding="utf-8").write(tex_esc(ex["vignette"]["text"]) + "\n")
caps_src, caps_keep = ex["source"]["captions"], {c["c"]: c for c in ex["rewrite"]["caption_prompts"]}
cap_rows = []
for i, c in enumerate(caps_src, 1):
    k = caps_keep[i]
    cap_rows.append(f"C{i} & {'kept' if k['keep'] else 'removed'} & {tex_esc(k['use'].replace('_', ' '))} & {tex_esc(c)} \\\\")
open(os.path.join(OUT, "mask_captions.tex"), "w", encoding="utf-8").write("\n".join(cap_rows) + "\n")
cb, ca = [], []
for i, c in enumerate(caps_src, 1):
    if caps_keep[i]["keep"]:
        cb.append(f"\\textbf{{C{i}}} {tex_esc(c)}")
        ca.append(f"\\textbf{{I{len(ca) + 1}}} {tex_esc(c)}")
    else:
        cb.append(f"\\textbf{{C{i}}} \\textcolor{{red}}{{\\sout{{{tex_esc(c)}}}}}")
open(os.path.join(OUT, "mask_caps_before.tex"), "w", encoding="utf-8").write("\\par\n".join(cb) + "\n")
open(os.path.join(OUT, "mask_caps_after.tex"), "w", encoding="utf-8").write("\\par\n".join(ca) + "\n")
put("mask_note.txt", "note (model): " + ex["rewrite"]["note"], W2["s"], 6)

# ================================================================================ 5. PROMPTS (P0, P1, P2)
def split_prompt(txt):
    head, rest = txt.split("\nRULES\n", 1)
    rules, example = rest.split("\nEXAMPLE\n", 1)
    exin, reply = example.split("\nReply:\n", 1)
    return head.strip(), rules.strip(), exin.strip(), reply.strip()


P = {}
for k in ("P0", "P1", "P2"):
    reqs = jl(f"runs/val_norag_v2/requests_{k}.jsonl")
    P[k] = split_prompt(clean(reqs[0]["messages"][0]["content"]))
heads = {P[k][0] for k in P}
assert len(heads) == 1, "P0/P1/P2 share the same header"
exins = {P[k][2] for k in P}
assert len(exins) == 1, "P0/P1/P2 share the same worked example input"
cols("p_head", P["P2"][0], W2["t"], LN["t"], 2)
put("p_example_in.txt", P["P2"][2], W2["t"], 4)
cols("p_example3", P["P2"][2], W3["t"], LN["t"], 4)
for k in ("P0", "P1", "P2"):
    cols(f"p_rules_{k}", "RULES\n" + P[k][1], W2["t"], LN["t"], 4)
    put(f"p_reply_{k}.txt", "Reply:\n" + P[k][3], W2["t"], 4)
    put(f"p_reply_{k}_w.txt", "Reply:\n" + P[k][3], W1["t"], 4)
um = {r["messages"][1]["content"] for r in jl("runs/val_norag_v2/requests_P2.jsonl") if r["case_id"] == VAL_EX}
put("val_msg_norag.txt", "USER MESSAGE (no retrieved context)\n" + next(iter(um)), W2["t"], 4)
cols("val_msg3", "USER MESSAGE (no retrieved context)\n" + next(iter(um)), W3["t"], LN["t"], 4)
for k in ("P0", "P1", "P2"):
    o = next(r for r in jl(f"runs/val_norag_v2_q17/outputs/outputs_{k}.jsonl") if r["case_id"] == VAL_EX)
    sc = next(r for r in jl(f"runs/val_norag_v2_q17/scored_{k}.jsonl") if r["case_id"] == VAL_EX)
    cap = f"[{k}] Qwen3-1.7B, no RAG, thinking off | {o['out_tokens']} tokens | final: {sc['final']} | gold: {sc['gold'][0]} | format: {sc['problem'] or 'ok'}"
    put(f"val_reply_{k}.txt", cap + "\n\n" + clean(o["reply"].strip()), W2["t"], 4)
    put(f"val_reply_{k}_short.txt", cap + "\n\n" + short_reply(o["reply"], *{"P0": (95, 200, 22), "P1": (90, 130, 22), "P2": (90, 130, 10)}[k]), W2["t"], 4)

# ================================================================================ 6. RAG / TEACHER: context blocks
def trunc(l, n=96):
    return l if len(l) <= n else l[:n].rstrip() + " [...]"


def _cut(lines, keep, what):
    lines = [trunc(x) for x in lines]
    return lines if len(lines) <= keep else lines[:keep] + [f"[... {len(lines) - keep} more {what} ...]"]


def ctx_parts(msg, s_keep=3, k_keep=3, f_keep=2, g_keep=9):
    """-> (T blocks, G blocks, case) of an N4 message; long lists are cut with an explicit marker, long lines with [...]"""
    ctx, case = msg.split("\n\nCase:\n", 1)
    blocks = ctx.replace("Retrieved context:\n", "", 1).split("\n\n")
    T, G = [], []
    for b in blocks:
        lines = b.split("\n")
        if lines[0].startswith("[T"):
            o, sec, buf = [lines[0]], "S", []
            for l in lines[1:]:
                if l.startswith("Case text:"):
                    o.append(l)
                elif l.startswith("Image captions"):
                    o += _cut(buf, s_keep, "case lines")
                    buf, sec = [], "I"
                    o.append("[... image captions ...]")
                elif l.startswith("How the diagnosis was confirmed"):
                    if sec == "S":
                        o += _cut(buf, s_keep, "case lines")
                    buf, sec = [], "K"
                    o.append(l)
                elif l.startswith("Findings that supported"):
                    o += _cut(buf, k_keep, "lines")
                    buf, sec = [], "F"
                    o.append(l)
                elif sec != "I":
                    buf.append(l)
            o += _cut(buf, f_keep, "lines")
            T.append("\n".join(o))
        else:   # reference note (card): header, first lines, last line (look-alikes)
            body = lines[1:]
            if len(body) > g_keep:
                keep = body[:g_keep - 1] + [f"[... {len(body) - g_keep} more lines ...]"] + body[-1:]
            else:
                keep = body
            G.append("\n".join([lines[0]] + [trunc(x) for x in keep]))
    return "\n\n".join(T), "\n\n".join(G), case.strip()


val_req = next(r for r in jl("runs/val_n4/requests_P2.jsonl") if r["case_id"] == VAL_EX)
tT, tG, tC = ctx_parts(clean(val_req["messages"][1]["content"]), 2, 2, 1, 6)
cols("n4_val_T", tT, W2["t"], LN["t"], 4)
cols("n4_val_G", tG, W2["t"], LN["t"], 4)
put("n4_val_case.txt", "Case:\n" + tC, W2["t"], 4)
put("n4_val_case_w.txt", "Case:\n" + tC, W1["t"], 4)
ret = next(r for r in jl("runs/val_n4/retrieval.jsonl") if r["case_id"] == VAL_EX)
cards = next(r for r in jl("runs/val_n4/cards.jsonl") if r["case_id"] == VAL_EX)
put("n4_val_meta.txt",
    "retrieved (hybrid, top 2): " + "; ".join(f"T{x['rank']} {x['case_id']} = {x['gold'][0]}" for x in ret["retrieved"]) +
    f"\ncards by vote (top 3): {', '.join(cards['cards'])}\ngold: {ret['gold'][0]}", W2["s"], 4)

# library block example: the shortest past patient with 3+ confirmation lines
lib = jl("data/rag_library_v1.jsonl")
cand_lib = [x for x in lib if x["block"].count("\nK") >= 6 and len(x["block"].split()) < 190]
lb = min(cand_lib, key=lambda x: len(x["block"].split()))
put("lib_block.txt", f"[T?] {lb['block']}", W2["t"], 4)
tex = read(f"runs/teacher_train/prompts/{TRAIN_EX}.txt")
t_sys, t_user = tex.split("=== USER ===\n", 1)
t_sys = t_sys.replace("=== SYSTEM ===\n", "")
card = re.search(r"\[G2\] Disease note: echinococcosis\n(?:S\d+: .*\n)+", t_user).group(0)
put("card_echino.txt", card.strip(), W2["t"], 4)

# ================================================================================ 7. TEACHER
ts = read("prompts/teacher/P2_teacher.txt")
add = re.search(r"YOUR REPLY IS A TEACHING EXAMPLE\n(?:- .*\n)+", ts).group(0)
put("teacher_add.txt", "+ " + add.strip().replace("\n", "\n+ "), W1["s"], 4)
tT, tG, tC = ctx_parts(t_user.strip(), 1, 1, 1, 3)
cols("teacher_in_T", tT, W2["t"], LN["t"], 4)
put("teacher_in_G.txt", tG, W2["t"], 4)
put("teacher_in_case_w.txt", "Case:\n" + tC, W1["t"], 4)
put("teacher_in_case.txt", "Case:\n" + tC, W2["t"], 4)
rp = next(r for r in jl("runs/ft_data_v1/train.jsonl") if r["case_id"] == TRAIN_EX)["completion"]   # = the teacher reply (checked against the package file)
put("teacher_reply_ex.txt", clean(rp.strip()), W1["t"], 4)
tr_rec = next(r for r in jl("runs/ft_data_v1/train.jsonl") if r["case_id"] == TRAIN_EX)
assert clean(tr_rec["completion"].strip()) == clean(rp.strip()), "training target = teacher reply"
sft = ("<|im_start|>system\n" + "\n".join(tr_rec["messages"][0]["content"].split("\n")[:2]) + "\n[... P2 system prompt: role, 20 diseases, rules, layout, worked example ...]<|im_end|>\n"
       "<|im_start|>user\nRetrieved context:\n" + "\n".join(ctx_parts(clean(tr_rec["messages"][1]["content"]), 2, 1, 1, 4)[0].split("\n")[:6]) + "\n[... T2, G1, G2, G3 ...]\n\nCase:\nS1: This 38 year old immunocompetent man coming from a rural area.\n[... S2-S7, I1 ...]<|im_end|>\n"
       "<|im_start|>assistant\n<think>\n\n</think>\n\n")
put("sft_prompt.txt", sft, W2["t"], 2)
comp = clean(tr_rec["completion"].strip()).split("\n")
put("sft_reply.txt", "\n".join(comp[:3]) + "\n[... R4-R8, C1-C3 ...]\n" + comp[-1] + "<|im_end|>", W2["t"], 4)
TOK = tr_rec["tokens"]

# ================================================================================ 3/7. DISTRIBUTIONS
usable = [r for r in recs.values() if r["usable"]]
dist = collections.defaultdict(lambda: collections.Counter())
for r in usable:
    for g in r["gold"]:
        dist[g][r["split"]] += 1
order = sorted(dist, key=lambda g: -sum(dist[g].values()))
short = {"visceral leishmaniasis": "visceral leish.", "cutaneous leishmaniasis": "cutaneous leish.",
         "paracoccidioidomycosis": "paracoccidioid.", "dengue disease": "dengue"}
lab = lambda g: short.get(g, g)
rows = [f"({{{lab(g)}}},{dist[g]['train']})" for g in order]
open(os.path.join(OUT, "dist_train.tex"), "w").write(" ".join(rows))
open(os.path.join(OUT, "dist_val.tex"), "w").write(" ".join(f"({{{lab(g)}}},{dist[g]['val']})" for g in order))
open(os.path.join(OUT, "dist_test.tex"), "w").write(" ".join(f"({{{lab(g)}}},{dist[g]['test']})" for g in order))
open(os.path.join(OUT, "dist_coords.tex"), "w").write(",".join(lab(g) for g in order))
tr603 = collections.Counter((x["gold"][0] if isinstance(x["gold"], list) else x["gold"]) for x in jl("runs/ft_data_v1/train.jsonl"))
o603 = [g for g, _ in tr603.most_common()]
open(os.path.join(OUT, "t603.tex"), "w").write(" ".join(f"({{{lab(g)}}},{tr603[g]})" for g in o603))
open(os.path.join(OUT, "t603_coords.tex"), "w").write(",".join(lab(g) for g in o603))
split_tab = []
for s in ("train", "val", "test"):
    us = [r for r in usable if r["split"] == s]
    allr = [r for r in recs.values() if r["split"] == s]
    grp = collections.Counter(sorted({l["group"] for l in r["labels"] if l["disease"] in r["gold"]})[0] for r in us)
    sec = sum(not any(l["role"] == "main" for l in r["labels"]) for r in us)
    ct = collections.Counter(r["vignette"]["case_type"] for r in us)
    w = statistics.median(r["vignette"]["words"] for r in us)
    split_tab.append(f"{s} & {len(allr)} & {len(us)} & {len({r['article_id'] for r in allr})} & {grp['A']}/{grp['B']}/{grp['C']} & "
                     f"{sec} & {ct['known_disease']} & {w:g} \\\\")
open(os.path.join(OUT, "split_table.tex"), "w").write("\n".join(split_tab) + "\n")

# ================================================================================ 8. FINE-TUNING: curves, per-disease, replies
for n in ("ft1", "ft2"):
    m = json.load(open(os.path.join(ROOT, f"runs/ft/{n}/manifest.json")))
    L = [(x["step"], x["loss"]) for x in m["log"] if "loss" in x]
    sm = [(L[i][0], sum(v for _, v in L[max(0, i - 2):i + 3]) / len(L[max(0, i - 2):i + 3])) for i in range(len(L))]   # 5-step moving average
    open(os.path.join(OUT, f"loss_{n}.dat"), "w").write("step loss\n" + "\n".join(f"{s} {v:.4f}" for s, v in sm) + "\n")
    STATS[f"{n}_params"] = m["trainable_params"]


def scored(run):
    return {r["case_id"]: r for r in jl(f"runs/{run}/scored_P2.jsonl")}


base, think, ft = scored("val_n4_q17"), scored("val_n4_q17t"), scored("val_n4_ft2e3")
gold = {c: r["gold"][0] for c, r in ft.items()}
by = collections.defaultdict(lambda: [0, 0, 0, 0])
for c, g in gold.items():
    by[g][0] += 1; by[g][1] += base[c]["correct"]; by[g][2] += think[c]["correct"]; by[g][3] += ft[c]["correct"]
rows = []
for g, (n, a, t, f) in sorted(by.items(), key=lambda kv: (-kv[1][0], kv[0].lower())):
    pred = sum(1 for r in ft.values() if r["final"] == g)
    rows.append(f"{tex_esc(g)} & {n} & {a} & {t} & {f} & {pred} \\\\")
rows.append(f"\\midrule total & {sum(v[0] for v in by.values())} & {sum(v[1] for v in by.values())} & {sum(v[2] for v in by.values())} & {sum(v[3] for v in by.values())} & \\\\")
open(os.path.join(OUT, "perdisease.tex"), "w").write("\n".join(rows) + "\n")

outs = {n: {r["case_id"]: r for r in jl(f"runs/{n}/outputs/outputs_P2.jsonl")} for n in ("val_n4_q17", "val_n4_ft2e3")}
for tag, run in (("base", "val_n4_q17"), ("ft", "val_n4_ft2e3")):
    o, sc = outs[run][VAL_EX], {"val_n4_q17": base, "val_n4_ft2e3": ft}[run][VAL_EX]
    cap = (f"{'BASE Qwen3-1.7B (thinking off)' if tag == 'base' else 'FINE-TUNED (ft2, epoch 3)'}\n{o['out_tokens']} tokens | "
           f"final: {sc['final']} | gold: {sc['gold'][0]}")
    put(f"val_n4_{tag}_short.txt", cap + "\n\n" + focus_reply(o["reply"], 18, 215), W2["t"], 4)
    cols(f"val_n4_{tag}_full", cap + "\n\n" + clean(o["reply"].strip()), W2["t"], LN["t"], 4)

# ---- citation check of the fine-tuned reply (what the metric sees)
cit = ft[VAL_EX]["citations"]
cc = collections.Counter()
for grp, lst in cit.items():
    if isinstance(lst, list):
        for c in lst:
            cc[(grp, c["source"], c["how"], c["real"])] += 1
lines = [f"{g:5s} {s:5s} {h:16s} real={r}  x{n}" for (g, s, h, r), n in sorted(cc.items())]
put("cite_check.txt", "citations of the fine-tuned reply (scored_P2.jsonl)\n" + "\n".join(lines) + f"\nown (no source): {cit.get('own')}", W2["s"], 4)

# ================================================================================ tables from the runbook
def f(x):
    return x.replace("%", r"\%")


t1 = md_table("## 1. Generation")
t4 = md_table("## 4. Thinking mode")
t5 = md_table("## 5. Retrievers")
t8 = md_table("## 8. RAG experiments")
t11 = md_table("## 11. RAG experiments")
json.dump({"t1": t1, "t4": t4, "t5": t5, "t8": t8, "t11": t11}, open(os.path.join(OUT, "runbook_tables.json"), "w"), indent=1)


def score_norag(model):
    """frozen scorer, no-RAG table: {prompt: (macro, top1, top3, fail)}"""
    p = subprocess.run([sys.executable, os.path.join(ROOT, "rag/score_v2.py"), "--norag", "val_norag_v2", "--model", model,
                        "--prompts", "P0", "P1", "P2"], capture_output=True, text=True, cwd=ROOT)
    res = {}
    for l in p.stdout.split("\n"):
        m = re.match(r"\s+No RAG\s+(P\d)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)%", l)
        if m:
            res[m.group(1)] = (m.group(2), m.group(4), m.group(5), m.group(6) + r"\%")
    return res


prow = []
for r in t1:
    if r["Setup"] == "No RAG":
        prow.append((r["Model"], "off", r["Prompt"], r["Macro-F1"], r["Top-1"], r["Top-3"], f(r["Format failures"])))
for name, tag in (("Qwen3-1.7B", "q17"), ("MedPsy-1.7B", "mp17")):
    res = score_norag(tag)
    for k in ("P0", "P1", "P2"):
        prow.append((name, "off", k) + (res[k] if k in res else ("run", "in", "progress", "")))
order_m = ["Qwen3.5-4B", "Qwen2.5-3B", "Qwen3-1.7B", "MedPsy-1.7B"]
prow.sort(key=lambda r: (order_m.index(r[0]), r[2]))
lines, last = [], None
for m, th, k, a, b, c, d in prow:
    lines.append(f"{m if m != last else ''} & {k} & {a} & {b} & {c} & {d} \\\\")
    if m != last and last is not None:
        lines[-1] = "\\midrule\n" + lines[-1]
    last = m
open(os.path.join(OUT, "tab_prompts.tex"), "w").write("\n".join(lines) + "\n")

lines = []
for r in t5:
    lines.append(f"{tex_esc(r['Retriever'])} & {r['Train MRR@10']} & {r['Val MRR@10']} & {r['Val Hit@1']} & {r['Val Hit@2']} & {r['Val Hit@3']} & {r['Val Hit@5']} \\\\")
open(os.path.join(OUT, "tab_retrievers.tex"), "w").write("\n".join(lines) + "\n")

lines = []
for r in t8:
    if r["Run"] in ("W2", "W3", "V1", "V2"):
        continue
    lines.append(f"{r['Run']} & {tex_esc(r['Setting'])} & {r['Qwen3-1.7B']} & {r['MedPsy-1.7B']} & {r['Mean (1.7B)']} & {r['Qwen2.5-3B']} \\\\")
open(os.path.join(OUT, "tab_macro.tex"), "w").write("\n".join(lines) + "\n")
mm = {r["Run"]: r for r in t8}
sel = [("No RAG", "–"), ("Random patients (L1)", "L1"), ("BM25 (B1)", "B1"), ("Best retriever (L3)", "L3"),
       ("3 cards by vote (N2)", "N2"), ("Patients + cards (N4)", "N4"), ("True-disease patients (L2)", "L2")]
# ---- N4 versus no RAG, all three models (runbook tables 9 and 10)
t9 = md_table("## 9. RAG experiments")
t10 = md_table("## 10. RAG experiments")
t7 = md_table("## 7. Card choice")
lines = []
for model in ("Qwen3-1.7B", "MedPsy-1.7B", "Qwen2.5-3B"):
    r0 = next(r for r in t9 if r["Model"] == model and r["Setting"] == "No RAG")
    r4 = next(r for r in t9 if r["Model"] == model and r["Run"] == "N4")
    u4 = next(r for r in t10 if r["Model"] == model and r["Run"] == "N4")
    lines.append(f"{model} & no RAG & {r0['Macro-F1']} & {r0['Top-1']} & {r0['Top-3']} & {f(r0['Format failures'])} & & & & \\\\")
    lines.append(f" & \\textbf{{N4}} & \\textbf{{{r4['Macro-F1']}}} & {r4['Top-1']} & {r4['Top-3']} & {f(r4['Format failures'])} & "
                 f"{f(u4['Avg real citation from RAG'])} & {f(u4['Avg real citation from CASE'])} & {f(u4['Avg citation from RAG'])} & "
                 f"{f(u4['Answer unchanged'])} / {f(u4['RAG helps'])} / {f(u4['RAG harms'])} \\\\")
    lines.append("\\midrule")
open(os.path.join(OUT, "tab_n4.tex"), "w", encoding="utf-8").write("\n".join(lines[:-1]) + "\n")
open(os.path.join(OUT, "tab_cards.tex"), "w", encoding="utf-8").write(
    "\n".join(f"{tex_esc(r['Cards chosen by'])} & {r['Correct card in the 3 (val)']} \\\\" for r in t7) + "\n")
t3 = md_table("## 4. Thinking mode")
open(os.path.join(OUT, "tab_think.tex"), "w", encoding="utf-8").write(
    "\n".join(f"{r['Model']} & {r['Thinking']} & {r['Macro-F1']} & {r['Top-1']} & {r['Top-3']} & {f(r['Format failures'])} \\\\" for r in t3) + "\n")

# ---- fine-tuning results table (frozen scorers, parsed) and paired comparisons
import math


def score_student(tag, run="val_n4", norag="val_norag_v2"):
    a = subprocess.run([sys.executable, os.path.join(ROOT, "rag/score_v2.py"), "--norag", norag, "--rag", run,
                        "--model", tag, "--prompts", "P2"], capture_output=True, text=True, cwd=ROOT).stdout
    g = re.search(r"^\s+RAG\s+P2\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)%", a, re.M)
    u = re.search(r"^\s+RAG\s+P2\s+(\d+)% \(n=\d+\)\s+(\d+)% \(n=\d+\)\s+(\d+)%", a, re.M)
    t = subprocess.run([sys.executable, os.path.join(ROOT, "teacher/score_teacher.py"), "--run", run, "--tag", tag],
                       capture_output=True, text=True, cwd=ROOT).stdout
    own = re.search(r"\[OWN\] share: mean (\d+)%", t)
    wr = re.search(r"Followed a wrong context: (\d+)/(\d+) cases.*?\((\d+)%\)", t)
    man = json.load(open(os.path.join(ROOT, f"runs/{run}_{tag}/run_manifest.json")))
    toks = sorted(r["out_tokens"] for r in jl(f"runs/{run}_{tag}/outputs/outputs_P2.jsonl"))
    return {"macro": g.group(1), "top1": g.group(3), "top3": g.group(4), "fail": g.group(5), "real_rag": u.group(1),
            "real_case": u.group(2), "from_rag": u.group(3), "own": own.group(1), "wrong": f"{wr.group(1)}/{wr.group(2)}",
            "cut": man["finish_length"], "tok_med": toks[len(toks) // 2]}


ft_rows = [("Base Qwen3-1.7B, thinking off", "q17", False), ("Base Qwen3-1.7B, thinking \\textbf{on}", "q17t", False),
           ("ft1 (lr $10^{-4}$), epoch 3", "ft1e3", False), ("ft2 (lr $2\\cdot 10^{-4}$), epoch 1", "ft2e1", False),
           ("ft2, epoch 2", "ft2e2", False), ("\\textbf{ft2, epoch 3 (chosen)}", "ft2e3", True)]
lines = []
for name, tag, bold in ft_rows:
    r = score_student(tag)
    b = (lambda x: f"\\textbf{{{x}}}") if bold else (lambda x: x)
    lines.append(f"{name} & {b(r['macro'])} & {b(r['top1'])} & {b(r['top3'])} & {b(r['fail'] + chr(92) + '%')} & "
                 f"{r['real_rag']}/{r['real_case']}\\% & {r['from_rag']}\\% & {r['own']}\\% & {r['wrong']} & {r['cut']} & {r['tok_med']} \\\\")
open(os.path.join(OUT, "tab_ft.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


# ---- final test table (filled only when the three test runs exist; the test is scored once)
test_rows = [("Base Qwen3-1.7B, thinking off", "q17", False), ("Base Qwen3-1.7B, thinking \\textbf{on}", "q17t", False),
             ("\\textbf{Fine-tuned (ft2, epoch 3)}", "ft2e3", True)]
have = {tag: os.path.exists(os.path.join(ROOT, f"runs/test_n4_{tag}/outputs/outputs_P2.jsonl")) for _, tag, _ in test_rows}
lines = []
for name, tag, bold in test_rows:
    if have[tag]:
        r = score_student(tag, run="test_n4", norag="test_n4")
        b = (lambda x: f"\\textbf{{{x}}}") if bold else (lambda x: x)
        lines.append(f"{name} & {b(r['macro'])} & {b(r['top1'])} & {b(r['top3'])} & {b(r['fail'] + chr(92) + '%')} & "
                     f"{r['real_rag']}/{r['real_case']}\\% & {r['from_rag']}\\% & {r['own']}\\% & {r['wrong']} & {r['cut']} & {r['tok_med']} \\\\")
    else:
        lines.append(f"{name} & \\multicolumn{{10}}{{c}}{{\\emph{{generation running on the GPU server}}}} \\\\")
open(os.path.join(OUT, "tab_test.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
open(os.path.join(OUT, "test_status.txt"), "w", encoding="utf-8").write(json.dumps(have))

def mcnemar(a, b):
    ca, cb = scored(a), scored(b)
    only_a = sum(1 for c in ca if ca[c]["correct"] and not cb[c]["correct"])
    only_b = sum(1 for c in ca if cb[c]["correct"] and not ca[c]["correct"])
    n, k = only_a + only_b, min(only_a, only_b)
    pval = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return only_a, only_b, pval


pl = []
for name, a, b in (("base off vs ft2 e3", "val_n4_q17", "val_n4_ft2e3"),
                   ("base on vs ft2 e3", "val_n4_q17t", "val_n4_ft2e3"),
                   ("ft1 e3 vs ft2 e3", "val_n4_ft1e3", "val_n4_ft2e3")):
    oa, ob, pv = mcnemar(a, b)
    pl.append(f"{name} & {oa} & {ob} & {pv:.2f} \\\\")
open(os.path.join(OUT, "tab_paired.tex"), "w", encoding="utf-8").write("\n".join(pl) + "\n")

# paired exact tests on the test set (only when all three test runs exist)
if all(have.values()):
    tl = []
    for name, a, b in (("base off vs ft2 e3", "test_n4_q17", "test_n4_ft2e3"),
                       ("base on vs ft2 e3", "test_n4_q17t", "test_n4_ft2e3"),
                       ("base off vs base on", "test_n4_q17", "test_n4_q17t")):
        oa, ob, pv = mcnemar(a, b)
        tl.append(f"{name} & {oa} & {ob} & {pv:.2f} \\\\")
    open(os.path.join(OUT, "tab_test_paired.tex"), "w", encoding="utf-8").write("\n".join(tl).rstrip()[:-2].rstrip() + "\n")
    # per disease on the test set
    tb, tt, tf = scored("test_n4_q17"), scored("test_n4_q17t"), scored("test_n4_ft2e3")
    tgold = {c: r["gold"][0] for c, r in tf.items()}
    tby = collections.defaultdict(lambda: [0, 0, 0, 0])
    for c, g in tgold.items():
        tby[g][0] += 1; tby[g][1] += tb[c]["correct"]; tby[g][2] += tt[c]["correct"]; tby[g][3] += tf[c]["correct"]
    rows = []
    for g, (n, a, t, f_) in sorted(tby.items(), key=lambda kv: (-kv[1][0], kv[0].lower())):
        pred = sum(1 for r in tf.values() if r["final"] == g)
        rows.append(f"{tex_esc(g)} & {n} & {a} & {t} & {f_} & {pred} \\\\")
    rows.append(f"\\midrule total & {sum(v[0] for v in tby.values())} & {sum(v[1] for v in tby.values())} & "
                f"{sum(v[2] for v in tby.values())} & {sum(v[3] for v in tby.values())} & \\\\")
    open(os.path.join(OUT, "perdisease_test.tex"), "w", encoding="utf-8").write("\n".join(rows).rstrip()[:-2].rstrip() + "\n")
else:
    open(os.path.join(OUT, "tab_test_paired.tex"), "w", encoding="utf-8").write("test runs not finished & & & \n")
    open(os.path.join(OUT, "perdisease_test.tex"), "w", encoding="utf-8").write("test runs not finished & & & & \n")

ep = []
for n in ("ft1", "ft2"):
    m = json.load(open(os.path.join(ROOT, f"runs/ft/{n}/manifest.json")))
    L = {x["step"]: x["loss"] for x in m["log"] if "loss" in x}
    per = [sum(L[i] for i in range(a, a + 38)) / 38 for a in (1, 39, 77)]
    ep.append(f"{n}: " + " / ".join(f"{v:.2f}" for v in per))
open(os.path.join(OUT, "loss_epochs.tex"), "w", encoding="utf-8").write("; ".join(ep) + "\n")

# ================================================================================ pgfplots fragments
def axis_open(coords, w, h, bw, extra=""):
    return (f"\\begin{{tikzpicture}}\n\\begin{{axis}}[xbar{extra}, width={w}, height={h}, bar width={bw}, ytick=data,\n"
            f"  symbolic y coords={{{coords}}}, y dir=reverse, enlarge y limits=0.04, ymajorgrids=false, xmajorgrids,\n"
            f"  yticklabel style={{font=\\fontsize{{6}}{{7}}\\selectfont}}, xticklabel style={{font=\\fontsize{{6}}{{7}}\\selectfont}},\n"
            f"  tick align=outside, axis line style={{gray}}, major grid style={{gray!25}},")


# patients per disease and split (stacked)
cs = ",".join(lab(g) for g in order)
txt = axis_open(cs, "0.97\\textwidth", "5.6cm", "3.2pt", " stacked") + \
    "\n  legend style={at={(0.97,0.06)},anchor=south east,font=\\fontsize{6.5}{7.5}\\selectfont,draw=none,fill=white,fill opacity=0.8},\n  xlabel={usable patients (a patient with two gold diseases counts under both)}, xlabel style={font=\\fontsize{6.5}{7.5}\\selectfont}]\n"
for key, col, nm in (("train", "blue!55!black", "train"), ("val", "orange!90!black", "validation"), ("test", "green!45!black", "test")):
    txt += f"\\addplot[fill={col},draw=none] coordinates {{" + " ".join(f"({dist[g][key]},{{{lab(g)}}})" for g in order) + "};\n"
    txt += f"\\addlegendentry{{{nm}}}\n"
txt += "\\end{axis}\n\\end{tikzpicture}\n"
open(os.path.join(OUT, "chart_dist.tex"), "w").write(txt)

# the 603 training traces per disease
cs = ",".join(lab(g) for g in o603)
txt = axis_open(cs, "0.97\\textwidth", "5.6cm", "3.2pt", "") + \
    "\n  nodes near coords, nodes near coords align={horizontal}, every node near coord/.append style={font=\\fontsize{6}{7}\\selectfont},\n  xlabel={teacher traces used for training (603 in total)}, xlabel style={font=\\fontsize{6.5}{7.5}\\selectfont}, xmin=0, xmax=175]\n"
txt += "\\addplot[fill=blue!55!black,draw=none] coordinates {" + " ".join(f"({tr603[g]},{{{lab(g)}}})" for g in o603) + "};\n"
txt += "\\end{axis}\n\\end{tikzpicture}\n"
open(os.path.join(OUT, "chart_603.tex"), "w").write(txt)

# limits: mean macro-F1 of the two 1.7B models for selected setups
cs = ",".join(n for n, _ in sel)
txt = axis_open(cs, "0.78\\textwidth", "4.9cm", "8pt", "") + \
    "\n  nodes near coords={\\pgfmathprintnumber[fixed,fixed zerofill,precision=2]{\\pgfplotspointmeta}}, point meta=rawx, nodes near coords align={horizontal}, every node near coord/.append style={font=\\fontsize{7}{8}\\selectfont},\n  xlabel={validation macro-F1, mean of Qwen3-1.7B and MedPsy-1.7B (thinking on)}, xlabel style={font=\\fontsize{6.5}{7.5}\\selectfont}, xmin=0, xmax=0.9]\n"
txt += "\\addplot[fill=blue!55!black,draw=none,bar shift=0pt] coordinates {" + " ".join(f"({mm[k]['Mean (1.7B)']},{{{n}}})" for n, k in sel) + "};\n"
txt += f"\\addplot[fill=orange!90!black,draw=none,bar shift=0pt] coordinates {{({mm['N4']['Mean (1.7B)']},{{{sel[5][0]}}})}};\n"
txt += "\\end{axis}\n\\end{tikzpicture}\n"
open(os.path.join(OUT, "chart_limits.tex"), "w").write(txt)

# ---- table-row fragments: no row terminator at the very end of the file (TeX needs the closing \\ in the slide file)
for name in ("mask_table", "mask_captions", "split_table", "perdisease", "tab_prompts", "tab_retrievers", "tab_macro", "tab_n4",
             "tab_cards", "tab_think", "tab_ft", "tab_paired", "tab_test"):
    fp = os.path.join(OUT, name + ".tex")
    t = open(fp, encoding="utf-8").read().rstrip()
    assert t.endswith("\\\\"), name
    open(fp, "w", encoding="utf-8").write(t[:-2].rstrip() + "\n")

print(json.dumps({"lines": STATS, "tokens_example": TOK}, indent=0)[:3500])
