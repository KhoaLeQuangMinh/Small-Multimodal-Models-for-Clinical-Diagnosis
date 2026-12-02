"""Build the 20 disease cards (knowledge notes, cited as [G#->S#]) by code, from two fixed sources only:

    python exp2/make_cards.py        -> data/disease_cards_v1.jsonl + data/disease_cards_v1.manifest.json

  Main_Pipeline/checklists_26.md  every checklist item of the disease, in the same wording as the library's K lines
                                  (rewrite/build_rewrite.checklist_items); items marked (recorded) are left out
                                  because no case-definition rule uses them
  Main_Pipeline/llm_check.py      LAB_PROOF_ITEMS: which items are laboratory proof (read as data, not imported)
  Main_Pipeline/lookalike_map.csv look-alike pairs (StatPearls differential diagnoses), both directions

Card lines: "Supports the diagnosis: <item>" for each non-laboratory item, then "Confirms the diagnosis (laboratory
proof): <item>", then one "Look-alikes to rule out: a; b; c" line. Nothing is written by hand or by an LLM.
"""
import ast, collections, csv, os, re

from common import CARDS, ROOT, load_records, sha256, write_json, write_jsonl
from build_rewrite import checklist_items, CHECKLISTS  # noqa: E402

LLM_CHECK = os.path.join(ROOT, "Main_Pipeline", "llm_check.py")
LOOKALIKE = os.path.join(ROOT, "Main_Pipeline", "lookalike_map.csv")


def lab_proof_items():
    tree = ast.parse(open(LLM_CHECK, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "LAB_PROOF_ITEMS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("LAB_PROOF_ITEMS not found in llm_check.py")


def recorded_items():
    """{disease: {item ids marked (recorded)}} from the checklist tables"""
    out = collections.defaultdict(set)
    for section in re.split(r"^#### ", open(CHECKLISTS, encoding="utf-8").read(), flags=re.M)[1:]:
        name = section.split(" (DOID")[0]
        for line in section.splitlines():
            m = re.match(r"^\| ([A-Za-z]+\d+|NX) \| (.+) \|$", line)
            if m and "**(recorded)**" in m.group(2).split(" | ")[0]:
                out[name].add(m.group(1))
    return out


def main():
    diseases = sorted({d for r in load_records() for d in r["gold"]}, key=str.lower)
    items, lab, rec = checklist_items(), lab_proof_items(), recorded_items()
    partners = collections.defaultdict(set)
    for row in csv.DictReader(open(LOOKALIKE, encoding="utf-8")):
        partners[row["disease"]].add(row["lookalike"])
        partners[row["lookalike"]].add(row["disease"])
    cards = []
    for d in diseases:
        assert d in items and d in lab, f"no checklist for {d}"
        keep = [(code, text) for code, text in items[d].items() if code not in rec[d]]
        lines = [f"Supports the diagnosis: {t}" for c, t in keep if c not in lab[d]]
        lines += [f"Confirms the diagnosis (laboratory proof): {t}" for c, t in keep if c in lab[d]]
        if partners[d]:
            lines.append("Look-alikes to rule out: " + "; ".join(sorted(partners[d], key=str.lower)))
        cards.append({"disease": d, "lines": lines,
                      "items": [c for c, _ in keep], "left_out_recorded": sorted(rec[d])})
    write_jsonl(CARDS, cards)
    write_json(CARDS.replace(".jsonl", ".manifest.json"), {
        "version": "disease-cards-v1", "n_cards": len(cards),
        "sources": {os.path.relpath(p, ROOT): sha256(p) for p in (CHECKLISTS, LLM_CHECK, LOOKALIKE)},
        "sha256": {os.path.relpath(CARDS, ROOT): sha256(CARDS)}})
    for c in cards:
        print(f"{c['disease']:25s} {len(c['lines']):3d} lines  ~{sum(len(x.split()) for x in c['lines'])} words"
              f"  left out (recorded): {c['left_out_recorded'] or '-'}")


if __name__ == "__main__":
    main()
