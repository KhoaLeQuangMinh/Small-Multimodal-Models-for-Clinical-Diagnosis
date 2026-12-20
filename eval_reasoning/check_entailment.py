"""Check 1: Claim-to-Quote Entailment (ReCEval-style) using a pretrained NLI model.

Evaluates every R-line (`R#. [SOURCE->LINE: "quote"] <claim>`) in the existing test_n4 outputs
for Base off (q17), Base on (q17t), and Fine-tuned (ft2e3) against the actual prompt line.

Run on blackwell GPU:
    ~/slm/.venv/bin/python eval_reasoning/check_entailment.py              # test_n4 (default)
    ~/slm/.venv/bin/python eval_reasoning/check_entailment.py --split val  # val_n4 -> *_val.* output files
"""
import argparse, collections, json, os, re, sys
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rag"))
from cite_check import strip_echo  # noqa: E402

LINE_RE = re.compile(r"^([SIK]\d+): (.*)$")


def parse_units(message):
    """Exact copy of rag/units.py parse_units (avoids importing rewrite/Main_Pipeline)."""
    ctx, _, case = message.partition("\n\nCase:\n")
    units, cur = {"CASE": {}}, None
    for line in ctx.splitlines():
        m = re.match(r"^\[([TG]\d+)\] ", line)
        if m:
            cur = m.group(1)
            units[cur] = {}
            continue
        m = LINE_RE.match(line)
        if m and cur:
            units[cur][m.group(1)] = re.sub(r"\s*\[[SI]\d+(?:, [SI]\d+)*\]$", "", m.group(2))
    for line in case.splitlines():
        m = LINE_RE.match(line)
        if m:
            units["CASE"][m.group(1)] = m.group(2)
    return units

MODEL_ID = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
RLINE = re.compile(
    r'^\s*R(\d+)\.\s*\[\s*(CASE|[TG]\d+)\s*->\s*([SIK]\d+)\s*:\s*["“]([^"”]*)["”]\s*\]\s*(.+?)\s*$',
    re.M,
)
HEADER = re.compile(r"^\[([TG]\d+)\]\s*(.+)$")
TAGS = ["q17", "q17t", "ft2e3"]


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def parse_headers(message):
    hdrs = {}
    ctx, _, _ = message.partition("\n\nCase:\n")
    for line in ctx.splitlines():
        m = HEADER.match(line)
        if m:
            hdrs[m.group(1)] = m.group(2).strip()
    return hdrs


def extract_r_claims(reply, units, headers):
    text, _ = strip_echo(reply)
    # Stop before Candidates: if present
    c_idx = re.search(r"^\s*Candidates\s*:", text, re.M | re.I)
    r_block = text[: c_idx.start()] if c_idx else text
    items = []
    for m in RLINE.finditer(r_block):
        rnum, src, addr, quote, claim = m.groups()
        claim = claim.strip()
        if not claim:
            continue
        kind = "case" if src == "CASE" else "rag"
        if src not in units or addr not in units[src]:
            items.append({
                "r": int(rnum), "src": src, "addr": addr, "kind": kind,
                "quote": quote, "claim": claim, "premise": None, "status": "bad_address",
            })
            continue
        line_text = units[src][addr]
        if src in headers:
            premise = f"{headers[src]}. {line_text}"
        else:
            premise = line_text
        items.append({
            "r": int(rnum), "src": src, "addr": addr, "kind": kind,
            "quote": quote, "claim": claim, "premise": premise, "status": "ok",
        })
    return items


