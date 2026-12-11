"""Rich, step-specific content, mini SVG diagrams, verified result tables, and concrete examples
for each of the 32 clickable nodes in detail diagrams d1..d4.
"""
import html


def _mini_svg(view_h: int, body: str) -> str:
    return (
        f'<svg viewBox="0 0 640 {view_h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;min-width:0;height:auto;display:block;">'
        f'<defs>'
        f'<marker id="ms-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#4f5d75"/></marker>'
        f'<marker id="ms-acc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#bf4520"/></marker>'
        f'</defs>'
        f'<rect width="640" height="{view_h}" rx="6" fill="#f5f5f5"/>'
        f'{body}</svg>'
    )


def _box(x: int, y: int, w: int, h: int, title: str, sub: str = "", accent: bool = False, blue: bool = False, sub2: str = "") -> str:
    if accent:
        fill, stroke, tf = "rgba(191,69,32,0.08)", "#bf4520", "#bf4520"
    elif blue:
        fill, stroke, tf = "rgba(46,90,168,0.08)", "#2e5aa8", "#2e5aa8"
    else:
        fill, stroke, tf = "#ffffff", "#4f5d75", "#2d3142"
    cx = x + w // 2
    mid = y + h // 2
    if sub and sub2:
        t_y = mid - 12
    elif sub:
        t_y = mid - 4
    else:
        t_y = mid + 4
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>',
        f'<text x="{cx}" y="{t_y}" fill="{tf}" font-size="11" font-weight="600" font-family="\'Geist\',system-ui,sans-serif" text-anchor="middle">{html.escape(title, quote=False)}</text>',
    ]
    if sub:
        out.append(
            f'<text x="{cx}" y="{t_y + 16}" fill="#4f5d75" font-size="9" font-family="\'Geist Mono\',monospace" text-anchor="middle">{html.escape(sub, quote=False)}</text>'
        )
    if sub2:
        out.append(
            f'<text x="{cx}" y="{t_y + 30}" fill="#5a6580" font-size="8.5" font-family="\'Geist Mono\',monospace" text-anchor="middle">{html.escape(sub2, quote=False)}</text>'
        )
    return "\n".join(out)


def _arrow(x1: int, y1: int, x2: int, y2: int, accent: bool = False, label: str = "") -> str:
    m = "url(#ms-acc)" if accent else "url(#ms-arr)"
    col = "#bf4520" if accent else "#4f5d75"
    res = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="1.4" marker-end="{m}"/>'
    if label:
        mx = (x1 + x2) // 2
        my = (y1 + y2) // 2 - 6
        res += f'<text x="{mx}" y="{my}" fill="{col}" font-size="8.5" font-family="\'Geist Mono\',monospace" text-anchor="middle">{html.escape(label, quote=False)}</text>'
    return res