@torch.no_grad()
def run_nli(model, tok, pairs, device, batch_size=64):
    id2label = {int(k): v.lower() for k, v in model.config.id2label.items()}
    results = []
    for i in range(0, len(pairs), batch_size):
        batch = pairs[i : i + batch_size]
        enc = tok(
            [p for p, _ in batch],
            [h for _, h in batch],
            truncation=True,
            max_length=512,
            padding=True,
            return_tensors="pt",
        ).to(device)
        logits = model(**enc).logits
        probs = torch.softmax(logits, dim=-1).cpu().tolist()
        for pr in probs:
            best = max(range(len(pr)), key=lambda j: pr[j])
            lbl = id2label[best]
            results.append({"label": lbl, "probs": {id2label[j]: round(pr[j], 4) for j in range(len(pr))}})
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["test", "val"], default="test")
    split = ap.parse_args().split
    suffix = "" if split == "test" else f"_{split}"  # test keeps the original file names
    out_dir = os.path.join(ROOT, "runs", "reasoning_eval")
    os.makedirs(out_dir, exist_ok=True)

    reqs = {r["case_id"]: r["messages"][1]["content"] for r in read_jsonl(os.path.join(ROOT, f"runs/{split}_n4/requests_P2.jsonl"))}
    units_map = {cid: parse_units(msg) for cid, msg in reqs.items()}
    headers_map = {cid: parse_headers(msg) for cid, msg in reqs.items()}

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading NLI model {MODEL_ID} on {device}...")
    tok = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_ID, torch_dtype=torch.float16 if device == "cuda" else torch.float32
    ).to(device)
    model.eval()

    summary = {}
    flagged_lines = []

    for tag in TAGS:
        outs = read_jsonl(os.path.join(ROOT, f"runs/{split}_n4_{tag}/outputs/outputs_P2.jsonl"))
        all_rows = []
        valid_idx = []
        pairs = []
        for o in outs:
            cid = o["case_id"]
            items = extract_r_claims(o["reply"], units_map[cid], headers_map[cid])
            for it in items:
                it["case_id"] = cid
                if it["status"] == "ok":
                    valid_idx.append(len(all_rows))
                    pairs.append((it["premise"], it["claim"]))
                all_rows.append(it)

        print(f"[{tag}] Scoring {len(pairs)} R-lines (plus {len(all_rows) - len(pairs)} bad_address)...")
        preds = run_nli(model, tok, pairs, device)
        for idx, pred in zip(valid_idx, preds):
            all_rows[idx]["nli_label"] = pred["label"]
            all_rows[idx]["nli_probs"] = pred["probs"]

        # Save detailed JSONL
        with open(os.path.join(out_dir, f"entailment_{tag}{suffix}.jsonl"), "w", encoding="utf-8") as f:
            for r in all_rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

        def agg(subset):
            n = len(subset)
            c = collections.Counter(r.get("nli_label", "bad_address") for r in subset)
            if n == 0:
                return {"n": 0}
            return {
                "n": n,
                "supported_pct": round(100 * c["entailment"] / n, 1),
                "unsupported_pct": round(100 * c["neutral"] / n, 1),
                "contradicted_pct": round(100 * c["contradiction"] / n, 1),
                "bad_address_pct": round(100 * c["bad_address"] / n, 1),
                "counts": dict(c),
            }

        summary[tag] = {
            "all": agg(all_rows),
            "case": agg([r for r in all_rows if r["kind"] == "case"]),
            "rag": agg([r for r in all_rows if r["kind"] == "rag"]),
        }
        print(f"  ALL : {summary[tag]['all']}")
        print(f"  CASE: {summary[tag]['case']}")
        print(f"  RAG : {summary[tag]['rag']}")

        if tag == "ft2e3":
            bad = [r for r in all_rows if r.get("nli_label") in ("neutral", "contradiction")]
            for r in bad[:30]:
                flagged_lines.append(
                    f"[{r['case_id']} R{r['r']} {r['src']}->{r['addr']} | {r['nli_label'].upper()}]\n"
                    f"  PREMISE: {r['premise']}\n"
                    f"  QUOTE  : {r['quote']}\n"
                    f"  CLAIM  : {r['claim']}\n"
                )

    with open(os.path.join(out_dir, f"entailment_summary{suffix}.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(out_dir, f"entailment_flagged_sample{suffix}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(flagged_lines))
    print(f"Saved entailment_summary{suffix}.json and entailment_flagged_sample{suffix}.txt")


if __name__ == "__main__":
    main()