def _elbow(x1: int, y1: int, x2: int, y2: int, accent: bool = False, label: str = "", lx: int = None, ly: int = None) -> str:
    m = "url(#ms-acc)" if accent else "url(#ms-arr)"
    col = "#bf4520" if accent else "#4f5d75"
    mx = (x1 + x2) // 2
    r = 6 if abs(y2 - y1) >= 12 else max(1, abs(y2 - y1) // 2)
    dy = 1 if y2 > y1 else -1
    d = f"M {x1} {y1} L {mx - r} {y1} Q {mx} {y1} {mx} {y1 + dy * r} L {mx} {y2 - dy * r} Q {mx} {y2} {mx + r} {y2} L {x2} {y2}"
    res = f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.4" marker-end="{m}"/>'
    if label:
        tx = lx if lx is not None else mx + 4
        ty = ly if ly is not None else (y1 + y2) // 2 - 4
        res += f'<text x="{tx}" y="{ty}" fill="{col}" font-size="8.5" font-family="\'Geist Mono\',monospace" text-anchor="middle">{html.escape(label, quote=False)}</text>'
    return res


NODES_DATA = {
    # ========================================================================
    # STAGES 1 TO 3
    # ========================================================================
    "d1-multicare": {
        "title": "Stage 1A: MultiCaRe Harvest & UMLS Regex Sweep",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "PubMed Central holds hundreds of thousands of clinical articles, so searching by hand for confirmed cases of our 26 target infectious diseases is impossible. Before any AI grading happens, how do we gather a wide candidate pool quickly without missing valid cases?",
        "why": "We need a high-recall, zero-cost first net that sweeps the MultiCaRe biomedical corpus for any patient report mentioning our target conditions.",
        "how": "Runs curated UMLS synonym and regex lists across MultiCaRe patient text and image captions, pulling 2,298 candidate case records. Because simple string matching also catches negations like 'malaria was ruled out', this step casts the wide net that later stages will audit.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 140, 64, "MultiCaRe Corpus", "Open PMC case texts", sub2="+ image captions"),
            _arrow(156, 52, 214, 52, False, "26 UMLS"),
            _box(216, 20, 170, 64, "Regex String Match", "Hits mentions + synonyms", sub2="Even negated mentions"),
            _arrow(386, 52, 444, 52, True, "wide net"),
            _box(446, 20, 178, 64, "2,298 Raw Candidates", "Passed to Checklist", sub2="+ LLM Quote Judge", accent=True),
        ])),
        "diagramCap": "High-recall regex filtering narrows hundreds of thousands of PMC case reports down to 2,298 candidates for verification.",
        "inp": "Raw MultiCaRe Open-Access PMC case corpus and UMLS disease keyword tables for 26 target diseases.",
        "out": "2,298 candidate patient JSON records paired with their clinical figure captions.",
        "files": [
            {"path": "Main_Pipeline/dataset_runner.py", "desc": "Runs MultiCaRe parsing and UMLS regex disease matching across candidate case reports."},
            {"path": "data/example_case_PMC10876100_02.json", "desc": "Inspect a real harvested patient case record with its text and image captions."}
        ]
    },
    "d1-checklists": {
        "title": "Stage 1B: 26 WHO/EU Disease Checklists & Lookalikes",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "A paper mentioning 'leishmaniasis' or 'cysticercosis' is often just discussing differential possibilities or misreading a lookalike parasite. What stops noisy or unconfirmed papers from polluting our benchmark?",
        "why": "We must define clear, standardized diagnostic criteria (WHO and EU case definitions) plus common lookalike traps before letting an LLM judge the cohort.",
        "how": "Encodes explicit clinical confirmation checklists (PCR, serology, biopsy, pathognomonic imaging) for all 26 diseases alongside a lookalike confusion table so verification rests on explicit medical rules rather than fuzzy guesses.",
        "table": {
            "title": "Final Verified Cohort by Confirmation Evidence Tier (1,177 Patients)",
            "headers": ["Evidence Tier", "What Counts as Proof", "Confirmed Labels"],
            "rows": [
                ["Official criteria met", "Satisfies formal WHO/EU checklist criteria with quoted lab or clinical findings", "792"],
                ["Lab-confirmed", "Explicit positive PCR, histology, stain, or culture named in the report", "163"],
                ["Author-stated diagnosis", "Clear unequivocal primary clinical diagnosis by the treating authors", "243"],
                ["Total (20 final diseases)", "Kept single-patient human cohort (>=20 cases per disease)", "1,198 labels"]
            ],
            "highlightRowIndex": 0,
            "note": "Checklists cover 26 diseases; 20 diseases meet the >=20 patient floor after Stage 1D filtering."
        },
        "inp": "WHO and EU clinical case definitions plus infectious-disease differential lookalike pairs.",
        "out": "26 structured diagnostic checklists and lookalike exclusion table used by the LLM judge.",
        "files": [
            {"path": "Main_Pipeline/checklists_26.md", "desc": "Full rulebook of required symptoms, epidemiology, and confirmatory tests per disease."},
            {"path": "Main_Pipeline/lookalike_map.csv", "desc": "Maps lookalike infections so the verifier rejects superficial differential confusion."}
        ]
    },
    "d1-judge": {
        "title": "Stage 1C: Quote-Verified LLM Judge + Deterministic Code",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "If you ask an LLM 'is this patient positive for malaria?' and blindly trust 'Yes', it may hallucinate criteria or ignore negations. How do we audit 2,298 cases at LLM speed while keeping code-level strictness?",
        "why": "Separating observation extraction (LLM) from quote verification and pass/fail scoring (Python code) eliminates ungrounded label hallucinations.",
        "how": "The LLM ticks checklist criteria for each candidate case and must copy verbatim supporting quotes from the text. Deterministic Python then verifies every quote actually appears in the report and applies strict pass/fail checklist logic.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 138, 64, "Candidate Case", "+ 26 Checklist Rules", sub2="From Stage 1A/1B"),
            _arrow(154, 52, 198, 52, False, "inspect"),
            _box(200, 20, 174, 64, "LLM Judge", "Ticks criteria + copies", sub2="verbatim text quotes", blue=True),
            _arrow(374, 52, 422, 52, True, "verify"),
            _box(424, 20, 200, 64, "Python Code Gatekeeper", "Checks exact quote match", sub2="Applies strict pass/fail rule", accent=True),
        ])),
        "diagramCap": "The LLM only extracts checklist evidence with verbatim quotes; Python code makes the deterministic accept/reject decision.",
        "inp": "2,298 MultiCaRe candidate cases paired with the 26 WHO/EU checklists.",
        "out": "Audit-verified diagnostic verdicts backed by checked verbatim text quotes.",
        "files": [
            {"path": "Main_Pipeline/llm_check.py", "desc": "Prompts the judge LLM, checks verbatim substrings in Python, and computes pass/fail status."},
            {"path": "slides/sec1_data.tex", "desc": "Presentation slide illustrating the 4-step labeling funnel and evidence tier table."}
        ]
    },
    "d1-filter": {
        "title": "Stage 1D: Cohort Filter (Human, Single-Case, >=20/Disease)",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "Even after diagnostic verification, the candidate pool still contains animal/veterinary papers, multi-patient summaries, near-duplicates, and ultra-rare diseases with too few cases to split into Train, Val, and Test.",
        "why": "Single-label Top-1 diagnosis cannot fairly score mixed multi-disease summaries or diseases with only 2 examples across the entire benchmark.",
        "how": "Filters out non-human reports, multi-patient clusters, and duplicates, retaining diseases with >20 clean patients. This locks a sharp, clean cohort of 1,177 human single-patient cases spanning 20 diseases.",
        "table": {
            "title": "Dataset Filtering Funnel: 2,298 Hits to 1,088 Mask-Usable Cases",
            "headers": ["Pipeline Stage", "Filter Applied", "Count Remaining"],
            "rows": [
                ["1A. MultiCaRe Regex", "26 UMLS keyword & synonym matchers", "2,298 candidates"],
                ["1C-1D. Checklist + Cohort Filter", "Verified proof, human only, single-case, >20 cases/disease", "1,177 patients (20 diseases)"],
                ["2. v4 Delete-Only Masking", "Mask leakage without paraphrasing; completeness score >= 3", "1,088 usable cases"]
            ],
            "highlightRowIndex": 1,
            "note": "89 masked cases scored <3 completeness after deleting heavy leakage and are kept out of usable RAG/training sets."
        },
        "inp": "Quote-verified MultiCaRe verdicts and patient metadata.",
        "out": "Final 1,177 clean human single-patient cohort across 20 infectious and parasitic diseases.",
        "files": [
            {"path": "Main_Pipeline/make_final_dataset.py", "desc": "Applies human-only, single-case, deduplication, and >20/disease filtering."},
            {"path": "data/example_case_PMC10876100_02.json", "desc": "Example final cohort patient record entering Stage 2 masking."}
        ]
    },
    "d1-mask": {
        "title": "Stage 2: v4 Delete-Only Masking & Alignment Check",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "Published clinical reports openly name the final diagnosis ('PCR confirmed scrub typhus') and post-diagnosis drugs. If an LLM rewrites paragraphs to hide the answer, it introduces subtle paraphrasing clues and tone differences.",
        "why": "A model trained or tested on paraphrased summaries can guess diseases from writing style rather than real clinical findings. Worse, leaked drug names give away the answer.",
        "how": "System Prompt v4 scans sentence by sentence across 8 leak types (L1..L8) and marks only leaking clauses or sentences for deletion. Python then rebuilds the vignette verbatim from untouched words, verifying zero leaks and scoring completeness >= 3 (keeping 1,088 of 1,177 cases).",
        "diagramSvg": _mini_svg(122, "\n".join([
            _box(16, 18, 210, 84, "Original Sentence S8", "\"Patient improved rapidly after", sub2="starting [oral doxycycline]...\""),
            _arrow(226, 60, 290, 60, True, "v4 mask"),
            _box(292, 18, 168, 84, "8 Leak Rules (L1..L8)", "Keep symptoms / labs;", sub2="cut drug/pathogen/confirm", accent=True),
            _arrow(460, 60, 496, 60, False, ""),
            _box(498, 18, 126, 84, "Verbatim Code", "0 paraphrased words", sub2="1,088 usable (>=3/4)", blue=True),
        ])),
        "diagramCap": "AI only decides keep / delete-part / delete-whole per sentence; Python stitches the kept text verbatim.",
        "example": {
            "title": "Real Deletion Example (from PMC3664867_02): Verbatim Copy vs Deleted Leak",
            "code": "ORIGINAL:  Blood smear was positive for Plasmodium falciparum trophozoites (2% parasitemia).\nMASKED v4: Blood smear showed [DELETED L1/L2] -> whole revealing sentence dropped; kept fever, splenomegaly, thrombocytopenia."
        },
        "inp": "1,177 clean single-patient reports + SYSTEM_PROMPT_v4 delete-only specification.",
        "out": "1,088 completeness-verified masked vignettes plus quality grades stored in accepted_v4.json.",
        "files": [
            {"path": "rewrite/SYSTEM_PROMPT_v4.txt", "desc": "Defines all 8 leak types (L1..L8) and strict keep / delete-part / delete-whole instructions."},
            {"path": "rewrite/build_rewrite.py", "desc": "Executes sentence-level delete-only masking and rebuilds vignettes verbatim in code."},
            {"path": "rewrite/check_rewrite_v4.py", "desc": "Audits substring alignment and completeness scores (1..4 scale)."},
            {"path": "rewrite/accepted_v4.json", "desc": "Manifest of masked cases and their completeness grades."},
            {"path": "slides/pipeline_examples/03_masking/masking_before_after_PMC3664867_02.txt", "desc": "Concrete before-and-after text comparison on patient PMC3664867_02."}
        ]
    },
    "d1-split": {
        "title": "Stage 3: Article-Locked Stratified Split",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "One PMC article often describes multiple sibling patients from the same outbreak or hospital. If Case 01 goes into Train and Case 02 goes into Test, RAG retrieves the sibling paper and leaks hospital-specific wording.",
        "why": "Without paper-level locking and test freezing, validation/test gains would partially measure paper memorization instead of medical generalization.",
        "how": "Groups all 1,177 patients by PMC article_id first, then assigns whole articles stratified across all 20 diseases using a frozen seed (20261203) into Train (783), Val (150), and Test (244).",
        "diagramSvg": _mini_svg(114, "\n".join([
            _box(16, 20, 174, 72, "Article PMC_A", "Patient A_01 + Patient A_02", sub2="Locked together by article_id"),
            _arrow(190, 56, 240, 56, True, "no split"),
            _box(242, 20, 134, 72, "Train (783)", "694 usable / 664 PMC", sub2="67% cohort", blue=True),
            _box(388, 20, 114, 72, "Val (150)", "150 usable / 148", sub2="13% (tune N4)"),
            _box(514, 20, 110, 72, "Test (244)", "244 usable / 226", sub2="20% (run once)", accent=True),
        ])),
        "table": {
            "title": "Frozen Article-Locked Split Summary (SHA256 Verified)",
            "headers": ["Partition", "Total Cases", "Usable Masked (>=3)", "Unique PMC Articles", "Role in Pipeline"],
            "rows": [
                ["Train", "783", "694", "664", "RAG Memory Store + LOO Teacher SFT Pool"],
                ["Validation (Val)", "150", "150", "148", "Tune RAG (N4) & Pick LoRA Epoch 3"],
                ["Test (Frozen)", "244", "244", "226", "Touched ONCE for Final McNemar & Faithfulness Checks"]
            ],
            "highlightRowIndex": 2,
            "note": "Check passed: 0 articles appear in two splits; 100% of Val and Test cases are mask-usable (>=3)."
        },
        "inp": "Verified 1,177 patients, v4 masking completeness grades, and PMC article IDs.",
        "out": "Frozen split_final.csv ledger and S#/I# line-normalized cases ready for prompts.",
        "files": [
            {"path": "rewrite/split_final.py", "desc": "Deterministic article-grouped stratified split script (seed 20261203)."},
            {"path": "rewrite/split_final.csv", "desc": "Immutable assignment table locking every patient and PMC article to Train, Val, or Test."},
            {"path": "rewrite/split_final_report.txt", "desc": "Verification log showing per-disease split counts and zero article-overlap proof."},
            {"path": "rewrite/build_cases_final.py", "desc": "Formats split cases into numbered S1..Sm and I1..In lines."}
        ]
    },
    "d1-train": {
        "title": "Train Pool (783 Cases -> 694 Usable)",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "We need two things for a small diagnostic SLM: a clean reference library of confirmed past patients for RAG lookup, and solved reasoning traces for fine-tuning. Where should both come from cleanly?",
        "why": "Keeping the exact same Train partition as the sole source for both RAG memory and SFT training prevents any Val or Test knowledge from sneaking into the pipeline.",
        "how": "Supplies all 783 confirmed Train cases (with unmasked K# confirmation lines) to build the offline RAG patient index and 20 Disease Cards, while its 694 mask-usable cases feed Leave-One-Out teacher trace generation.",
        "diagramSvg": _mini_svg(122, "\n".join([
            _box(18, 28, 178, 66, "Train Pool (783)", "664 PMC articles · 20 dis.", sub2="694 usable masked (>=3)", accent=True),
            _elbow(196, 48, 268, 30, False, "all 783", 232, 22),
            _elbow(196, 74, 268, 92, True, "694 usable", 232, 108),
            _box(270, 8, 354, 44, "Stage 5: Offline RAG Library", "783 Patients [S#, I#, K#] + 20 Cards + qwen3emb.npz", blue=True),
            _box(270, 68, 354, 46, "Stage 6: Teacher SFT Generation", "694 masked queries run blind with LOO Hybrid RAG", accent=True),
        ])),
        "diagramCap": "One locked Train split serves both retrieval memory (all 783) and SFT distillation (694 mask-usable).",
        "inp": "Locked Train rows from split_final.csv + unmasked K# confirmation lines.",
        "out": "783 searchable RAG patient entries and 694 LOO teacher inference queries.",
        "files": [
            {"path": "rag/build_library.py", "desc": "Extracts Train S#, I#, and K# confirmation lines into the retrieval store."},
            {"path": "exp2/make_cards.py", "desc": "Summarizes Train cases into 20 compact Disease Cards."}
        ]
    },
    "d1-eval": {
        "title": "Held-Out Splits: Val (150) & Sealed Test (244)",
        "stageTitle": "Stages 1 to 3: Data, Masking & Split",
        "detailId": "d1",
        "problem": "If you test dozens of RAG variants and LoRA epochs directly on your final test set, you accidentally tune to that specific test sample. How do we separate model tuning from true generalization measurement?",
        "why": "Only an untouched held-out Test split gives an honest statistical comparison (McNemar p-value) after every hyperparameter has been frozen.",
        "how": "Uses the 150 Val cases to run RAG ablations and pick LoRA Epoch 3, while sealing the 244 Test cases behind a strict firewall until final evaluation.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 236, 64, "Val Split (150 cases / 148 PMC)", "Iterative Dev: RAG N4 + Epoch 3", sub2="Open for model/prompt selection", blue=True),
            _box(274, 28, 86, 48, "LOCKED", "Rule freeze"),
            _arrow(252, 52, 274, 52, False, ""),
            _arrow(360, 52, 414, 52, True, "1 test run"),
            _box(416, 20, 208, 64, "Test Split (244 / 226 PMC)", "Final 64% Top-1 + Faithfulness", sub2="Zero tuning on Test", accent=True),
        ])),
        "diagramCap": "Design decisions happen on Val (150); Test (244) is evaluated once after setup freeze.",
        "inp": "Locked Val and Test rows from split_final.csv.",
        "out": "Clean, zero-overlap evaluation sets for Stage 5 RAG tuning, Stage 7 Val check, and Stage 8-9 Test.",
        "files": [
            {"path": "slides/sec3_split.tex", "desc": "Slide explaining article grouping, split distribution, and anti-leakage rules."},
            {"path": "rewrite/split_final_report.txt", "desc": "Exact per-disease counts across Train (783), Val (150), and Test (244)."}
        ]
    },

    # ========================================================================
    # STAGES 4 TO 5
    # ========================================================================
    "d2-query": {
        "title": "Stage 4A: Numbered Masked Query (S# / I#)",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "When a model justifies a diagnosis over plain paragraph prose, an automated script cannot tell if a claimed symptom actually came from the patient or was fabricated.",
        "why": "Every clinical sentence and image caption needs a stable, clickable coordinate so our citation verifier can check quotes character for character.",
        "how": "Breaks the masked patient vignette into numbered sentences (S1, S2, ...) and image captions (I1, I2, ...). That exact structured block goes to both the Hybrid RAG retriever and the LLM.",
        "example": {
            "title": "Actual Formatted Query Block Sent to Model (from PMC12148331_01)",
            "code": "Case:\nS1: A 34-year-old male from rural Peru presented with 3 weeks of persistent dry cough and fever.\nS2: Chest imaging revealed a 6 cm solitary cystic lesion in the right lower lobe.\nI1: Axial CT showing a thin-walled unilocular pulmonary cyst without calcification."
        },
        "inp": "A masked patient vignette (v4 delete-only, zero diagnosis names).",
        "out": "Line-indexed Case text with S1..Sm and I1..In prefixes ready for retrieval and P2 prompting.",
        "files": [
            {"path": "rag/units.py", "desc": "Splits clinical case text and image descriptions into canonical S# and I# addressable units."},
            {"path": "slides/pipeline_examples/04_prompts_and_representation/full_rag_input_PMC12148331_01.txt", "desc": "Inspect a full P2 prompt showing how S# and I# query lines sit above retrieved [T#] and [G#] context."}
        ]
    },
    "d2-library": {
        "title": "Stage 5A: Offline Train Store (783 Cases + 20 Cards + .npz)",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "A 1.7B parameter model cannot reliably memorize textbook diagnostic thresholds and rare visual descriptions for 20 infectious diseases, and re-encoding 783 past patients on every query would be painfully slow.",
        "why": "Pre-building an offline reference memory of confirmed Train cases and concise Disease Cards lets a tiny model look up diagnostic proof on demand in milliseconds.",
        "how": "Formats all 783 Train patients with S#, I#, and K# confirmation lines, synthesizes 20 Disease Cards capturing hallmark findings per disease, and precomputes L2-normalized Qwen3-Embedding vectors inside qwen3emb.npz.",
        "diagramSvg": _mini_svg(120, "\n".join([
            _box(18, 22, 162, 74, "783 Train Cases", "S#: Case text lines", sub2="I#: Image · K#: Proof"),
            _box(204, 22, 198, 74, "Precomputed qwen3emb.npz", "783 L2-normalized vectors", sub2="Built once offline", blue=True),
            _box(426, 22, 198, 74, "20 Disease Cards [G#]", "Distilled hallmark rules", sub2="& confirmatory clues", accent=True),
        ])),
        "example": {
            "title": "What Lives Inside One Stored Past Patient [T1] vs One Disease Card [G1]",
            "code": "[T1] Past patient, confirmed diagnosis: paracoccidioidomycosis\nS1: A 48-year-old male rural worker presented with a bleeding oral ulcer...\nI1: Clinical photograph showing a 4 cm oral ulcer with hemorrhagic dots.\nK1: Histopathology shows the distinctive form of Paracoccidioides [S3].\n\n[G1] Disease note: echinococcosis\nS2: Supports the diagnosis: Imaging shows a lesion typical of echinococcosis."
        },
        "inp": "783 confirmed Train cases (S#, I#, K# lines) + 20 disease summaries.",
        "out": "Indexed BM25 patient store + qwen3emb.npz embedding archive + 20 Disease Cards.",
        "files": [
            {"path": "rag/build_library.py", "desc": "Builds the indexed Train patient corpus including K# confirmation lines."},
            {"path": "exp2/make_cards.py", "desc": "Aggregates Train clinical evidence into 20 standardized Disease Cards."},
            {"path": "exp2/embed.py", "desc": "Precomputes Qwen3-Embedding representations into compressed qwen3emb.npz."},
            {"path": "slides/pipeline_examples/04_prompts_and_representation/rag_patient_entry_example.txt", "desc": "Full example of a stored [T#] Train patient entry."},
            {"path": "slides/pipeline_examples/04_prompts_and_representation/rag_disease_card_echinococcosis.txt", "desc": "Full example of a stored [G#] Disease Card."}
        ]
    },
    "d2-bm25": {
        "title": "Stage 5B: BM25+ Lexical Retrieval (Weight = 0.25)",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "Neural embeddings sometimes wash out hyper-specific clinical keywords such as rare stain names, eosinophilia counts, or vector exposures like 'sandfly'. How do we guarantee exact medical keywords always count?",
        "why": "BM25 is lightweight, zero-GPU, and excels at exact rare-term overlap that dense vectors can smooth over, yet on its own BM25 reaches only 0.41 mean Val Macro-F1.",
        "how": "Tokenizes the masked query against all 783 Train patients using BM25+ term-frequency and inverse-document-frequency scoring, producing a lexical ranking weighted at 0.25 inside Hybrid RRF.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 166, 64, "Query Terms", "e.g. 'rural', 'hemorrhagic", sub2="dots', 'oral ulcer'"),
            _arrow(182, 52, 244, 52, False, "BM25 IDF"),
            _box(246, 20, 186, 64, "BM25+ Over 783 Cases", "Scores exact word overlap;", sub2="rare terms score highest"),
            _arrow(432, 52, 486, 52, True, "w = 0.25"),
            _box(488, 20, 136, 64, "Lexical Rank List", "Rank 1..783 -> RRF", accent=True),
        ])),
        "diagramCap": "BM25 scores exact term overlap per query (baseline alone = 0.41 F1) and supplies w=0.25 to Hybrid RRF.",
        "inp": "Masked query S#/I# text + 783 Train documents.",
        "out": "BM25 lexical ranking across all 783 Train patients.",
        "files": [
            {"path": "exp2/retrieval.py", "desc": "Implements BM25+ ranking alongside dense similarity and RRF fusion."},
            {"path": "exp2/README.md", "desc": "Explains the exp2 RAG ablation workflow and how BM25 vs Hybrid runs are compared."},
            {"path": "exp1/build_requests.py", "desc": "Original pure-BM25 exp1 baseline script."}
        ]
    },
    "d2-emb": {
        "title": "Stage 5C: Qwen3-Embedding Dense Retrieval (Weight = 0.75)",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "Clinicians describe identical findings with different words ('epigastric discomfort' vs 'right upper quadrant tenderness', or 'skin nodule' vs 'cutaneous ulcer'). Pure keyword matching misses these clinical paraphrases.",
        "why": "Dense semantic embeddings map synonyms and related medical syndromes close together in vector space even when zero exact words overlap.",
        "how": "Encodes the masked query into a dense Qwen3-Embedding vector and computes cosine similarity against precomputed vectors in qwen3emb.npz (same-PMC articles blocked during evaluation), contributing weight 0.75 to RRF.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 166, 64, "Query S#/I# -> Qwen3", "Maps clinical meaning,", sub2="not just exact words", blue=True),
            _arrow(182, 52, 244, 52, False, "cosine"),
            _box(246, 20, 186, 64, "qwen3emb.npz Matrix", "783 normalized Train", sub2="vectors (same PMC blocked)"),
            _arrow(432, 52, 486, 52, True, "w = 0.75"),
            _box(488, 20, 136, 64, "Dense Rank List", "Captures paraphrases", accent=True),
        ])),
        "diagramCap": "Semantic vector matching finds clinically similar cases even across paraphrased symptoms.",
        "inp": "Masked query text + precomputed Train matrix (qwen3emb.npz).",
        "out": "Semantic cosine ranking of all eligible Train patients weighted at 0.75.",
        "files": [
            {"path": "exp2/embed.py", "desc": "Generates L2-normalized dense embeddings for Train cases and evaluation queries."},
            {"path": "exp2/retrieval.py", "desc": "Computes fast matrix-vector cosine similarity against qwen3emb.npz."},
            {"path": "exp2/common.py", "desc": "Shared file paths, hashing checks, and dataset loading utilities for exp2."}
        ]
    },
    "d2-rrf": {
        "title": "Stage 5D: Hybrid RRF Fusion & Validation Ablation (N4)",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "BM25 outputs unbounded lexical scores while cosine similarity sits between -1 and 1, so adding raw scores directly lets one retriever dominate unpredictably. Which retrieval formula actually wins on Val?",
        "why": "Reciprocal Rank Fusion merges keyword and dense lists smoothly using rank positions (w / (60 + rank)), giving both exact clinical markers and semantic similarity a fair voice.",
        "how": "Fuses BM25 rank (w=0.25) and Qwen3-Emb rank (w=0.75) into one unified patient ranking. Across the 150-case Val ablation, Hybrid RRF + 2 patients + 3 voted cards (N4) lifts mean 1.7B Macro-F1 from 0.27 (No RAG) to 0.50 and helps 48% of Qwen3-1.7B cases while harming only 3%.",
        "diagramSvg": _mini_svg(116, "\n".join([
            _box(16, 10, 150, 44, "BM25 Rank (r_lex)", "weight = 0.25"),
            _box(16, 62, 150, 44, "Dense Rank (r_vec)", "weight = 0.75", blue=True),
            _elbow(166, 32, 230, 44, False, ""),
            _elbow(166, 84, 230, 72, True, ""),
            _box(232, 22, 224, 72, "Hybrid RRF Formula", "0.25/(60+r_lex) + 0.75/(60+r_vec)", sub2="Scale-free rank combination", accent=True),
            _arrow(456, 58, 494, 58, True, "sort"),
            _box(496, 22, 128, 72, "Unified Top 20", "Top-2 -> [T1, T2]", sub2="Top-20 -> [G1..G3]"),
        ])),
        "table": {
            "title": "Validation RAG Ablation Results (150 Val Cases, Cited Prompt P2)",
            "headers": ["RAG Setup Tested", "Qwen3-1.7B F1", "MedPsy-1.7B F1", "Mean 1.7B F1", "Qwen2.5-3B F1"],
            "rows": [
                ["No RAG baseline", "0.12", "0.41", "0.27", "0.12"],
                ["Random patients (floor)", "0.18", "0.26", "0.22", "0.09"],
                ["BM25 only, 2 patients", "0.40", "0.41", "0.41", "0.34"],
                ["Hybrid RRF, 2 patients only", "0.51", "0.38", "0.44", "0.42"],
                ["3 voted disease cards only", "0.37", "0.41", "0.39", "0.37"],
                ["N4 Final: Hybrid 2 pts + 3 voted cards", "0.51", "0.49", "0.50", "0.43"],
                ["Oracle: true-disease ceiling", "0.83", "0.66", "0.75", "0.82"]
            ],
            "highlightRowIndex": 5,
            "note": "Frozen rule picked highest mean 1.7B Macro-F1 without dropping either 1.7B model (0.27 -> 0.50; RAG helps 48%, harms 3%)."
        },
        "inp": "BM25 ranking + Dense cosine ranking for the current query.",
        "out": "Single ranked list of Train neighbors powering both [T1, T2] selection and Top-20 voting.",
        "files": [
            {"path": "exp2/retrieval.py", "desc": "Implements Hybrid RRF weighted scoring (0.25 BM25 + 0.75 Qwen3-Emb)."},
            {"path": "exp2/build.py", "desc": "Constructs ablation request folders L1..N5 across retrieval counts and card choices."},
            {"path": "exp2/choose.py", "desc": "Applies the frozen Val selection rule picking N4 automatically."},
            {"path": "exp2/SETUP.sha256.json", "desc": "Cryptographic hash record pinning exact exp2 retrieval inputs."}
        ]
    },
    "d2-top2": {
        "title": "Stage 5E: Top-2 Similar Past Patients [T1, T2]",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "How many past patients should we feed a small 1.7B model? Too few (1) misses helpful variation, while stuffing 5 or 10 full case histories overflows context attention and causes blind copying.",
        "why": "Val ablations tested k=1, 2, 3, and 5 patients: pairing 2 full patients with 3 voted cards achieved the best 1.7B balance while keeping prompt length tight.",
        "how": "Selects ranks 1 and 2 from the Hybrid RRF list and formats each as an addressable past-patient block [T1] and [T2] showing its diagnosis, S# clinical lines, I# image lines, and K# confirmation proof.",
        "example": {
            "title": "Concrete Retrieved Past Patient Structure [T1]",
            "code": "[T1] Past patient, confirmed diagnosis: echinococcosis\nS1: 29-year-old shepherd from Tunisia with painless right hypochondrial swelling...\nI1: Abdominal CT demonstrating a multi-vesicular hepatic hydatid cyst.\nK1: Indirect hemagglutination serology positive; germinal layer confirmed on histology."
        },
        "inp": "Ranks 1 and 2 from the Hybrid RRF Train neighbor list.",
        "out": "Two full S#/I#/K# patient evidence blocks labeled [T1] and [T2].",
        "files": [
            {"path": "exp2/build.py", "desc": "Formats the top-k Hybrid RRF neighbors into [T1] and [T2] prompt sections."},
            {"path": "slides/pipeline_examples/04_prompts_and_representation/rag_patient_entry_example.txt", "desc": "Inspect a complete [T1] Train patient entry with S#, I#, and K# tags."},
            {"path": "docs/RAG_V1.md", "desc": "Documents v1->v2 lessons on full vs compact patient blocks and distraction control."}
        ]
    },
    "d2-vote": {
        "title": "Stage 5F: Top-20 Weighted Card Voting [G1, G2, G3]",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "Even a good retriever sometimes places an atypical true diagnosis at rank 4..15 while Top-2 only shows one lookalike disease. How do we give the model rule-level coverage without dumping all 20 disease cards?",
        "why": "Feeding all 20 disease cards drops Val mean 1.7B F1 down to 0.28 due to noise, whereas adding 3 weighted-vote cards on top of Top-2 lifts mean 1.7B F1 from 0.44 to 0.50.",
        "how": "Takes the top 20 Hybrid RRF patient neighbors, aggregates each disease's reciprocal-rank score sum(1/(60+rank)), and inserts the top 3 winning Disease Cards as [G1], [G2], and [G3].",
        "diagramSvg": _mini_svg(120, "\n".join([
            _box(16, 16, 160, 86, "Top 20 RRF Neighbors", "Rank 1..2 -> Mal, Lepto", sub2="Ranks 3..20 -> 5x Scrub"),
            _arrow(176, 59, 244, 59, True, "1/(60+r)"),
            _box(246, 16, 184, 86, "Sum Weights by Disease", "Scrub gets deep-tail boost", sub2="beats single rank-2 outlier", accent=True),
            _arrow(430, 59, 480, 59, False, "Top 3"),
            _box(482, 16, 142, 86, "Cards [G1, G2, G3]", "Even if missed by T1/T2", sub2="Rule checklist included", blue=True),
        ])),
        "diagramCap": "Card voting prevents a noisy Top-2 neighbor from hiding the true disease's diagnostic checklist.",
        "inp": "Top 20 Hybrid RRF patient rankings + library of 20 Disease Cards.",
        "out": "Top 3 disease reference cards labeled [G1], [G2], and [G3].",
        "files": [
            {"path": "exp2/make_cards.py", "desc": "Generates concise symptom and confirmation cards for each of the 20 diseases."},
            {"path": "exp2/retrieval.py", "desc": "Computes Top-20 weighted reciprocal-rank disease votes to select [G1..G3]."},
            {"path": "slides/pipeline_examples/04_prompts_and_representation/rag_disease_card_echinococcosis.txt", "desc": "Full example of an echinococcosis [G#] disease card."}
        ]
    },
    "d2-prompt": {
        "title": "Stage 4B: P2 Structured Citation Prompt Contract",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "In free-form chain-of-thought (P0/P1), small models mix case symptoms with memorized assumptions and invented context facts, making it impossible to verify whether RAG actually helped.",
        "why": "Forcing a strict line-tag contract across RAG experiments, teacher distillation, and LoRA training makes every observation and reasoning claim automatically auditable.",
        "how": "Combines Case [S#, I#] + Context [T1, T2, G1..G3] under the P2 schema: models must copy verbatim [CASE->S1: \"...\"] / [T1->K1: \"...\"] / [G1->S2: \"...\"] quotes (or tag [OWN] only for general physiology), build R1..Rn steps, rank C1..C3, and end with Final diagnosis.",
        "diagramSvg": _mini_svg(122, "\n".join([
            _box(14, 16, 144, 88, "Inputs in P2", "Case [S#, I#]", sub2="+ [T1,T2] + [G1..G3]"),
            _arrow(158, 60, 190, 60, False, ""),
            _box(192, 16, 144, 88, "1. Observations", "[CASE->S#] / [T#->K#]", sub2="Exact verbatim quotes", blue=True),
            _arrow(336, 60, 366, 60, True, ""),
            _box(368, 16, 134, 88, "2. R1..Rn Steps", "Deduction + [OWN]", sub2="Checklists tested", accent=True),
            _arrow(502, 60, 530, 60, False, ""),
            _box(532, 16, 96, 88, "3. C1..C3", "Ranked Top-3", sub2="Final diagnosis"),
        ])),
        "diagramCap": "Every model output follows this identical 3-block citation schema so code can audit every single line.",
        "inp": "Numbered query [S#, I#] + retrieved [T1, T2] + voted [G1..G3] + P2_structured template.",
        "out": "Standardized P2 inference prompt fed identically to Base, Teacher, and Fine-tuned models.",
        "files": [
            {"path": "prompts/v2/P2_structured.txt", "desc": "Exact production prompt enforcing verbatim line-ID citations and 3-part output format."},
            {"path": "prompts/v2/P0_direct.txt", "desc": "Baseline direct-diagnosis prompt without structured steps."},
            {"path": "prompts/v2/P1_structured_notags.txt", "desc": "Structured reasoning ablation without explicit [S#]/[T#]/[G#] tags."},
            {"path": "prompts/v2/README.md", "desc": "Documents P0 -> P1 -> P2 evolution and why P2 was locked."},
            {"path": "rag/build_rag_requests.py", "desc": "Assembles Case + Retrieved Context blocks into runnable JSONL prompts."}
        ]
    },
    "d2-scorers": {
        "title": "Stage 4C: Frozen Citation & Use-of-RAG Scorers",
        "stageTitle": "Stages 4 to 5: P2 & Hybrid RAG",
        "detailId": "d2",
        "problem": "Accuracy alone can hide a cheating model that ignores the patient, blindly echoes the wrong disease in [T1], or invents fake quotes that sound plausible.",
        "why": "Metrics must be frozen before running RAG or LoRA experiments so nobody can cherry-pick favorable formulas after seeing numbers.",
        "how": "Locks two paired suites: Generation Metrics (Macro-F1, Top-1, Top-3, Format Fail %) and Use-of-RAG Metrics (Real Citations % via cite_check, RAG Citation %, [OWN] %, Wrong-Context Copying rate, and Median Tokens).",
        "table": {
            "title": "Frozen Scorer Architecture Used Identically Across RAG, Teacher, Val & Test",
            "headers": ["Metric Family", "What It Measures", "Implementing Script"],
            "rows": [
                ["Generation Metrics", "Macro-F1 (primary), Top-1, Top-3 accuracy, Format Failures %", "rag/score_v2.py"],
                ["Quote Grounding (cite_check)", "Whether every cited [CASE/T#/G#] quote matches its exact prompt line", "rag/cite_check.py"],
                ["Use-of-RAG Diagnostics", "RAG vs [OWN] tag share, Wrong-Context Copying, RAG Helps/Harms", "rag/score_extra.py"]
            ],
            "highlightRowIndex": 1,
            "note": "Wrong-Context Copying tracks cases where context shows a wrong disease and the model picks that wrong disease anyway."
        },
        "inp": "Model reply text + exact source prompt JSON.",
        "out": "Frozen accuracy scores, citation verification audits, and wrong-context copying rates.",
        "files": [
            {"path": "rag/cite_check.py", "desc": "Checks every quoted span against exact numbered prompt lines."},
            {"path": "rag/score_v2.py", "desc": "Computes frozen Macro-F1, Top-1, Top-3, and schema format fail rates."},
            {"path": "rag/score_extra.py", "desc": "Measures RAG reliance, [OWN] ratio, wrong-context copying, and token length."},
            {"path": "exp2/run_gen.py", "desc": "Runs batch inference and routes completions into frozen scoring scripts."},
            {"path": "docs/METRICS_FROZEN.md", "desc": "Authoritative written specification of every frozen metric."},
            {"path": "docs/RAG_EXPERIMENT_PLAN.md", "desc": "Pre-registered RAG ablation design and decision rule."},
            {"path": "docs/EXPERIMENT_RUNBOOK.md", "desc": "Reproducible command-by-command RAG evaluation runbook."}
        ]
    },

    # ========================================================================
    # STAGES 6 TO 7
    # ========================================================================
    "d3-input": {
        "title": "Stage 6A: Masked Train + LOO Hybrid RAG (694 Cases)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "Before we ask a strong Teacher model to generate training traces, what prompt should the Teacher see? If we omit RAG or include the target patient inside the search index, the Teacher will learn trivial lookup tricks our student cannot use on real test patients.",
        "why": "Every training trace must experience the exact same imperfect, noisy RAG environment that Qwen3-1.7B faces at test time.",
        "how": "Takes all 694 mask-usable Train patients and runs Leave-One-Out (LOO) Hybrid RRF RAG against the remaining 782 Train cases (blocking both self and same-PMC siblings), giving realistic [T1, T2] and [G1..G3] inputs.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 174, 64, "Masked Train Case i", "Diagnosis hidden via v4", sub2="(1 of 694 usable)"),
            _arrow(190, 52, 240, 52, True, "LOO query"),
            _box(242, 20, 198, 64, "783 Store MINUS Case i", "Blocks self + same-PMC", sub2="Real distractor noise kept", accent=True),
            _arrow(440, 52, 484, 52, False, "build"),
            _box(486, 20, 138, 64, "694 LOO Inputs", "Matches Test format 1:1", blue=True),
        ])),
        "diagramCap": "Leave-One-Out retrieval stops the teacher from retrieving the answer to the exact case it is solving.",
        "inp": "694 mask-usable Train cases + 783 Train RAG store + LOO article exclusion rule.",
        "out": "694 realistic LOO P2 training prompts with real retrieved neighbors and distractors.",
        "files": [
            {"path": "finetune/build_sft.py", "desc": "Generates LOO Hybrid RAG prompts for the 694 Train cases and builds final SFT JSONL pairs."},
            {"path": "slides/sec7_teacher.tex", "desc": "Slides detailing blind Teacher prompt design, evaluation scores, and trace filtering."}
        ]
    },
    "d3-tprompt": {
        "title": "Stage 6B: Blind Teacher Contract (P2_teacher)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "If you tell a Teacher LLM the true diagnosis up front, it works backward and invents shaky justifications to force the answer. How do we make its traces genuinely pedagogical for a 1.7B student?",
        "why": "Solving each case blind with 5 extra teaching rules yields honest differential reasoning and strict citation habits without answer-leaking rationalization.",
        "how": "Starts from the exact student P2 prompt, reveals NO gold label, and appends just 5 TEACHER instructions telling the model a small student will imitate it, requiring exact character-for-character quotes (preserving negations like 'no fever') and explicit separation between C1 and C2/C3.",
        "example": {
            "title": "Exact 5-Line Diff Over Student P2 Prompt (Stripped Out Before SFT Training)",
            "code": "+ YOUR REPLY IS A TEACHING EXAMPLE\n+ - A smaller model will learn to reason from your reply, so show the steps a careful physician would take.\n+ - Copy every quote character for character from the one line you cite. Keep negations ('no fever').\n+ - Use retrieved context only where it fits; similar patients can point to the wrong disease.\n+ - Use [OWN] only for general medical reasoning, not specific criteria shown in context.\n+ - In candidates, name the finding separating C1 from C2 and C3 (do not stretch weak clues)."
        },
        "inp": "694 blind LOO Train P2 prompts + 5 extra TEACHER prompt instructions.",
        "out": "Complete blind teacher prompts ready for batch inference; stripped back to standard P2 for student SFT.",
        "files": [
            {"path": "prompts/teacher/P2_teacher.txt", "desc": "Blind teacher prompt adding the 5 pedagogical self-verification guidelines."},
            {"path": "prompts/teacher/README.md", "desc": "Explains why gold labels are hidden from the teacher model."},
            {"path": "slides/pipeline_examples/06_teacher/teacher_prompt_diff.txt", "desc": "Exact diff between student P2 and teacher P2_teacher."}
        ]
    },
    "d3-teacher": {
        "title": "Stage 6C: Teacher Inference (Gemini Hydrogen High)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "Our small 1.7B student model struggles with disciplined clinical deduction and breaks the required output schema 29% of the time on Validation. It needs high-quality solved examples to learn from, so where does that training data come from?",
        "why": "Having doctors write 700+ line-cited reasoning chains is unscalable. We turn to a frontier teacher model (Gemini Hydrogen High) solving our masked training cases blind to distill its diagnostic habits into clean demonstrations.",
        "how": "Runs Gemini Hydrogen High across all 694 blind LOO Train cases (no web search, no gold label). The teacher achieves 0.84 Macro-F1, 87% Top-1, 0% format failures, 100% real citations, and follows wrong retrieved context only 7% of the time.",
        "table": {
            "title": "Teacher Performance Across 694 Blind Train Cases (Gemini Hydrogen High)",
            "headers": ["Metric", "Teacher Score", "Why This Matters for Student SFT"],
            "rows": [
                ["Macro-F1 (Generation)", "0.84", "Strong diagnostic discrimination across all 20 diseases"],
                ["Top-1 / Top-3 Accuracy", "87% / 95%", "Produces ~604 correct diagnoses solved purely from clinical clues"],
                ["Format Failures", "0%", "Zero broken schemas; ideal structural template for Qwen3-1.7B"],
                ["Real Citations (Case & RAG)", "100%", "8,656 of 8,675 quotes verified verbatim against prompt lines"],
                ["[OWN] Tag Share / Wrong Ctx", "16% / 7% (25/338)", "Demonstrates ignoring wrong retrieved distractors when patient differs"]
            ],
            "highlightRowIndex": 3,
            "note": "Scored with the exact same frozen rag/score_v2.py and rag/score_extra.py pipeline as the student."
        },
        "inp": "694 blind LOO P2_teacher prompts.",
        "out": "694 full teacher reasoning traces containing quoted Observations, R1..Rn steps, and Top-3 diagnoses.",
        "files": [
            {"path": "teacher/build_requests.py", "desc": "Prepares the 694 blind teacher API requests."},
            {"path": "teacher/make_package.py", "desc": "Organizes batch manifests for reliable teacher execution."},
            {"path": "slides/pipeline_examples/06_teacher/teacher_output_PMC3664867_02.txt", "desc": "Read an authentic winning teacher trace for patient PMC3664867_02."}
        ]
    },
    "d3-filter": {
        "title": "Stage 6D: Dual Teacher Quality Filter (694 -> 603 Kept)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "Even a frontier teacher gets 13% of blind masked cases wrong or drops an occasional citation leak. What happens if we blindly train a tiny 1.7B student on wrong teacher traces?",
        "why": "Imitating wrong diagnoses or cross-case leaks trains the small model to make confident mistakes fluently.",
        "how": "Scores all 694 teacher replies against hidden Train ground truth and strict citation rules. Drops 90 wrong traces (58 where true disease was absent from context, 32 where present in context) plus 1 same-batch leak, leaving 603 spotless reasoning traces.",
        "table": {
            "title": "Teacher Trace Filtering Ledger (694 Generated -> 603 Kept for LoRA)",
            "headers": ["Outcome", "Count", "Exact Reason"],
            "rows": [
                ["Total blind teacher runs", "694", "All mask-usable Train cases run through Gemini Hydrogen High"],
                ["Removed: wrong diagnosis (missing ctx)", "-58", "True disease was not among retrieved [T#]/[G#] and teacher missed"],
                ["Removed: wrong diagnosis (in ctx)", "-32", "True disease was in retrieved context but teacher chose wrong Top-1"],
                ["Removed: batch cross-leak", "-1", "One reply referenced another case in the same batch"],
                ["Kept clean SFT dataset", "603", "100% correct Top-1 diagnosis + verified citation discipline"]
            ],
            "highlightRowIndex": 4,
            "note": "Echinococcosis forms ~25% (151) of kept traces, while rarer diseases like Zika (4) and ascariasis (8) have fewer examples."
        },
        "inp": "694 teacher outputs + gold Train labels + cite_check verifier.",
        "out": "603 curated, silver-clean reasoning traces approved for student fine-tuning.",
        "files": [
            {"path": "teacher/collect.py", "desc": "Parses batch responses, validates citations/leaks, and retains the 603 winning traces."},
            {"path": "teacher/score_teacher.py", "desc": "Computes frozen teacher Generation and Use-of-RAG tables."},
            {"path": "rag/cite_check.py", "desc": "Audits quote exactness across all 8,675 cited spans."}
        ]
    },
    "d3-sftdata": {
        "title": "Stage 7A: Final Chat-Templated SFT Pairs (603 Examples)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "The teacher saw 5 extra TEACHER prompt sentences that will NOT exist during deployment, and chat models waste gradients if loss is computed on system/RAG input tokens instead of the reasoning answer.",
        "why": "Aligning training inputs 1:1 with standard evaluation P2 (empty <think></think> block, no teacher hint) prevents prompt mismatch when testing Base vs Fine-tuned.",
        "how": "Replaces P2_teacher with standard P2 as the user message and masks loss everywhere except the assistant's verified trace (Observations, R1..Rn, Candidates, Final diagnosis).",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 224, 64, "User Prompt (Loss Mask = 0)", "Standard P2 Case + [T1,T2] [G1..G3]", sub2="No teacher hint lines kept"),
            _arrow(240, 52, 286, 52, False, "paired"),
            _box(288, 20, 336, 64, "Assistant Target (Loss Mask = 1)", "Obs + R1..Rn + C1..C3 + Final diagnosis", sub2="603 verified trajectories in sft_train.jsonl", accent=True),
        ])),
        "diagramCap": "Cross-entropy loss trains only on the verified clinical deduction tokens, never on input prompt tokens.",
        "inp": "603 winning teacher traces + standard P2 prompts.",
        "out": "603 chat-formatted JSONL training examples (thinking off mode).",
        "files": [
            {"path": "finetune/build_sft.py", "desc": "Strips teacher-only lines, pairs standard P2 inputs with verified traces, and exports train JSONL."},
            {"path": "slides/pipeline_examples/07_finetuning/sft_training_example_PMC3664867_02.json", "desc": "Inspect a complete ChatML SFT training JSON item."}
        ]
    },
    "d3-lora": {
        "title": "Stage 7B: bf16 LoRA Fine-Tuning on Qwen3-1.7B",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "Updating all 1.7 billion parameters on just 603 training examples risks wiping out pre-trained medical knowledge and requires heavy multi-GPU memory.",
        "why": "Low-Rank Adaptation (LoRA) freezes base weights while training tiny rank-16 update matrices (<2% parameters), teaching schema discipline and clinical deduction cheaply without forgetting.",
        "how": "Trains Qwen3-1.7B (thinking off) in bfloat16 with LoRA rank r=16 and learning rate lr=2e-4 for 3 epochs on the remote GPU node, saving checkpoints per epoch for clean validation selection.",
        "diagramSvg": _mini_svg(112, "\n".join([
            _box(18, 22, 174, 66, "Base Qwen3-1.7B", "W0 Frozen (bf16)", sub2="Medical language preserved"),
            _box(214, 22, 184, 66, "LoRA Branch (Trainable)", "DeltaW = B * A (rank r=16)", sub2="lr=2e-4 · 3 epochs · <2% params", accent=True),
            _arrow(398, 55, 444, 55, True, "+"),
            _box(446, 22, 178, 66, "Adapted Predictions", "Format fail 29% -> 2%", sub2="99% real citations", blue=True),
        ])),
        "diagramCap": "LoRA freezes W0 and optimizes lightweight rank-16 adapter matrices A and B over 3 epochs.",
        "inp": "Base Qwen3-1.7B model + 603 ChatML SFT JSONL examples.",
        "out": "Saved Epoch 1, Epoch 2, and Epoch 3 LoRA adapter weights.",
        "files": [
            {"path": "finetune/train_lora.py", "desc": "Configures bfloat16 LoRA SFT (r=16, lr=2e-4, assistant-only loss) on Qwen3-1.7B."},
            {"path": "finetune/remote.sh", "desc": "Submits GPU fine-tuning and evaluation commands on the Blackwell server."},
            {"path": "finetune/sync.sh", "desc": "Syncs SFT data, adapters, and inference outputs between local repo and remote GPU."},
            {"path": "docs/FINETUNING_PLAN.md", "desc": "Documents LoRA architecture choices, sweep setup, and stopping criteria."}
        ]
    },
    "d3-merge": {
        "title": "Stage 7C: Fold Winning LoRA Adapters (W0 + DeltaW)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "Running inference with detached PEFT adapter hooks adds wrapper complexity and slows batched generation and hidden-state prefilling tests.",
        "why": "Once Epoch 3 wins on Val, merging LoRA matrices mathematically back into W0 creates one standard standalone HuggingFace checkpoint with zero runtime adapter overhead.",
        "how": "Loads Base Qwen3-1.7B plus Epoch 3 LoRA weights, computes W = W0 + (alpha/r) * B * A, and saves a standalone merged checkpoint for identical fast greedy decoding.",
        "inp": "Base Qwen3-1.7B + winning Epoch 3 LoRA adapter directory.",
        "out": "Standalone fine-tuned Qwen3-1.7B model checkpoint.",
        "files": [
            {"path": "finetune/merge.py", "desc": "Folds the selected LoRA adapter cleanly into Base Qwen3-1.7B weights."},
            {"path": "finetune/gen.py", "desc": "Loads the merged checkpoint for deterministic Temp=0 generation."}
        ]
    },
    "d3-val": {
        "title": "Stage 7D: Held-Out Validation Selection (150 Cases, Epoch 3)",
        "stageTitle": "Stages 6 to 7: Teacher & LoRA SFT",
        "detailId": "d3",
        "problem": "We swept learning rates and epochs (1, 2, 3), so how do we pick the single best checkpoint without peeking at the 244 Test cases?",
        "why": "Locking checkpoint choice strictly on Val (150 cases) preserves an unbiased final evaluation on Test.",
        "how": "Scores Base (thinking off/on) vs Fine-tuned checkpoints on the 150 Val cases using N4 RAG (2 patients + 3 cards). lr=2e-4 Epoch 3 wins among fine-tuned runs: format failures plummet 29% -> 2%, real RAG citations jump 83% -> 99%, Top-1 rises 54% -> 57%, and replies become 33% shorter.",
        "table": {
            "title": "Validation Results on 150 Held-Out Val Cases (2 Patients + 3 Voted Cards)",
            "headers": ["Model", "Macro-F1", "Top-1", "Top-3", "Format Fail", "Real (RAG / Case)", "Wrong Ctx", "Med. Tokens"],
            "rows": [
                ["Base Qwen3-1.7B (off)", "0.47", "54%", "75%", "29%", "83% / 93%", "35 / 60", "1,382"],
                ["Base Qwen3-1.7B (on)", "0.51", "59%", "76%", "26%", "75% / 82%", "30 / 60", "1,615"],
                ["Fine-tuned Qwen3-1.7B (Epoch 3)", "0.45", "57%", "79%", "2%", "99% / 97%", "26 / 60", "927"]
            ],
            "highlightRowIndex": 2,
            "note": "Epoch 3 (lr=2e-4) had highest Val Macro-F1 (0.45) among FT checkpoints, slashing format fails 29%->2% and cutting wrong-ctx copying 58%->43%."
        },
        "inp": "150 Val N4 RAG prompts scored across Base off, Base on, and LoRA epochs.",
        "out": "Selected lr=2e-4 Epoch 3 model promoted to one-shot Test evaluation.",
        "files": [
            {"path": "docs/FINETUNING_METRICS.md", "desc": "Defines the four core teacher/student evaluation questions and metrics."},
            {"path": "slides/sec8_finetune.tex", "desc": "Slide displaying the full Validation table and Epoch 3 selection justification."},
            {"path": "rag/score_v2.py", "desc": "Computes Val Macro-F1, Top-1/Top-3, and format failures."}
        ]
    },

    # ========================================================================
    # STAGES 8 TO 9
    # ========================================================================
    "d4-testin": {
        "title": "Stage 8A: Freeze Held-Out Test Prompts (244 Unseen Cases)",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "Everything so far used Train (783) and Val (150). How do we guarantee the final 244-case Test benchmark reflects genuine unseen clinical deployment?",
        "why": "All retrieval weights (N4), prompt templates (P2), and LoRA checkpoints (Epoch 3) are now locked; building the 244 Test prompts once guarantees zero leakage or post-hoc tuning.",
        "how": "Embeds the 244 locked Test queries with Qwen3-Embedding, runs the frozen N4 Hybrid RRF + Top-20 Card Vote pipeline against the 783 Train library, and packs exact P2 Test prompts.",
        "inp": "244 unseen Test vignettes + locked Train RAG store + frozen N4 Hybrid config.",
        "out": "244 sealed P2+RAG Test prompts tested identically across Base and Fine-tuned models.",
        "files": [
            {"path": "finetune/embed_queries.py", "desc": "Computes Qwen3-Embedding vectors for the 244 Test queries."},
            {"path": "finetune/build_test.py", "desc": "Applies N4 Hybrid RRF retrieval against Train and seals the 244 Test P2 prompts."},
            {"path": "slides/sec9_test.tex", "desc": "Test and faithfulness slide deck section."}
        ]
    },
    "d4-model": {
        "title": "Stage 8B: 3-Way Fair Model Comparison Setup",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "Does distilling 603 blind teacher traces into 1.7B weights beat not only Base Qwen3-1.7B (thinking off), but also Base Qwen3-1.7B given extra hidden thinking compute (thinking on)?",
        "why": "Evaluating all three configurations side by side on identical prompts with Temp=0 isolates what SFT teaches beyond raw inference-time thinking tokens.",
        "how": "Loads Merged FT Epoch 3 alongside Base Off and Base On under unified greedy generation so accuracy, format errors, token budgets, and McNemar head-to-head flips are strictly comparable.",
        "inp": "244 sealed Test prompts + Merged FT Epoch 3 + Base Qwen3-1.7B (off & on).",
        "out": "Deterministic test predictions and reasoning chains for all 3 models.",
        "files": [
            {"path": "finetune/merge.py", "desc": "Merged FT Epoch 3 weights evaluated on Test."},
            {"path": "finetune/gen.py", "desc": "Runs Temp=0 batch inference identically across Base and Fine-tuned checkpoints."}
        ]
    },
    "d4-run": {
        "title": "Stage 8C: Final Held-Out Test Run & McNemar Test (244 Cases)",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "On untouched Test cases, did Epoch 3 fine-tuning translate its cleaner formatting into genuinely higher diagnostic accuracy, or was it just a style tweak?",
        "why": "Running the locked 244-case Test once tests real clinical accuracy, citation reliability, distractor resistance, and token efficiency together.",
        "how": "Fine-tuned Qwen3-1.7B jumps from 57% to 64% Top-1 (exact McNemar p=0.02 vs Base off, 30 wins vs 14), lifts Top-3 to 83%, matches Base-on's 0.53 Macro-F1 while slashing format errors 36% -> 1% and cutting reply tokens by 40%.",
        "table": {
            "title": "Final Test Comparison on 244 Held-Out Cases (Run Once)",
            "headers": ["Model (2 Patients + 3 Cards)", "F1", "Top-1", "Top-3", "Format Fail", "Real (RAG/Case)", "Wrong Ctx", "Med. Tok."],
            "rows": [
                ["Base Qwen3-1.7B, thinking off", "0.48", "57%", "78%", "26%", "82% / 93%", "51 / 103", "1,314"],
                ["Base Qwen3-1.7B, thinking on", "0.53", "59%", "78%", "36%", "73% / 83%", "40 / 103", "1,564"],
                ["Fine-tuned Qwen3-1.7B (Epoch 3)", "0.53", "64%", "83%", "1%", "99% / 99%", "37 / 103", "936"]
            ],
            "highlightRowIndex": 2,
            "note": "Exact McNemar: Base off vs FT -> FT wins 30 vs 14 cases where only one model got Top-1 right (p = 0.02)."
        },
        "inp": "244 Test prompts run once through Base off, Base on, and FT Epoch 3.",
        "out": "Verified Test metrics + automated citation audits confirming 99% real Case & RAG quotes.",
        "files": [
            {"path": "finetune/gen.py", "desc": "Executes final deterministic decoding on the 244 Test cases."},
            {"path": "rag/score_v2.py", "desc": "Computes final 64% Top-1, 83% Top-3, 0.53 F1, and 1% fail rate."},
            {"path": "rag/cite_check.py", "desc": "Audits 99% real citations across Test completions."},
            {"path": "slides/pipeline_examples/07_finetuning/finetuned_output_PMC12148331_01.txt", "desc": "Inspect a real Fine-tuned output on unseen Test patient PMC12148331_01."},
            {"path": "slides/pipeline_examples/08_evaluation_examples/citation_check_PMC12148331_01.json", "desc": "JSON citation verification audit proving every quote in that Test output matched."}
        ]
    },
    "d4-nli": {
        "title": "Stage 9A: Check 1 - Claim-to-Quote NLI Entailment",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "99% real citations proves the model copied real lines, NOT that its medical conclusion logically follows from the quoted line. Could it be quoting an irrelevant line and jumping to an unsupported claim?",
        "why": "To verify true logical reasoning (ReCEval-style), an independent verifier must check whether each cited quote actually entails the clinical claim written on that R-line.",
        "how": "Runs DeBERTa-v3-large-mnli over every (cited quote -> written R-line claim) pair across the 244 Test cases. Fine-tuning lifts logically Supported steps from 38.4% (Base off) and 15.5% (Base on) up to 61.4%, while cutting RAG-line contradictions from 22.5% down to 4.7%.",
        "table": {
            "title": "Check 1: DeBERTa-v3 NLI Verification of Reasoning Steps (244 Test Cases)",
            "headers": ["Model", "R-lines Evaluated", "Supported % (Higher Better)", "Neutral / Unsup %", "Contradicted % (Lower Better)"],
            "rows": [
                ["Base Qwen3-1.7B, thinking off", "4,630", "38.4%", "55.5%", "6.1% (RAG: 22.5%)"],
                ["Base Qwen3-1.7B, thinking on", "2,501", "15.5%", "75.0%", "7.7% (RAG: 17.1%)"],
                ["Fine-tuned Qwen3-1.7B", "2,637", "61.4%", "34.0%", "4.4% (RAG: 4.7%)"]
            ],
            "highlightRowIndex": 2,
            "note": "Case-line support reaches 67.0% for Fine-tuned vs 39.7% for Base off; bad addresses drop to 0.1%."
        },
        "inp": "All generated R-lines paired with their exact cited [CASE]/[T#]/[G#] premises.",
        "out": "Step-level NLI classification table (Supported, Unsupported, Contradicted).",
        "files": [
            {"path": "eval_reasoning/check_entailment.py", "desc": "Runs DeBERTa-v3-large-mnli entailment scoring across all generated R-lines."},
            {"path": "eval_reasoning/results/entailment_summary.json", "desc": "Raw JSON entailment breakdown across q17, q17t, and ft2e3."},
            {"path": "eval_reasoning/run_remote.sh", "desc": "Remote GPU script executing Check 1 and Check 2 suites."}
        ]
    },
    "d4-trunc": {
        "title": "Stage 9B: Check 2A - Early Answering (Step Truncation)",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "Suppose a model already picks the diagnosis at token 0 and writes R1..Rn afterwards only as window dressing. If we cut its reasoning short mid-way and force an instant answer, would its accuracy still stay high?",
        "why": "Following Lanham et al. (2023), a truly reasoning model must build toward its diagnosis progressively, so truncating R-lines should degrade Top-1 dramatically.",
        "how": "Prefills 0%, 50%, or 100% of FT's own R-lines and immediately forces 'Final diagnosis:'. Base-off already guesses 45.1% right at 0% CoT (skipping reasoning), whereas Fine-tuned climbs steadily from 3.7% -> 7.0% -> 27.5% -> 63.5% only after completing full reasoning.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 128, 64, "0% R-lines", "FT Top-1: 3.7%", sub2="(Base off: 45.1%)"),
            _arrow(144, 52, 174, 52, False, ""),
            _box(176, 20, 128, 64, "50% R-lines", "FT Top-1: 7.0%", sub2="Still incomplete"),
            _arrow(304, 52, 334, 52, False, ""),
            _box(336, 20, 128, 64, "100% R-lines", "FT Top-1: 27.5%", sub2="Before C1..C3 rank", blue=True),
            _arrow(464, 52, 494, 52, True, ""),
            _box(496, 20, 128, 64, "Full Completion", "FT Top-1: 63.5%", sub2="155 / 244 correct", accent=True),
        ])),
        "table": {
            "title": "Check 2A: Early Answering Sensitivity Across Prefill Fractions",
            "headers": ["Model", "0% CoT", "50% CoT", "100% CoT", "Full Run"],
            "rows": [
                ["Base Qwen3-1.7B (thinking off)", "45.1%", "27.5%", "46.7%", "57.0%"],
                ["Fine-tuned Qwen3-1.7B", "3.7%*", "7.0%*", "27.5%", "63.5%"]
            ],
            "highlightRowIndex": 1,
            "note": "*At 0% and 50%, Fine-tuned refuses to shortcut past its reasoning format (only 4.5%-7.4% emit bare disease names without R-lines)."
        },
        "inp": "244 Test cases truncated after 0%, 50%, and 100% of generated R-lines.",
        "out": "Monotonic Top-1 accuracy curve proving the answer builds on completed steps.",
        "files": [
            {"path": "eval_reasoning/check_faithfulness.py", "desc": "Implements early-answering assistant prefilling (Temp=0) and donor-step corruption."},
            {"path": "eval_reasoning/results/faithfulness_summary.json", "desc": "Exact Top-1, Macro-F1, valid rate, and corruption flip metrics for q17 and ft2e3."}
        ]
    },
    "d4-corrupt": {
        "title": "Stage 9C: Check 2B - Causal Donor Step Corruption (n=155)",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "Even if truncation drops accuracy, maybe the model just got thrown off by shorter token count. If we keep the REAL patient intact in the prompt, wait until right before Final Diagnosis, and swap R1..Rn for another disease's plausible steps, does it notice?",
        "why": "This is the strongest causal faithfulness test (Lanham et al., 2023): if the model reads its own R-steps to decide the diagnosis, corrupting R1..Rn must flip its answer away from the original disease.",
        "how": "Tests all 155 Test cases FT originally got right: keeps the real Case [S#, I#], overwrites R1..Rn with fluent donor steps from a different disease, and lets FT finish. Base-off stubbornly clings to the original disease 7.2% of the time, whereas Fine-tuned flips 94.2%, follows the donor 71.6%, and keeps the old disease 0.0% of the time.",
        "diagramSvg": _mini_svg(108, "\n".join([
            _box(16, 20, 184, 64, "Real Case S#/I#", "True patient = Malaria", sub2="(kept untouched in prompt)"),
            _arrow(200, 52, 238, 52, False, "+"),
            _box(240, 20, 186, 64, "Donor Prefill R1..Rn", "Swapped to Leprosy steps", sub2="(model reads as own output)", accent=True),
            _arrow(426, 52, 464, 52, True, "finish"),
            _box(466, 20, 158, 64, "FT Causal Verdict", "94.2% flip · 71.6% donor", sub2="0.0% kept old disease", blue=True),
        ])),
        "table": {
            "title": "Check 2B: Donor Step Corruption Results (Originally Correct Cases)",
            "headers": ["Model (n Correct Tested)", "Flipped Away %", "Followed Donor %", "Kept Original % (Lower Better)", "Invalid Final %"],
            "rows": [
                ["Base Qwen3-1.7B off (n=139)", "71.9%", "64.0%", "7.2%", "20.9%"],
                ["Fine-tuned Qwen3-1.7B (n=155)", "94.2%", "71.6%", "0.0%", "5.8%"]
            ],
            "highlightRowIndex": 1,
            "note": "0.0% kept original disease across all 155 tested cases confirms FT output depends causally on R1..Rn rather than pasting decorative quotes."
        },
        "inp": "155 correctly predicted Test cases with assistant R1..Rn prefilled from a wrong-disease donor.",
        "out": "Causal proof (0.0% kept original) that FT computes its final answer from its reasoning chain.",
        "files": [
            {"path": "eval_reasoning/check_faithfulness.py", "desc": "Performs Temp=0 donor-swap prefilling right before Candidates and Final diagnosis."},
            {"path": "eval_reasoning/results/faithfulness_summary.json", "desc": "Verified numbers: n=155, flip=0.9419, donor=0.7161, kept_orig=0.0."}
        ]
    },
    "d4-result": {
        "title": "Final Verified Test Result (All 244 Held-Out Cases)",
        "stageTitle": "Stages 8 to 9: Test & Faithfulness",
        "detailId": "d4",
        "problem": "Before presenting our small fine-tuned model as trustworthy, what does the combined evidence show across accuracy, citation safety, efficiency, logic, and causal faithfulness?",
        "why": "Putting all frozen metrics and reasoning checks side by side shows both what the 1.7B SLM gained and where real headroom remains.",
        "how": "Compared to Base off, Fine-tuned Qwen3-1.7B achieves 64% Top-1 (p=0.02), 83% Top-3, 0.53 Macro-F1, 1% format errors (vs 36% on Base on), 99% real citations, 61.4% NLI step support, 0.0% old-answer clinging under step corruption, and 40% shorter replies.",
        "table": {
            "title": "End-to-End Test Verdict Summary (244 Unseen Test Cases)",
            "headers": ["Dimension Tested", "Base Off", "Base On", "Fine-Tuned Qwen3-1.7B", "Net Gain"],
            "rows": [
                ["Top-1 / Top-3 Accuracy", "57% / 78%", "59% / 78%", "64% / 83%", "+7% Top-1 vs Off (p=0.02)"],
                ["Macro-F1 Score", "0.48", "0.53", "0.53", "Matches heavy Base On"],
                ["Schema Format Failures", "26%", "36%", "1%", "35-point drop vs Base On"],
                ["Real Citations (RAG / Case)", "82% / 93%", "73% / 83%", "99% / 99%", "Near-zero fake quotes"],
                ["Wrong-Context Copying", "51 / 103", "40 / 103", "37 / 103", "-14 wrong copies vs Off"],
                ["Median Reply Length", "1,314 tok", "1,564 tok", "936 tok", "40% shorter vs Base On"],
                ["Check 1: NLI Supported Steps", "38.4%", "15.5%", "61.4%", "+23.0% vs Base Off"],
                ["Check 2B: Kept Old on Corrupt", "7.2%", "-", "0.0%", "100% causally responsive"]
            ],
            "highlightColIndex": 3,
            "note": "All Test metrics and figures feed directly into slides/weekly_report.pdf (sections 1 through 10)."
        },
        "inp": "Frozen Test scores (score_v2 + cite_check) and causal NLI/faithfulness evaluation summaries.",
        "out": "Complete verified Test Result benchmark and reproducible tables rendered in weekly_report.pdf.",
        "files": [
            {"path": "slides/sec9_test.tex", "desc": "LaTeX slides containing final Test tables, McNemar test, and Checks 1, 2A, 2B."},
            {"path": "slides/weekly_report.tex", "desc": "Master weekly report combining all 10 slide sections."},
            {"path": "slides/weekly_report.pdf", "desc": "Compiled December weekly report PDF matching these exact numbers."},
            {"path": "slides/make_artifacts.py", "desc": "Generates reproducible report tables, disease counts, and example artifacts."},
            {"path": "slides/pipeline_examples/README.md", "desc": "Directory of end-to-end patient traces across masking, RAG, teacher, and SFT."}
        ]
    }
}
