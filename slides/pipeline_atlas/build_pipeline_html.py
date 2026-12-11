#!/usr/bin/env python3
"""Build slm_v2_full_pipeline.html with zero em-dashes, beginner glossary,
clickable term anchors, embedded repo files with syntax highlighting, and zoomable code/SVG modals.
"""
import base64
import html
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from node_details import NODES_DATA

HERE = pathlib.Path(__file__).resolve()
DATASETS = HERE.parents[2] if HERE.parent.name == "pipeline_atlas" else pathlib.Path("/Users/apple/VGU/Year 4 2026-2027/Project_Dr. Tran Duc Khanh/Datasets")
ROOT = DATASETS.parent
OUT = DATASETS / "docs" / "slm_v2_full_pipeline.html"

BRANCH_FILES = [
    "README.md",
    "docs/METRICS_FROZEN.md",
    "docs/RAG_EXPERIMENT_PLAN.md",
    "docs/EXPERIMENT_RUNBOOK.md",
    "docs/FINETUNING_PLAN.md",
    "docs/FINETUNING_METRICS.md",
    "docs/RAG_V1.md",
    "docs/GIT_GUIDELINES.md",
    "rewrite/SYSTEM_PROMPT_v4.txt",
    "rewrite/build_rewrite.py",
    "rewrite/check_rewrite_v4.py",
    "rewrite/accepted_v4.json",
    "rewrite/split_final.py",
    "rewrite/split_final_report.txt",
    "rewrite/split_final.csv",
    "rewrite/build_cases_final.py",
    "data/example_case_PMC10876100_02.json",
    "prompts/v2/P2_structured.txt",
    "prompts/v2/P0_direct.txt",
    "prompts/v2/P1_structured_notags.txt",
    "prompts/v2/README.md",
    "rag/units.py",
    "rag/cite_check.py",
    "rag/score_v2.py",
    "rag/score_extra.py",
    "rag/build_library.py",
    "rag/build_rag_requests.py",
    "exp1/build_requests.py",
    "exp1/score.py",
    "exp2/make_cards.py",
    "exp2/embed.py",
    "exp2/retrieval.py",
    "exp2/build.py",
    "exp2/run_gen.py",
    "exp2/choose.py",
    "exp2/common.py",
    "exp2/SETUP.sha256.json",
    "exp2/README.md",
    "prompts/teacher/P2_teacher.txt",
    "prompts/teacher/README.md",
    "teacher/build_requests.py",
    "teacher/make_package.py",
    "teacher/collect.py",
    "teacher/score_teacher.py",
    "finetune/build_sft.py",
    "finetune/train_lora.py",
    "finetune/merge.py",
    "finetune/gen.py",
    "finetune/remote.sh",
    "finetune/sync.sh",
    "finetune/embed_queries.py",
    "finetune/build_test.py",
    "eval_reasoning/check_entailment.py",
    "eval_reasoning/check_faithfulness.py",
    "eval_reasoning/run_remote.sh",
    "eval_reasoning/results/entailment_summary.json",
    "eval_reasoning/results/faithfulness_summary.json",
    "slides/weekly_report.tex",
    "slides/sec1_data.tex",
    "slides/sec2_masking.tex",
    "slides/sec3_split.tex",
    "slides/sec4_metrics.tex",
    "slides/sec5_prompts.tex",
    "slides/sec6_rag.tex",
    "slides/sec7_teacher.tex",
    "slides/sec8_finetune.tex",
    "slides/sec9_test.tex",
    "slides/make_artifacts.py",
    "slides/pipeline_examples/README.md",
    "slides/pipeline_examples/03_masking/masking_before_after_PMC3664867_02.txt",
    "slides/pipeline_examples/04_prompts_and_representation/full_rag_input_PMC12148331_01.txt",
    "slides/pipeline_examples/04_prompts_and_representation/rag_patient_entry_example.txt",
    "slides/pipeline_examples/04_prompts_and_representation/rag_disease_card_echinococcosis.txt",
    "slides/pipeline_examples/06_teacher/teacher_prompt_diff.txt",
    "slides/pipeline_examples/06_teacher/teacher_output_PMC3664867_02.txt",
    "slides/pipeline_examples/07_finetuning/sft_training_example_PMC3664867_02.json",
    "slides/pipeline_examples/07_finetuning/finetuned_output_PMC12148331_01.txt",
    "slides/pipeline_examples/08_evaluation_examples/citation_check_PMC12148331_01.json",
]

LOCAL_FILES = [
    "Main_Pipeline/dataset_runner.py",
    "Main_Pipeline/checklists_26.md",
    "Main_Pipeline/llm_check.py",
    "Main_Pipeline/lookalike_map.csv",
    "Main_Pipeline/make_final_dataset.py",
]


def detect_lang(path: str) -> str:
    ext = pathlib.Path(path).suffix.lower()
    return {
        ".py": "python",
        ".sh": "bash",
        ".json": "json",
        ".tex": "latex",
        ".md": "markdown",
        ".csv": "csv",
        ".txt": "text",
    }.get(ext, "text")


def load_files():
    files = {}
    for rel in BRANCH_FILES:
        local_p = DATASETS / rel
        if local_p.exists():
            txt = local_p.read_text(encoding="utf-8", errors="replace")
            files[rel] = {
                "lang": detect_lang(rel),
                "source": "exp/rag-v2",
                "content": txt,
            }
            continue
        r = subprocess.run(
            ["git", "-C", str(DATASETS), "show", f"origin/exp/rag-v2:{rel}"],
            capture_output=True,
        )
        if r.returncode == 0:
            txt = r.stdout.decode("utf-8", errors="replace")
            files[rel] = {
                "lang": detect_lang(rel),
                "source": "origin/exp/rag-v2",
                "content": txt,
            }
    for rel in LOCAL_FILES:
        p = (DATASETS / rel) if (DATASETS / rel).exists() else (ROOT / rel)
        if p.exists():
            txt = p.read_text(encoding="utf-8", errors="replace")
            files[rel] = {
                "lang": detect_lang(rel),
                "source": "workspace (local)",
                "content": txt,
            }
    # Legacy folder inventory from branch
    r = subprocess.run(
        ["git", "-C", str(DATASETS), "ls-tree", "-r", "--name-only", "origin/exp/rag-v2", "legacy/"],
        capture_output=True,
        text=True,
    )
    legacy_list = r.stdout.strip() if r.returncode == 0 else "(empty)"
    files["legacy/"] = {
        "lang": "text",
        "source": "origin/exp/rag-v2",
        "content": "Retired files moved into legacy/ on origin/exp/rag-v2:\n\n" + legacy_list,
    }
    pdf_path = DATASETS / "slides" / "weekly_report.pdf"
    if not pdf_path.exists():
        pdf_path = ROOT / "weekly_report_december.pdf"
    pdf_b64 = ""
    if pdf_path.exists():
        pdf_b64 = base64.b64encode(pdf_path.read_bytes()).decode("ascii")
    files["slides/weekly_report.pdf"] = {
        "lang": "pdf",
        "source": "embedded base64 (slides/weekly_report.pdf)",
        "content": "slides/weekly_report.pdf",
        "b64": pdf_b64,
    }
    return files


GLOSSARY = [
    # (id, term, category, explanation, example, where_html)
    ("multicare", "MultiCaRe", "Data & Masking",
     "Open-access clinical case report corpus built from PubMed Central (PMC) articles, providing the raw patient narratives and figure captions.",
     "Case PMC3664867_02 (38-year-old rural man) comes from MultiCaRe.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 1</a> · <button class='file-chip' data-file='Main_Pipeline/dataset_runner.py'>dataset_runner.py</button>"),
    ("umls-doid", "UMLS / DOID", "Data & Masking",
     "Standard medical thesaurus (UMLS) and Disease Ontology IDs (DOID) used to build regex keyword lists for finding candidate tropical disease articles.",
     "Regex finds 2,298 candidate reports, including false hits like 'malaria was ruled out'.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 1</a> · <button class='file-chip' data-file='Main_Pipeline/dataset_runner.py'>dataset_runner.py</button>"),
    ("checklists", "WHO / EU Checklists", "Data & Masking",
     "Official clinical and laboratory case-definition rules across 26 diseases used to verify whether a patient truly has a disease.",
     "Echinococcosis confirms via typical organ lesion + positive serology.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 1</a> · <button class='file-chip' data-file='Main_Pipeline/checklists_26.md'>checklists_26.md</button>"),
    ("llm-judge", "LLM Judge (Labeler)", "Data & Masking",
     "An LLM reads each numbered report and ticks met checklist items using exact quotes; Python code verifies every quote exists and applies deterministic pass/fail rules.",
     "Produces 1,177 verified patients across 20 diseases (>20 patients per disease).",
     "<a class='stage-jump' href='#stage-1-3'>Stage 1</a> · <button class='file-chip' data-file='Main_Pipeline/llm_check.py'>llm_check.py</button>"),
    ("evidence-tiers", "Official / Lab / Author-stated", "Data & Masking",
     "Three evidence levels for patient labels: Official criteria met (792), Lab-confirmed (163), and Author-stated only (243). Validation and Test forbid author-stated cases.",
     "Test split (244) has 200 Official + 44 Lab + 0 Author-stated.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 1 &amp; 3</a> · <button class='file-chip' data-file='rewrite/split_final_report.txt'>split_final_report.txt</button>"),
    ("v4-masking", "v4 Delete-Only Masking", "Data & Masking",
     "Instead of paraphrasing text (which can leak answers via euphemisms), the AI assigns keep, delete_part (exact substring), or delete_whole per sentence with leak codes L1 to L8. Code copies kept words verbatim.",
     "Deletes 'hydatid cyst', 'bunch of grapefruit', and albendazole from PMC3664867_02; 1,088/1,177 score >= 3 (usable).",
     "<a class='stage-jump' href='#stage-1-3'>Stage 2</a> · <button class='file-chip' data-file='rewrite/SYSTEM_PROMPT_v4.txt'>SYSTEM_PROMPT_v4.txt</button>"),
    ("vignette", "Masked Vignette", "Data & Masking",
     "The cleaned, spoiler-free patient text built verbatim from kept sentences in v4 masking. Every model sees only the vignette (never the original diagnosis spoilers).",
     "Kept facts for PMC3664867_02: shoulder pain, Horner's syndrome, apical lung mass.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 2</a> · <button class='file-chip' data-file='data/example_case_PMC10876100_02.json'>example_case.json</button>"),
    ("article-split", "Article-Locked Split", "Data & Masking",
     "Train (783), Validation (150), and Test (244) grouped by article_id so two patients from the same journal paper never appear in different splits (preventing retrieval leakage).",
     "split_final.csv locks 664 train, 148 val, and 226 test articles by SHA-256.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 3</a> · <button class='file-chip' data-file='rewrite/split_final.py'>split_final.py</button>"),
    ("class-imbalance", "Class Imbalance", "Data & Masking",
     "Uneven patient counts across the 20 diseases: echinococcosis is ~25% of the dataset, while Zika fever, Chagas, scabies, and ascariasis have only 2 to 3 validation cases each.",
     "Training traces have 151 echinococcosis cases vs. only 4 Zika fever cases.",
     "<a class='stage-jump' href='#stage-1-3'>Stage 3</a> · <button class='file-chip' data-file='rewrite/split_final_report.txt'>split_final_report.txt</button>"),
    ("p2-prompt", "P0 / P1 / P2 Prompts", "Prompts & Citations",
     "Three prompt layouts tested in exp1: P0 (direct guess), P1 (structured reasoning without tags), and P2 (cited structured format requiring exact quotes and candidate checks). P2 is used everywhere.",
     "P2 forces: Reasoning R1..R10 -> Candidates C1..C3 -> Final diagnosis matching C1.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='prompts/v2/P2_structured.txt'>P2_structured.txt</button>"),
    ("r-lines", "R-lines (R1..R10)", "Prompts & Citations",
     "Numbered lines inside the 'Reasoning for the case:' section of a P2 reply. Each line states one finding grounded in an exact quote tag plus a short takeaway.",
     "R2. [CASE->S2: \"exposure to floodwater\"] Recent freshwater exposure.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='slides/pipeline_examples/07_finetuning/finetuned_output_PMC12148331_01.txt'>finetuned_output.txt</button>"),
    ("candidates-c", "Candidates (C1..C3)", "Prompts & Citations",
     "The top 3 diseases from the 20-disease list in P2. Each candidate states which R-lines it explains (and fails to explain) using disease cards and general medical knowledge.",
     "C1. leptospirosis: explains R1 to R8; C2. echinococcosis: does not explain R7 or R8.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='prompts/v2/P2_structured.txt'>P2_structured.txt</button>"),
    ("source-tags", "Source Tags (CASE / T# / G# / OWN)", "Prompts & Citations",
     "Coordinate prefixes required on every step: [CASE->...] for the mystery patient, [T#->...] for retrieved past patient #1/#2, [G#->...] for disease card #1..#3, and [OWN] for general medical logic only.",
     "[OWN] is forbidden from inventing specific lab thresholds or diagnostic criteria from memory.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='prompts/v2/README.md'>prompts/v2/README.md</button>"),
    ("line-prefixes", "S# / I# / K# Line Prefixes", "Prompts & Citations",
     "Line numbers inside the input prompt: S# = text sentence, I# = image caption, K# = past patient's confirmation criteria (from llm_check) and key findings (from v4 rewrite). CASE never has K#; cards G# have S# only.",
     "[T1->K1: \"Histopathology shows Paracoccidioides\"] cites past patient T1's lab proof.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='rag/build_library.py'>build_library.py</button>"),
    ("cite-check", "cite_check.py (Real Citations)", "Prompts & Citations",
     "Deterministic verifier that checks every quote against ONLY the exact line number cited: exact match or >=80% content-word stems with matching numbers and a negation guard (prevents quoting 'fever' from 'no fever').",
     "Fine-tuning lifted Real RAG citations on test from 82% to 99%.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 4</a> · <button class='file-chip' data-file='rag/cite_check.py'>cite_check.py</button>"),
    ("rag", "RAG (Retrieval-Augmented Generation)", "Retrieval & RAG",
     "Giving the small LLM relevant external context (2 past patients + 3 disease cards) before asking it to diagnose, compensating for limited medical knowledge in 1.7B weights.",
     "Lifts Qwen3-1.7B validation Macro-F1 from 0.12 (No RAG) to 0.51 (N4).",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='docs/RAG_EXPERIMENT_PLAN.md'>RAG_EXPERIMENT_PLAN.md</button>"),
    ("bm25", "BM25 (Best Matching 25)", "Retrieval & RAG",
     "Classic non-neural keyword ranker (k1=1.2, b=0.75) that rewards rare shared medical words via IDF while applying diminishing returns on repetition and normalizing for report length.",
     "'floodwater' (IDF 5.41) outweighs common 'abdominal' (IDF 1.47); gives rank rB (1..783).",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='rag/build_rag_requests.py'>build_rag_requests.py</button>"),
    ("qwen-emb", "Qwen3-Embedding-0.6B", "Retrieval & RAG",
     "Dense neural embedding model that turns clinical text into L2-normalized vectors so synonyms and paraphrases match via cosine similarity (computed in <1 ms as lib @ q).",
     "Matches 'fluid sac in liver' to 'hepatic cystic lesion' where BM25 finds 0 overlap; gives rank rE.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/embed.py'>embed.py</button>"),
    ("npz-store", ".npz Store (No Vector DB)", "Retrieval & RAG",
     "NumPy Zipped Archive (qwen3emb.npz) holding the 783 pre-computed library unit vectors in RAM. Replaces heavy vector databases (FAISS/Chroma/LightRAG) since 783 rows multiply instantly.",
     "e['lib'] @ e['q'][case_id] computes all 783 cosine similarities in one line.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/retrieval.py'>retrieval.py</button>"),
    ("hybrid-rrf", "Hybrid RRF (Reciprocal Rank Fusion)", "Retrieval & RAG",
     "Merges BM25 rank rB and Embedding rank rE without raw-score scale mismatch using 0.25/(60+rB) + 0.75/(60+rE), producing one combined ranking of the 783 train cases.",
     "Achieved top Train MRR@10 (0.63) and drives the final N4 context builder.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/retrieval.py'>retrieval.py</button>"),
    ("retrieval-metrics", "MRR@10 & Hit@k", "Retrieval & RAG",
     "Offline retrieval metrics (no LLM): Hit@k is the share of queries where a true-disease patient appears in the top k; MRR@10 is the mean 1/rank of the first matching patient.",
     "Hybrid (0.25 BM25) reaches 0.79 Val Hit@3 and 0.84 Val Hit@5.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='docs/EXPERIMENT_RUNBOOK.md'>EXPERIMENT_RUNBOOK.md</button>"),
    ("disease-cards", "Disease Cards [G1..G3]", "Retrieval & RAG",
     "20 deterministic reference notes built by code from checklists_26.md and lookalike_map.csv (Supports, Confirms via lab proof, Look-alikes). Numbered S# lines only.",
     "Card G3 for leptospirosis lists flood exposure, jaundice, and MAT titre criteria.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/make_cards.py'>make_cards.py</button>"),
    ("card-voting", "Card Voting (Top-20 Vote)", "Retrieval & RAG",
     "Selects which 3 disease cards to show by letting the top 20 Hybrid RRF patients vote with weight 1/rank for their gold disease, bridging narrative text to checklist phrasing.",
     "83% true-card recall in top 3 vs. only 57% for direct Case-to-Card embedding similarity.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/retrieval.py'>retrieval.py</button>"),
    ("n4-setup", "N4 (Final RAG Setup)", "Retrieval & RAG",
     "Winning configuration from the pre-registered 4-stage validation ablation: Hybrid RRF retriever + top 2 full past patients [T1, T2] + top 3 voted disease cards [G1..G3].",
     "Lifts mean 1.7B val Macro-F1 from 0.27 to 0.50; helps 48% and harms only 3% on Qwen3-1.7B.",
     "<a class='stage-jump' href='#stage-4-5'>Stage 5</a> · <button class='file-chip' data-file='exp2/choose.py'>choose.py</button>"),
    ("teacher-traces", "Teacher Traces", "Models & Training",
     "Complete worked P2 reasoning examples generated by Gemini Hydrogen High solving the 694 usable train cases blind (with N4 context, no gold label), then filtered to 603 correct, leak-free traces.",
     "Teacher scored 0.84 Macro-F1, 87% Top-1, 0% format fails, 100% real citations.",
     "<a class='stage-jump' href='#stage-6-7'>Stage 6</a> · <button class='file-chip' data-file='prompts/teacher/P2_teacher.txt'>P2_teacher.txt</button>"),
    ("sft", "SFT (Supervised Fine-Tuning)", "Models & Training",
     "Training Qwen3-1.7B directly on the 603 teacher outputs using plain student P2 prompts (5 teacher-only lines stripped), computing cross-entropy loss on completion tokens only with zero truncation.",
     "Max length 10,240 tokens ensures the Final diagnosis line is never cut off.",
     "<a class='stage-jump' href='#stage-6-7'>Stage 7</a> · <button class='file-chip' data-file='finetune/build_sft.py'>build_sft.py</button>"),
    ("lora", "LoRA (bf16)", "Models & Training",
     "Low-Rank Adaptation (r=16, alpha=32, dropout=0.05) on all 7 linear layers in bfloat16 (no 4-bit QLoRA noise), merged back into Qwen3-1.7B at epoch 3 (ft2e3, lr=2e-4).",
     "Cuts test format failures from 26% to 1% and reply length by 40% vs. thinking-on.",
     "<a class='stage-jump' href='#stage-6-7'>Stage 7</a> · <button class='file-chip' data-file='finetune/train_lora.py'>train_lora.py</button>"),
    ("thinking-mode", "Thinking On vs. Off", "Models & Training",
     "Qwen3 supports an internal <think>...</think> chain before answering. Base thinking-on improves F1 but suffers 36% format failures on test; fine-tuning with thinking-off achieves higher Top-1 (64% vs 59%) and 1% fails.",
     "Empty <think></think> block precedes R1..R10 in thinking-off mode.",
     "<a class='stage-jump' href='#stage-6-7'>Stage 7 &amp; 8</a> · <button class='file-chip' data-file='finetune/gen.py'>gen.py</button>"),
    ("macro-f1", "Macro-F1 / Top-1 / Top-3 / Format Fail", "Metrics & Verification",
     "Frozen evaluation metrics: Macro-F1 averages F1 equally across all 20 diseases (so rare diseases matter equally); Top-1 = Micro-F1; Top-3 checks C1..C3; Format Fail flags broken P2 replies.",
     "Test scores: 0.53 Macro-F1, 64% Top-1, 83% Top-3, 1% Format Fail.",
     "<a class='stage-jump' href='#stage-8-9'>Stage 8</a> · <button class='file-chip' data-file='rag/score_v2.py'>score_v2.py</button>"),
    ("wrong-ctx", "Followed Wrong Context", "Metrics & Verification",
     "Share of cases where the top retrieved patient T1 had the wrong disease AND the model blindly copied T1's disease as its Final diagnosis.",
     "Drops from 51/103 (Base off) to 37/103 (Fine-tuned) on test.",
     "<a class='stage-jump' href='#stage-8-9'>Stage 8</a> · <button class='file-chip' data-file='teacher/score_teacher.py'>score_teacher.py</button>"),
    ("mcnemar", "Exact McNemar Test", "Metrics & Verification",
     "Paired statistical test comparing two models on the exact same 244 test cases by counting cases where only Model A or only Model B was right.",
     "Base off vs. Fine-tuned: 14 vs. 30 unique wins (p = 0.02, statistically significant).",
     "<a class='stage-jump' href='#stage-8-9'>Stage 8</a> · <button class='file-chip' data-file='slides/sec9_test.tex'>sec9_test.tex</button>"),
    ("nli-check", "Check 1: Claim-to-Quote NLI", "Metrics & Verification",
     "ReCEval-style DeBERTa-v3 NLI check testing whether every R-line's interpretation logically follows (Supported), is Neutral, or Contradicts its exact quoted prompt line.",
     "Fine-tuning lifts Supported claims 38.4% -> 61.4% and cuts RAG contradictions 22.5% -> 4.7%.",
     "<a class='stage-jump' href='#stage-8-9'>Stage 9</a> · <button class='file-chip' data-file='eval_reasoning/check_entailment.py'>check_entailment.py</button>"),
    ("truncation-check", "Check 2A: Early Answering / Truncation", "Metrics & Verification",
     "Lanham et al. (2023) prefill test forcing Final diagnosis: after 0%, 50%, or 100% of R-lines at Temp=0 to see whether the model relies on its reasoning steps rather than shortcutting.",
     "Fine-tuned resists skipping its trained chain at 0%/50% (3.7%/7.0% Top-1) and reaches 63.5% full.",
     "<a class='stage-jump' href='#stage-8-9'>Stage 9</a> · <button class='file-chip' data-file='eval_reasoning/check_faithfulness.py'>check_faithfulness.py</button>"),
    ("corruption-check", "Check 2B: Step Corruption", "Metrics & Verification",
     "On originally correct test cases (n=155), keeps the real patient prompt intact but swaps R1..Rn for another disease's reasoning lines to test causal dependence.",
     "94.2% flip away, 71.6% adopt the corrupted donor disease, and 0.0% cling to the original answer.",
     "<a class='stage-jump' href='#stage-8-9'>Stage 9</a> · <button class='file-chip' data-file='eval_reasoning/check_faithfulness.py'>check_faithfulness.py</button>"),
    ("legacy-dir", "legacy/ (LightRAG & Dual-Brain)", "Retrieval & RAG",
     "Archived older prototypes (LightRAG knowledge-graph benchmark and Dual-Brain degree-discounting code) moved out of the main path when SLM-v2 was built.",
     "Replaced by deterministic v4 masking, Hybrid RRF, and checklist disease cards.",
     "<a class='stage-jump' href='#overview'>Overview</a> · <button class='file-chip' data-file='legacy/'>legacy/</button>"),
]


def tlink(tid: str, label: str) -> str:
    return f"<a class='term-link' href='#term-{tid}'>{html.escape(label)}</a>"


def fchip(path: str, label: str = None) -> str:
    lbl = label or path
    return f"<button class='file-chip' data-file='{html.escape(path)}' title='Click to inspect {html.escape(path)}'>{html.escape(lbl)}</button>"


def zoom_bar(diagram_id: str, title: str) -> str:
    return f"""
      <div class="diagram-toolbar" data-diagram="{diagram_id}">
        <span class="toolbar-label">Diagram Controls</span>
        <div class="toolbar-btns">
          <button type="button" class="z-btn" data-action="out" title="Zoom out">- Zoom Out</button>
          <span class="z-pct">100%</span>
          <button type="button" class="z-btn" data-action="in" title="Zoom in">+ Zoom In</button>
          <button type="button" class="z-btn" data-action="reset" title="Reset zoom">Reset</button>
          <button type="button" class="z-btn z-expand" data-action="expand" data-title="{html.escape(title)}" title="Open in popup viewer with zoom">Expand Popup</button>
        </div>
      </div>"""


def build_glossary_rows() -> str:
    rows = []
    for tid, term, cat, expl, ex, where in GLOSSARY:
        rows.append(
            f"""        <tr id="term-{tid}" data-cat="{html.escape(cat)}" data-search="{html.escape((term + ' ' + cat + ' ' + expl + ' ' + ex).lower())}">
          <td class="g-term"><strong>{html.escape(term)}</strong></td>
          <td class="g-cat"><span class="cat-pill">{html.escape(cat)}</span></td>
          <td class="g-expl">{html.escape(expl)}</td>
          <td class="g-ex">{html.escape(ex)}</td>
          <td class="g-where">{where}</td>
        </tr>"""
        )
    return "\n".join(rows)


def main():
    files_data = load_files()
    # Escape </ so embedded JSON can never close <script> prematurely
    files_json = json.dumps(files_data, ensure_ascii=False).replace("</", "<\\/")
    nodes_json = json.dumps(NODES_DATA, ensure_ascii=False).replace("</", "<\\/")

    glossary_rows = build_glossary_rows()

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>SLM-v2 Full Pipeline: Data to Fine-Tuning &amp; Reasoning Verification</title>
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&family=Noto+Serif:ital@0;1&family=Noto+Sans+KR:wght@400;500;600&family=Noto+Serif+KR:wght@400&family=Noto+Sans+TC:wght@400;500;600&family=Noto+Serif+TC:wght@400&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --color-paper:   #f5f5f5;
      --color-paper-2: #ececec;
      --color-ink:     #2d3142;
      --color-muted:   #4f5d75;
      --color-soft:    #5a6580;
      --color-rule:    rgba(45, 49, 66, 0.14);
      --color-accent:  #bf4520;
      --color-link:    #2e5aa8;
      --font-sans:     'Geist', system-ui, sans-serif;
      --font-serif:    'Instrument Serif', 'Noto Serif', 'Noto Serif KR', serif;
      --font-mono:     'Geist Mono', ui-monospace, monospace;
    }}

    html {{ scroll-behavior: smooth; }}

    body {{
      font-family: var(--font-sans);
      background: var(--color-paper);
      color: var(--color-ink);
      line-height: 1.55;
      padding: 2.5rem 2rem 5rem;
    }}

    .page {{ max-width: 1240px; margin: 0 auto; }}

    header.hero {{
      padding-bottom: 1.5rem;
      border-bottom: 1px solid var(--color-rule);
      margin-bottom: 2rem;
    }}

    .hero-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      flex-wrap: wrap;
      gap: 1rem;
    }}

    .hero-left {{ flex: 1 1 520px; }}

    .mode-switch {{
      display: inline-flex;
      background: var(--color-paper-2);
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 3px;
      gap: 3px;
      flex-shrink: 0;
    }}

    .mode-btn {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 500;
      padding: 0.42rem 0.85rem;
      border: none;
      border-radius: 4px;
      background: transparent;
      color: var(--color-muted);
      cursor: pointer;
      transition: background 0.15s ease, color 0.15s ease;
    }}

    .mode-btn:hover {{ color: var(--color-ink); }}
    .mode-btn.active {{
      background: var(--color-ink);
      color: #ffffff;
    }}

    /* Presenting Mode: clean, uncluttered overview + popup detail flow */
    body.presenting-mode {{
      padding: 1.75rem 2rem 2.5rem;
    }}

    body.presenting-mode header.hero {{
      margin-bottom: 1.25rem;
      padding-bottom: 1rem;
    }}

    body.presenting-mode .hero .subtitle,
    body.presenting-mode .hero nav.toc,
    body.presenting-mode #glossary,
    body.presenting-mode #stage-1-3,
    body.presenting-mode #stage-4-5,
    body.presenting-mode #stage-6-7,
    body.presenting-mode #stage-8-9,
    body.presenting-mode #overview .eyebrow,
    body.presenting-mode #overview h2,
    body.presenting-mode #overview .lead,
    body.presenting-mode #overview .concept-strip,
    body.presenting-mode #overview .diagram-toolbar,
    body.presenting-mode #overview .cards-3,
    body.presenting-mode footer {{
      display: none !important;
    }}

    body.presenting-mode #overview {{
      padding: 0;
      border-bottom: none;
    }}

    body.presenting-mode #wrap-d0 {{
      border-radius: 8px;
      border: 1px solid var(--color-rule);
      background: var(--color-paper);
      max-height: none;
      margin-bottom: 0.9rem;
    }}

    body.presenting-mode #wrap-d0 svg {{
      min-width: 0;
      width: 100%;
    }}

    .present-bar {{
      display: none;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.75rem;
      padding: 0.65rem 0.9rem;
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
    }}

    body.presenting-mode .present-bar {{ display: flex; }}

    .present-hint {{
      font-family: var(--font-mono);
      font-size: 0.76rem;
      color: var(--color-muted);
    }}

    .present-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
    }}

    .present-pill {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      padding: 0.28rem 0.62rem;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: var(--color-paper);
      color: var(--color-ink);
      cursor: pointer;
    }}

    .present-pill:hover {{
      border-color: var(--color-accent);
      color: var(--color-accent);
      background: rgba(191, 69, 32, 0.06);
    }}

    /* Clickable Overview stage boxes & Detail diagram nodes */
    svg rect[data-detail],
    svg rect[data-node] {{
      cursor: pointer;
      transition: stroke-width 0.12s ease, opacity 0.12s ease;
    }}

    svg rect[data-detail]:hover,
    svg rect[data-node]:hover {{
      stroke-width: 2;
      stroke: #bf4520;
    }}

    /* Step / Node Inspector inside Popup Modal */
    .step-view {{
      max-width: 920px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 0.9rem;
    }}

    .step-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.85rem;
    }}

    @media (max-width: 760px) {{
      .step-grid {{ grid-template-columns: 1fr; }}
    }}

    .step-box {{
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 0.9rem 1rem;
    }}

    .step-box.focal-box {{
      border-color: rgba(191, 69, 32, 0.35);
      background: rgba(191, 69, 32, 0.03);
    }}

    .step-label {{
      font-family: var(--font-mono);
      font-size: 0.7em;
      font-weight: 600;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--color-accent);
      margin-bottom: 0.35rem;
    }}

    .step-box p {{
      font-size: 0.88em;
      color: var(--color-ink);
      line-height: 1.5;
    }}

    .step-io {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.85rem;
    }}

    @media (max-width: 760px) {{
      .step-io {{ grid-template-columns: 1fr; }}
    }}

    .step-files {{
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
    }}

    .step-file-row {{
      display: flex;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 0.45rem 0.65rem;
      font-size: 0.84em;
      color: var(--color-muted);
      padding-bottom: 0.45rem;
      border-bottom: 1px solid var(--color-rule);
    }}

    .step-file-row:last-child {{
      border-bottom: none;
      padding-bottom: 0;
    }}

    .step-diagram-card {{
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 0.75rem 0.9rem;
    }}

    .step-diagram-cap {{
      margin-top: 0.45rem;
      font-size: 0.79em;
      color: var(--color-muted);
      text-align: center;
    }}

    .step-table-wrap {{
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 0.85rem 1rem;
      overflow-x: auto;
    }}

    .step-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.82em;
      margin-top: 0.35rem;
    }}

    .step-table th {{
      text-align: left;
      font-family: var(--font-mono);
      font-size: 0.72em;
      font-weight: 600;
      color: var(--color-muted);
      padding: 0.45rem 0.55rem;
      border-bottom: 1.5px solid rgba(45,49,66,0.2);
      white-space: nowrap;
    }}

    .step-table td {{
      padding: 0.45rem 0.55rem;
      border-bottom: 1px solid var(--color-rule);
      color: var(--color-ink);
      font-family: var(--font-sans);
    }}

    .step-table tr.win-row td {{
      background: rgba(191, 69, 32, 0.08);
      font-weight: 600;
      color: #2d3142;
    }}

    .step-table tr.win-row td:first-child {{
      color: var(--color-accent);
    }}

    .step-table th.win-col,
    .step-table td.win-col {{
      background: rgba(191, 69, 32, 0.08);
      font-weight: 600;
      color: var(--color-accent);
    }}

    .step-table-note {{
      margin-top: 0.5rem;
      font-size: 0.78em;
      color: var(--color-muted);
      line-height: 1.45;
    }}

    .step-ex {{
      margin-top: 0.4rem;
      background: #f5f5f5;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      padding: 0.65rem 0.8rem;
      font-family: var(--font-mono);
      font-size: 0.77em;
      line-height: 1.5;
      color: var(--color-ink);
      white-space: pre-wrap;
      overflow-x: auto;
    }}

    .node-hint-bar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.5rem;
      font-family: var(--font-mono);
      font-size: 0.76rem;
      color: var(--color-muted);
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 0.65rem 0.9rem;
      margin-top: 0.5rem;
    }}

    .eyebrow {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      font-weight: 500;
      letter-spacing: 0.18em;
      text-transform: uppercase;
      color: var(--color-muted);
      margin-bottom: 0.45rem;
    }}

    h1 {{
      font-family: var(--font-serif);
      font-size: clamp(2rem, 3vw + 0.8rem, 2.75rem);
      font-weight: 400;
      letter-spacing: -0.02em;
      line-height: 1.12;
      color: var(--color-ink);
      margin-bottom: 0.75rem;
    }}

    .subtitle {{
      font-size: 0.96rem;
      color: var(--color-muted);
      max-width: 84ch;
      margin-bottom: 1.25rem;
    }}

    nav.toc {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem 0.65rem;
    }}

    nav.toc a {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      color: var(--color-ink);
      text-decoration: none;
      border: 1px solid var(--color-rule);
      background: #ffffff;
      padding: 0.38rem 0.75rem;
      border-radius: 4px;
    }}

    nav.toc a:hover {{
      border-color: var(--color-accent);
      color: var(--color-accent);
    }}

    section.stage {{
      padding: 2.25rem 0;
      border-bottom: 1px solid var(--color-rule);
      scroll-margin-top: 16px;
    }}

    section.stage:last-of-type {{ border-bottom: none; }}

    h2 {{
      font-family: var(--font-serif);
      font-size: clamp(1.5rem, 2vw + 0.6rem, 2rem);
      font-weight: 400;
      letter-spacing: -0.015em;
      line-height: 1.18;
      color: var(--color-ink);
      margin-bottom: 0.5rem;
    }}

    .lead {{
      font-size: 0.92rem;
      color: var(--color-muted);
      max-width: 88ch;
      margin-bottom: 1rem;
    }}

    /* Clickable Terms & File Chips */
    a.term-link {{
      color: var(--color-link);
      text-decoration: none;
      border-bottom: 1px dashed rgba(46, 90, 168, 0.45);
      font-weight: 500;
      cursor: pointer;
    }}

    a.term-link:hover {{
      color: var(--color-accent);
      border-bottom-color: var(--color-accent);
    }}

    button.file-chip {{
      font-family: var(--font-mono);
      font-size: 0.76rem;
      background: #eceef3;
      color: #1f3d7a;
      border: 1px solid rgba(46, 90, 168, 0.25);
      border-radius: 4px;
      padding: 0.08rem 0.42rem;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.25rem;
      vertical-align: baseline;
      transition: border-color 0.15s, background 0.15s;
    }}

    button.file-chip::before {{
      content: "[]";
      font-size: 0.64rem;
      opacity: 0.7;
    }}

    button.file-chip:hover {{
      background: rgba(191, 69, 32, 0.10);
      border-color: var(--color-accent);
      color: var(--color-accent);
    }}

    .stage-jump {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      color: var(--color-ink);
      text-decoration: none;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      padding: 0.08rem 0.36rem;
      background: #ffffff;
    }}

    .stage-jump:hover {{ border-color: var(--color-accent); color: var(--color-accent); }}

    .concept-strip {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
      margin: 0.75rem 0 1rem;
    }}

    .concept-strip-label {{
      font-family: var(--font-mono);
      font-size: 0.7rem;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: var(--color-soft);
      margin-right: 0.25rem;
    }}

    .concept-strip a.term-link {{
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      padding: 0.14rem 0.48rem;
      font-size: 0.76rem;
    }}

    /* Glossary Table */
    .glossary-controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
      align-items: center;
      margin-bottom: 0.9rem;
    }}

    .glossary-search {{
      font-family: var(--font-mono);
      font-size: 0.8rem;
      padding: 0.45rem 0.75rem;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      background: #ffffff;
      color: var(--color-ink);
      min-width: 240px;
      flex: 1 1 240px;
      max-width: 340px;
    }}

    .cat-filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem;
    }}

    .cat-btn {{
      font-family: var(--font-mono);
      font-size: 0.71rem;
      padding: 0.35rem 0.6rem;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: #ffffff;
      color: var(--color-muted);
      cursor: pointer;
    }}

    .cat-btn.active {{
      background: var(--color-ink);
      color: #ffffff;
      border-color: var(--color-ink);
    }}

    .glossary-wrap {{
      width: 100%;
      overflow-x: auto;
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
    }}

    table.glossary {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.83rem;
      min-width: 860px;
    }}

    table.glossary thead th {{
      font-family: var(--font-mono);
      font-size: 0.71rem;
      font-weight: 600;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--color-muted);
      text-align: left;
      padding: 0.75rem 0.85rem;
      background: var(--color-paper-2);
      border-bottom: 1px solid var(--color-rule);
      position: sticky;
      top: 0;
    }}

    table.glossary tbody tr {{
      border-bottom: 1px solid var(--color-rule);
      scroll-margin-top: 24px;
      transition: background 0.35s ease;
    }}

    table.glossary tbody tr:last-child {{ border-bottom: none; }}
    table.glossary tbody tr:hover {{ background: rgba(45, 49, 66, 0.025); }}
    table.glossary tbody tr.flash-row {{ background: rgba(191, 69, 32, 0.14); }}

    table.glossary td {{
      padding: 0.65rem 0.85rem;
      vertical-align: top;
    }}

    .g-term {{ width: 18%; color: var(--color-ink); }}
    .g-cat {{ width: 13%; }}
    .g-expl {{ width: 31%; color: var(--color-ink); }}
    .g-ex {{ width: 22%; color: var(--color-muted); font-size: 0.8rem; }}
    .g-where {{ width: 16%; }}

    .cat-pill {{
      font-family: var(--font-mono);
      font-size: 0.68rem;
      background: var(--color-paper);
      border: 1px solid var(--color-rule);
      padding: 0.12rem 0.42rem;
      border-radius: 4px;
      color: var(--color-muted);
      display: inline-block;
      white-space: nowrap;
    }}

    /* Diagram Toolbar & Zoom Container */
    .diagram-toolbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
      padding: 0.45rem 0.75rem;
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-bottom: none;
      border-radius: 6px 6px 0 0;
    }}

    .toolbar-label {{
      font-family: var(--font-mono);
      font-size: 0.7rem;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--color-soft);
    }}

    .toolbar-btns {{
      display: flex;
      align-items: center;
      gap: 0.35rem;
    }}

    .z-btn {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      padding: 0.25rem 0.55rem;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: var(--color-paper);
      color: var(--color-ink);
      cursor: pointer;
    }}

    .z-btn:hover {{ border-color: var(--color-accent); color: var(--color-accent); }}

    .z-btn.z-expand {{
      background: rgba(191, 69, 32, 0.08);
      border-color: rgba(191, 69, 32, 0.35);
      color: var(--color-accent);
      font-weight: 500;
    }}

    .z-pct {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      min-width: 44px;
      text-align: center;
      color: var(--color-muted);
    }}

    .diagram-container {{
      width: 100%;
      overflow: auto;
      border: 1px solid var(--color-rule);
      border-radius: 0 0 6px 6px;
      background: var(--color-paper);
      margin-bottom: 1.25rem;
      max-height: 760px;
    }}

    .diagram-zoom-stage {{
      transform-origin: top left;
      width: 100%;
    }}

    .diagram-zoom-stage svg {{
      width: 100%;
      min-width: 1200px;
      display: block;
    }}

    .step-diagram-card svg {{
      min-width: 0 !important;
      width: 100%;
      height: auto;
      display: block;
    }}

    /* Cards */
    .cards {{
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 1rem;
      margin-top: 0.75rem;
    }}

    .cards-3 {{
      display: grid;
      grid-template-columns: 1.15fr 1fr 0.85fr;
      gap: 1rem;
      margin-top: 0.75rem;
    }}

    @media (max-width: 880px) {{
      .cards, .cards-3 {{ grid-template-columns: 1fr; }}
    }}

    .card {{
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 6px;
      padding: 1rem 1.15rem;
    }}

    .card h3 {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      font-weight: 600;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--color-muted);
      margin-bottom: 0.6rem;
      display: flex;
      align-items: center;
      gap: 0.45rem;
    }}

    .dot {{
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--color-muted);
      display: inline-block;
    }}

    .dot-accent {{ background: var(--color-accent); }}

    .card ul {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      font-size: 0.84rem;
      color: var(--color-ink);
    }}

    .card li strong {{ font-weight: 600; }}

    code.inline {{
      font-family: var(--font-mono);
      font-size: 0.78rem;
      background: var(--color-paper-2);
      padding: 0.1rem 0.32rem;
      border-radius: 3px;
      color: var(--color-ink);
    }}

    .metric-row {{
      display: flex;
      justify-content: space-between;
      border-bottom: 1px solid var(--color-rule);
      padding: 0.32rem 0;
      font-size: 0.82rem;
      gap: 0.5rem;
    }}

    .metric-row:last-child {{ border-bottom: none; }}
    .metric-val {{ font-family: var(--font-mono); font-weight: 600; color: var(--color-accent); white-space: nowrap; }}

    /* Floating Return Button after Term Jump */
    #return-pill {{
      position: fixed;
      bottom: 20px;
      right: 20px;
      z-index: 900;
      display: none;
      font-family: var(--font-mono);
      font-size: 0.76rem;
      padding: 0.5rem 0.9rem;
      background: var(--color-ink);
      color: #ffffff;
      border: 1px solid var(--color-ink);
      border-radius: 6px;
      cursor: pointer;
    }}

    #return-pill:hover {{ background: var(--color-accent); border-color: var(--color-accent); }}

    /* Popup Viewer Modal (Code, Prompts, Files, and Smooth Pan/Zoom SVG Diagrams) */
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(24, 27, 38, 0.42);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      z-index: 1000;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.25rem;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.18s ease;
    }}

    .modal-backdrop.open {{
      opacity: 1;
      pointer-events: auto;
    }}

    .modal-dialog {{
      width: min(1220px, 96vw);
      height: min(90vh, 900px);
      background: #ffffff;
      border: 1px solid var(--color-rule);
      border-radius: 10px;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      transform: scale(0.975);
      transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    .modal-backdrop.open .modal-dialog {{
      transform: scale(1);
    }}

    .modal-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      padding: 0.75rem 1rem;
      background: var(--color-paper);
      border-bottom: 1px solid var(--color-rule);
    }}

    .modal-title-wrap {{
      display: flex;
      flex-direction: column;
      gap: 0.15rem;
      min-width: 200px;
    }}

    .modal-title {{
      font-family: var(--font-mono);
      font-size: 0.88rem;
      font-weight: 600;
      color: var(--color-ink);
    }}

    .modal-meta {{
      font-family: var(--font-mono);
      font-size: 0.72rem;
      color: var(--color-soft);
    }}

    .modal-controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.4rem;
    }}

    .modal-search {{
      font-family: var(--font-mono);
      font-size: 0.75rem;
      padding: 0.28rem 0.55rem;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: #ffffff;
      color: var(--color-ink);
      width: 170px;
    }}

    .m-btn {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      padding: 0.3rem 0.6rem;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: #ffffff;
      color: var(--color-ink);
      cursor: pointer;
    }}

    .m-btn:hover {{ border-color: var(--color-accent); color: var(--color-accent); }}
    .m-btn.close-btn {{ background: var(--color-ink); color: #ffffff; border-color: var(--color-ink); }}
    .m-btn.close-btn:hover {{ background: var(--color-accent); border-color: var(--color-accent); }}

    .modal-body {{
      flex: 1 1 auto;
      overflow: auto;
      background: #fafafa;
      padding: 1rem;
      position: relative;
    }}

    .modal-body.svg-pan-mode {{
      overflow: hidden;
      padding: 0;
      background: var(--color-paper);
      cursor: grab;
      user-select: none;
      touch-action: none;
    }}

    .modal-body.svg-pan-mode.is-dragging {{
      cursor: grabbing;
    }}

    .modal-caption {{
      display: none;
      padding: 0.55rem 1rem;
      background: #ffffff;
      border-top: 1px solid var(--color-rule);
      font-size: 0.84rem;
      color: var(--color-muted);
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      flex-wrap: wrap;
    }}

    .modal-caption.visible {{ display: flex; }}

    .modal-caption-hint {{
      font-family: var(--font-mono);
      font-size: 0.71rem;
      color: var(--color-soft);
      white-space: nowrap;
    }}

    /* Picture / SVG zoom canvas inside modal */
    .modal-svg-wrap {{
      position: absolute;
      top: 0;
      left: 0;
      transform-origin: 0 0;
      will-change: transform;
    }}

    .modal-svg-wrap.animate-zoom {{
      transition: transform 0.16s cubic-bezier(0.22, 1, 0.36, 1);
    }}

    .modal-svg-wrap svg {{
      min-width: 1200px;
      width: 1200px;
      height: 560px;
      display: block;
    }}

    /* Code viewer with line numbers and syntax highlighting */
    .code-view {{
      font-family: var(--font-mono);
      font-size: 13px;
      line-height: 1.55;
      tab-size: 4;
      color: #2d3142;
      white-space: pre;
    }}

    .code-line {{
      display: grid;
      grid-template-columns: 4.2em 1fr;
      gap: 0.75rem;
      padding: 0 0.35rem;
      border-radius: 2px;
    }}

    .code-line:hover {{ background: rgba(45, 49, 66, 0.04); }}
    .code-line.match-line {{ background: rgba(191, 69, 32, 0.12); }}

    .ln {{
      color: #8b95a8;
      text-align: right;
      user-select: none;
      border-right: 1px solid rgba(45, 49, 66, 0.1);
      padding-right: 0.65rem;
    }}

    .lc {{ white-space: pre-wrap; word-break: break-word; }}

    /* Syntax tokens */
    .tok-kw {{ color: #bf4520; font-weight: 600; }}
    .tok-str {{ color: #2b6f47; }}
    .tok-com {{ color: #7a8599; font-style: italic; }}
    .tok-num {{ color: #2e5aa8; }}
    .tok-key {{ color: #2e5aa8; font-weight: 600; }}
    .tok-tag {{ color: #8c3b9c; font-weight: 600; }}
    .tok-hit {{ background: #ffe08a; color: #111111; border-radius: 2px; padding: 0 1px; }}

    .pdf-frame {{
      width: 100%;
      height: 100%;
      border: 1px solid var(--color-rule);
      border-radius: 4px;
      background: #ffffff;
    }}

    footer {{
      margin-top: 2rem;
      padding-top: 1.25rem;
      border-top: 1px solid var(--color-rule);
      font-family: var(--font-mono);
      font-size: 0.74rem;
      color: var(--color-soft);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.5rem;
    }}

    @media print {{
      body {{ padding: 1rem; }}
      .diagram-toolbar, .glossary-controls, #return-pill, .modal-backdrop {{ display: none !important; }}
      .diagram-container {{ overflow: visible; max-height: none; border: none; }}
      svg {{ min-width: 0; }}
    }}
  </style>
</head>
<body class="presenting-mode">
  <div class="page">
    <header class="hero">
      <div class="hero-top">
        <div class="hero-left">
          <p class="eyebrow">Branch origin/exp/rag-v2 · SLM-v2 Interactive Pipeline Atlas</p>
          <h1>Small Language Models for Tropical Disease Diagnosis</h1>
        </div>
        <div class="mode-switch" role="tablist" aria-label="View mode">
          <button type="button" class="mode-btn active" id="btn-mode-presenting" data-mode="presenting" role="tab" aria-selected="true">Presenting Mode</button>
          <button type="button" class="mode-btn" id="btn-mode-understanding" data-mode="understanding" role="tab" aria-selected="false">Understanding Mode</button>
        </div>
      </div>
      <p class="subtitle">
        Complete end-to-end visual guide on <code class="inline">exp/rag-v2</code>: from {tlink("multicare", "MultiCaRe")} cohort curation and {tlink("v4-masking", "v4 delete-only masking")}, through {tlink("hybrid-rrf", "Hybrid RRF")} {tlink("rag", "RAG")} ({tlink("n4-setup", "N4")}) and Gemini {tlink("teacher-traces", "teacher traces")}, to {tlink("lora", "LoRA")} {tlink("sft", "SFT")} of <code class="inline">Qwen3-1.7B</code> and causal reasoning checks on 244 held-out test cases. Click any <span style="color:#2e5aa8;font-weight:500;">blue term</span> to jump to the Glossary, or click any <span style="font-family:var(--font-mono);font-size:0.82rem;background:#eceef3;padding:0.06rem 0.3rem;border-radius:3px;">[] file chip</span> to inspect and zoom the actual code or prompt.
      </p>
      <nav class="toc">
        <a href="#glossary">Glossary Table</a>
        <a href="#overview">0. Pipeline Overview</a>
        <a href="#stage-1-3">1. Data, Masking &amp; Split</a>
        <a href="#stage-4-5">2. P2 Prompt &amp; Hybrid RAG (N4)</a>
        <a href="#stage-6-7">3. Teacher Traces &amp; LoRA SFT</a>
        <a href="#stage-8-9">4. Final Test &amp; Reasoning Checks</a>
      </nav>
    </header>

    <!-- ====================================================================== -->
    <!-- BEGINNER GLOSSARY TABLE -->
    <!-- ====================================================================== -->
    <section class="stage" id="glossary">
      <p class="eyebrow">Start Here · Plain-English Reference</p>
      <h2>Glossary: Terms, Abbreviations, Techniques &amp; Where Used</h2>
      <p class="lead">
        Every concept, acronym, metric, and retrieval technique used across the pipeline, with a real example and clickable links to the stage and source files where it lives.
      </p>

      <div class="glossary-controls">
        <input type="search" id="glossary-search" class="glossary-search" placeholder="Filter terms (e.g. BM25, RRF, LoRA, NLI)..." aria-label="Filter glossary terms">
        <div class="cat-filters" id="cat-filters">
          <button type="button" class="cat-btn active" data-cat="all">All</button>
          <button type="button" class="cat-btn" data-cat="Data &amp; Masking">Data &amp; Masking</button>
          <button type="button" class="cat-btn" data-cat="Prompts &amp; Citations">Prompts &amp; Citations</button>
          <button type="button" class="cat-btn" data-cat="Retrieval &amp; RAG">Retrieval &amp; RAG</button>
          <button type="button" class="cat-btn" data-cat="Models &amp; Training">Models &amp; Training</button>
          <button type="button" class="cat-btn" data-cat="Metrics &amp; Verification">Metrics &amp; Verification</button>
        </div>
      </div>

      <div class="glossary-wrap">
        <table class="glossary" id="glossary-table">
          <thead>
            <tr>
              <th>Term / Abbr.</th>
              <th>Category</th>
              <th>Plain-English Explanation</th>
              <th>Concrete Example</th>
              <th>Where Used</th>
            </tr>
          </thead>
          <tbody>
{glossary_rows}
          </tbody>
        </table>
      </div>
    </section>

    <!-- ====================================================================== -->
    <!-- DIAGRAM 0: OVERVIEW -->
    <!-- ====================================================================== -->
    <section class="stage" id="overview">
      <p class="eyebrow">Diagram 0 · End-to-End Map</p>
      <h2>Overview: Eight Stages from Raw Case Reports to Verified 1.7B Model</h2>
      <p class="lead">
        Every stage locks inputs and outputs with SHA-256 manifests. Older LightRAG and Dual-Brain prototypes were moved to {fchip("legacy/")} ({tlink("legacy-dir", "legacy/")}); the active pipeline shares one {tlink("p2-prompt", "P2")} cited prompt format and one set of frozen scorers across {tlink("rag", "RAG")}, {tlink("teacher-traces", "teacher traces")}, {tlink("lora", "LoRA")} training, and final test.
      </p>

      <div class="concept-strip">
        <span class="concept-strip-label">Key Concepts:</span>
        {tlink("multicare", "MultiCaRe")} {tlink("v4-masking", "v4 Masking")} {tlink("article-split", "Article Split")} {tlink("p2-prompt", "P2 Prompt")} {tlink("hybrid-rrf", "Hybrid RRF")} {tlink("teacher-traces", "Teacher Traces")} {tlink("lora", "LoRA")} {tlink("macro-f1", "Macro-F1")} {tlink("legacy-dir", "legacy/")}
      </div>

      {zoom_bar("d0", "Overview: Eight Stages of SLM-v2")}
      <div class="diagram-container" id="wrap-d0">
        <div class="diagram-zoom-stage" id="stage-d0">
          <svg viewBox="0 0 1200 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d0-overview-title d0-overview-desc">
            <title id="d0-overview-title">SLM-v2 End-to-End Pipeline Overview</title>
            <desc id="d0-overview-desc">Eight-stage architecture overview from data labeling, v4 masking, article-locked split, and P2 prompt setup through Hybrid RAG N4, teacher trace distillation, LoRA fine-tuning, and held-out test reasoning verification.</desc>
            <defs>
              <marker id="d0-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
              <marker id="d0-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
              <marker id="d0-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
            </defs>

            <rect width="100%" height="100%" fill="#f5f5f5"/>

            <rect x="24" y="68" width="1152" height="156" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="36" y="72" width="212" height="14" rx="2" fill="#f5f5f5"/>
            <text x="40" y="82" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">DATA PREPARATION &amp; CONTRACT</text>

            <rect x="24" y="264" width="1152" height="156" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="176" y="268" width="236" height="14" rx="2" fill="#f5f5f5"/>
            <text x="180" y="278" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">RAG, DISTILLATION, SFT &amp; CHECKS</text>

            <line x1="272" y1="156" x2="336" y2="156" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d0-arrow)"/>
            <line x1="568" y1="156" x2="632" y2="156" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d0-arrow)"/>
            <line x1="864" y1="156" x2="928" y2="156" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d0-arrow)"/>

            <path d="M 1044,204 V 236 Q 1044,244 1036,244 H 164 Q 156,244 156,252 V 300"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d0-arrow-accent)"/>
            <rect x="548" y="226" width="104" height="12" rx="2" fill="#f5f5f5"/>
            <text x="600" y="235" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">FROZEN P2</text>

            <line x1="272" y1="348" x2="336" y2="348" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d0-arrow-accent)"/>
            <line x1="568" y1="348" x2="632" y2="348" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d0-arrow-accent)"/>
            <line x1="864" y1="348" x2="928" y2="348" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d0-arrow-accent)"/>

            <rect x="40" y="108" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="40" y="108" width="232" height="96" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-detail="d1" data-stage-title="Stages 1 to 3: Data Labeling, v4 Masking &amp; Split"/>
            <rect x="48" y="116" width="48" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="72" y="125" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 1</text>
            <text x="156" y="152" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">1. Data Labeling</text>
            <text x="156" y="170" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">Main_Pipeline/ · checklists</text>
            <text x="156" y="184" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">2,298 -&gt; 1,177 pts (20 dis.)</text>

            <rect x="336" y="108" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="336" y="108" width="232" height="96" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-detail="d1" data-stage-title="Stages 1 to 3: Data Labeling, v4 Masking &amp; Split"/>
            <rect x="344" y="116" width="48" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="368" y="125" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 2</text>
            <text x="452" y="152" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">2. v4 Delete-Only Masking</text>
            <text x="452" y="170" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">rewrite/SYSTEM_PROMPT_v4</text>
            <text x="452" y="184" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">1,088 / 1,177 usable (&gt;=3)</text>

            <rect x="632" y="108" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="632" y="108" width="232" height="96" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-detail="d1" data-stage-title="Stages 1 to 3: Data Labeling, v4 Masking &amp; Split"/>
            <rect x="640" y="116" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="664" y="125" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 3</text>
            <text x="748" y="152" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">3. Article-Locked Split</text>
            <text x="748" y="170" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">rewrite/split_final.csv</text>
            <text x="748" y="184" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">783 train / 150 val / 244 test</text>

            <rect x="928" y="108" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="928" y="108" width="232" height="96" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-detail="d2" data-stage-title="Stages 4 to 5: P2 Prompt &amp; Hybrid RRF RAG (N4)"/>
            <rect x="936" y="116" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="960" y="125" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 4</text>
            <text x="1044" y="152" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">4. P2 Prompt &amp; Metrics</text>
            <text x="1044" y="170" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">prompts/v2/ + rag/score_v2</text>
            <text x="1044" y="184" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">exact [SOURCE-&gt;LINE] quotes</text>

            <rect x="40" y="300" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="40" y="300" width="232" height="96" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-detail="d2" data-stage-title="Stages 4 to 5: P2 Prompt &amp; Hybrid RRF RAG (N4)"/>
            <rect x="48" y="308" width="48" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="72" y="317" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 5</text>
            <text x="156" y="344" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">5. Hybrid RAG (N4)</text>
            <text x="156" y="362" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">exp2/ · BM25 0.25 + Qwen3-Emb</text>
            <text x="156" y="376" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">2 patients + 3 voted cards</text>

            <rect x="336" y="300" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="336" y="300" width="232" height="96" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-detail="d3" data-stage-title="Stages 6 to 7: Teacher Distillation &amp; LoRA SFT"/>
            <rect x="344" y="308" width="48" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="368" y="317" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 6</text>
            <text x="452" y="344" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">6. Teacher Distillation</text>
            <text x="452" y="362" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">teacher/ · Gemini Hydrogen</text>
            <text x="452" y="376" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">694 -&gt; 603 clean traces</text>

            <rect x="632" y="300" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="632" y="300" width="232" height="96" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-detail="d3" data-stage-title="Stages 6 to 7: Teacher Distillation &amp; LoRA SFT"/>
            <rect x="640" y="308" width="48" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="664" y="317" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 7</text>
            <text x="748" y="344" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">7. LoRA Fine-Tuning</text>
            <text x="748" y="362" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">finetune/ · Qwen3-1.7B bf16</text>
            <text x="748" y="376" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">r=16 · lr 2e-4 · epoch 3</text>

            <rect x="928" y="300" width="232" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="928" y="300" width="232" height="96" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-detail="d4" data-stage-title="Stages 8 to 9: Held-Out Test &amp; Reasoning Checks"/>
            <rect x="936" y="308" width="54" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="963" y="317" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">STAGE 8-9</text>
            <text x="1044" y="344" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">8. Test &amp; Faithfulness</text>
            <text x="1044" y="362" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">eval_reasoning/ · 244 test</text>
            <text x="1044" y="376" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">64% Top-1 · 1% fail · 0% kept</text>

            <text x="600" y="464" fill="#2d3142" font-size="14" font-style="italic" font-family="'Instrument Serif', 'Noto Serif', serif" text-anchor="middle">Test split (244 cases) is locked and evaluated once at Stage 8</text>
            <path d="M 796 458 Q 920 448 1044 400" fill="none" stroke="rgba(45,49,66,0.40)" stroke-width="1" stroke-dasharray="4,3"/>
            <circle cx="1044" cy="400" r="2" fill="#2d3142"/>

            <line x1="24" y1="492" x2="1176" y2="492" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <text x="24" y="510" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">LEGEND</text>
            <rect x="24" y="522" width="16" height="12" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="0.9"/>
            <text x="48" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Pipeline Processing Stage</text>
            <rect x="244" y="522" width="16" height="12" rx="2" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="0.9"/>
            <text x="268" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Locked Artifact / Contract</text>
            <rect x="468" y="522" width="16" height="12" rx="2" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1"/>
            <text x="492" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Focal System Contribution</text>
            <line x1="692" y1="528" x2="724" y2="528" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d0-arrow-accent)"/>
            <text x="732" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Active Modeling Path</text>
          </svg>
        </div>
      </div>

      <div class="present-bar" id="present-bar">
        <span class="present-hint">Click any stage box above to inspect its detail diagram in a zoomed popup.</span>
        <div class="present-pills">
          <button type="button" class="present-pill" data-open-detail="d1">1-3. Data &amp; Masking</button>
          <button type="button" class="present-pill" data-open-detail="d2">4-5. P2 &amp; Hybrid RAG</button>
          <button type="button" class="present-pill" data-open-detail="d3">6-7. Teacher &amp; LoRA</button>
          <button type="button" class="present-pill" data-open-detail="d4">8-9. Test &amp; Checks</button>
        </div>
      </div>

      <div class="cards-3">
        <div class="card">
          <h3><span class="dot"></span>Repository Files &amp; Entrypoints</h3>
          <ul>
            <li><strong>Root Guide:</strong> {fchip("README.md")} (SLM-v2 structure &amp; GPU rules).</li>
            <li><strong>Labeling:</strong> {fchip("Main_Pipeline/dataset_runner.py")}, {fchip("Main_Pipeline/llm_check.py")}.</li>
            <li><strong>Masking &amp; Split:</strong> {fchip("rewrite/SYSTEM_PROMPT_v4.txt")}, {fchip("rewrite/split_final.py")}, {fchip("rewrite/build_cases_final.py")}.</li>
            <li><strong>Prompts &amp; RAG:</strong> {fchip("prompts/v2/P2_structured.txt")}, {fchip("rag/build_library.py")}, {fchip("exp2/retrieval.py")}.</li>
            <li><strong>Teacher, SFT &amp; Eval:</strong> {fchip("teacher/build_requests.py")}, {fchip("finetune/train_lora.py")}, {fchip("eval_reasoning/check_faithfulness.py")}.</li>
            <li><strong>Archive:</strong> {fchip("legacy/")} ({tlink("legacy-dir", "LightRAG & Dual-Brain")}).</li>
          </ul>
        </div>
        <div class="card">
          <h3><span class="dot"></span>Key Documentation</h3>
          <ul>
            <li>{fchip("docs/METRICS_FROZEN.md")}: SHA-256 hashes of the 5 frozen scorer scripts.</li>
            <li>{fchip("docs/RAG_EXPERIMENT_PLAN.md")}: Pre-registered ablation rules (&gt;=0.03 gain rule).</li>
            <li>{fchip("docs/EXPERIMENT_RUNBOOK.md")}: All validation tables &amp; stage decisions.</li>
            <li>{fchip("docs/FINETUNING_PLAN.md")} &amp; {fchip("docs/FINETUNING_METRICS.md")}: LoRA config &amp; Q1 to Q4 rubric.</li>
            <li>{fchip("docs/RAG_V1.md")} &amp; {fchip("docs/GIT_GUIDELINES.md")}: Initial BM25 baseline &amp; team rules.</li>
            <li>{fchip("slides/weekly_report.tex")}, {fchip("slides/weekly_report.pdf")}, &amp; {fchip("slides/pipeline_examples/README.md")}: 22-slide deck &amp; traces.</li>
          </ul>
        </div>
        <div class="card">
          <h3><span class="dot dot-accent"></span>Headline Result (244 Test)</h3>
          <div class="metric-row"><span>{tlink("macro-f1", "Top-1 Accuracy")} (Base off &rarr; FT)</span><span class="metric-val">57% &rarr; 64%</span></div>
          <div class="metric-row"><span>{tlink("macro-f1", "Macro-F1")} (20 diseases)</span><span class="metric-val">0.48 &rarr; 0.53</span></div>
          <div class="metric-row"><span>{tlink("macro-f1", "Format Failures")}</span><span class="metric-val">26% &rarr; 1%</span></div>
          <div class="metric-row"><span>{tlink("cite-check", "Real RAG Citations")}</span><span class="metric-val">82% &rarr; 99%</span></div>
          <div class="metric-row"><span>{tlink("nli-check", "NLI Supported Claims")}</span><span class="metric-val">38.4% &rarr; 61.4%</span></div>
          <div class="metric-row"><span>{tlink("corruption-check", "Kept Orig. on Corruption")}</span><span class="metric-val">0.0%</span></div>
        </div>
      </div>
    </section>

    <!-- ====================================================================== -->
    <!-- DIAGRAM 1: DATA, MASKING & SPLIT -->
    <!-- ====================================================================== -->
    <section class="stage" id="stage-1-3">
      <p class="eyebrow">Diagram 1 · Stages 1 to 3 Detail</p>
      <h2>Data Labeling, v4 Delete-Only Masking &amp; Article-Locked Split</h2>
      <p class="lead">
        Raw regex hits over {tlink("multicare", "MultiCaRe")} contain negated mentions (e.g., "malaria was ruled out"), and rewriting text with an LLM risks subtle euphemism leaks. Instead, every {tlink("checklists", "WHO/EU checklist")} label is quote-verified by the {tlink("llm-judge", "LLM Judge")}, every {tlink("vignette", "masked vignette")} is built verbatim via {tlink("v4-masking", "v4 delete-only masking")}, and splits are grouped by <code class="inline">article_id</code> ({tlink("article-split", "article-locked split")}).
      </p>

      <div class="concept-strip">
        <span class="concept-strip-label">Key Concepts:</span>
        {tlink("multicare", "MultiCaRe")} {tlink("umls-doid", "UMLS / DOID")} {tlink("checklists", "WHO/EU Checklists")} {tlink("llm-judge", "LLM Judge")} {tlink("evidence-tiers", "Evidence Tiers")} {tlink("v4-masking", "v4 Masking")} {tlink("vignette", "Masked Vignette")} {tlink("article-split", "Article Split")} {tlink("class-imbalance", "Class Imbalance")}
      </div>

      {zoom_bar("d1", "Stages 1 to 3: Data Labeling, v4 Masking & Split")}
      <div class="diagram-container" id="wrap-d1">
        <div class="diagram-zoom-stage" id="stage-d1">
          <svg viewBox="0 0 1200 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d1-data-title d1-data-desc">
            <title id="d1-data-title">Data Labeling, v4 Masking, and Locked Split Pipeline</title>
            <desc id="d1-data-desc">Detail flow from 2,298 MultiCaRe regex candidates and 26 WHO/EU checklists through LLM Judge verification, 1,177-patient cohort filtering, v4 delete-only sentence masking to 1,088 usable vignettes, and article-grouped train, validation, and test splits.</desc>
            <defs>
              <marker id="d1-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
              <marker id="d1-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
              <marker id="d1-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
            </defs>

            <rect width="100%" height="100%" fill="#f5f5f5"/>

            <rect x="24" y="68" width="460" height="348" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="36" y="72" width="188" height="14" rx="2" fill="#f5f5f5"/>
            <text x="40" y="82" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">MAIN_PIPELINE/ · LABELING</text>

            <rect x="512" y="68" width="664" height="348" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="524" y="72" width="224" height="14" rx="2" fill="#f5f5f5"/>
            <text x="528" y="82" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">REWRITE/ · MASKING &amp; SPLIT</text>

            <path d="M 216,156 H 240 Q 248,156 248,164 V 220 Q 248,228 256,228 H 280"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d1-arrow)"/>
            <path d="M 216,336 H 240 Q 248,336 248,328 V 276 Q 248,268 256,268 H 280"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d1-arrow)"/>
            <path d="M 464,248 H 492 Q 500,248 500,240 V 164 Q 500,156 508,156 H 532"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d1-arrow-accent)"/>
            <line x1="624" y1="204" x2="624" y2="288" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d1-arrow-accent)"/>
            <rect x="632" y="240" width="76" height="12" rx="2" fill="#f5f5f5"/>
            <text x="670" y="249" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">1,177 CASES</text>
            <path d="M 716,340 H 740 Q 748,340 748,332 V 256 Q 748,248 756,248 H 780"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d1-arrow-accent)"/>
            <path d="M 948,228 H 968 Q 976,228 976,220 V 164 Q 976,156 984,156 H 1004"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d1-arrow)"/>
            <path d="M 948,268 H 968 Q 976,268 976,276 V 328 Q 976,336 984,336 H 1004"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d1-arrow)"/>

            <rect x="40" y="112" width="176" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="40" y="112" width="176" height="88" rx="6" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="1" data-node="d1-multicare"/>
            <rect x="48" y="120" width="44" height="12" rx="2" fill="transparent" stroke="rgba(90,101,128,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="70" y="129" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">REGEX</text>
            <text x="128" y="156" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">MultiCaRe Hits</text>
            <text x="128" y="174" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">UMLS word lists</text>
            <text x="128" y="187" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">2,298 candidates</text>

            <rect x="40" y="292" width="176" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="40" y="292" width="176" height="88" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d1-checklists"/>
            <rect x="48" y="300" width="44" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="70" y="309" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">RULES</text>
            <text x="128" y="336" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">WHO/EU Checklists</text>
            <text x="128" y="354" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">checklists_26.md</text>
            <text x="128" y="367" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">26 tropical diseases</text>

            <rect x="280" y="196" width="184" height="104" rx="6" fill="#f5f5f5"/>
            <rect x="280" y="196" width="184" height="104" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d1-judge"/>
            <rect x="288" y="204" width="48" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="312" y="213" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">VERIFY</text>
            <text x="372" y="242" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">LLM Judge + Code</text>
            <text x="372" y="260" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">llm_check.py</text>
            <text x="372" y="274" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">ticks criteria w/ quotes</text>

            <rect x="532" y="112" width="184" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="532" y="112" width="184" height="92" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d1-filter"/>
            <rect x="540" y="120" width="48" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="564" y="129" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">FILTER</text>
            <text x="624" y="154" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Cohort Filter</text>
            <text x="624" y="172" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">human · single · &gt;20/dis</text>
            <text x="624" y="186" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">1,177 pts (1,198 labels)</text>

            <rect x="532" y="288" width="184" height="104" rx="6" fill="#f5f5f5"/>
            <rect x="532" y="288" width="184" height="104" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d1-mask"/>
            <rect x="540" y="296" width="60" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="570" y="305" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">MASK V4</text>
            <text x="624" y="334" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Delete-Only Masker</text>
            <text x="624" y="352" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">L1-L8 · keep/del_part/all</text>
            <text x="624" y="366" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">1,088 usable (rubric &gt;=3)</text>

            <rect x="780" y="200" width="168" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="780" y="200" width="168" height="96" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d1-split"/>
            <rect x="788" y="208" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="812" y="217" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">LOCKED</text>
            <text x="864" y="244" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Article Split</text>
            <text x="864" y="262" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">split_final.csv</text>
            <text x="864" y="276" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">grouped by article_id</text>

            <rect x="1004" y="112" width="156" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="1004" y="112" width="156" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d1-train"/>
            <rect x="1012" y="120" width="44" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="1034" y="129" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">TRAIN</text>
            <text x="1082" y="156" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Train (783)</text>
            <text x="1082" y="174" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">694 usable · 664 art.</text>
            <text x="1082" y="187" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">RAG lib + teacher</text>

            <rect x="1004" y="292" width="156" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="1004" y="292" width="156" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d1-eval"/>
            <rect x="1012" y="300" width="58" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="1041" y="309" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">EVAL SET</text>
            <text x="1082" y="336" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Val 150 / Test 244</text>
            <text x="1082" y="354" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">official/lab proof only</text>
            <text x="1082" y="367" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0 author-stated</text>

            <text x="580" y="458" fill="#bf4520" font-size="14" font-style="italic" font-family="'Instrument Serif', 'Noto Serif', serif" text-anchor="middle">Code copies kept spans verbatim: AI never paraphrases or adds words</text>
            <path d="M 600 440 Q 612 416 624 396" fill="none" stroke="rgba(191,69,32,0.50)" stroke-width="1" stroke-dasharray="4,3"/>
            <circle cx="624" cy="396" r="2" fill="#bf4520"/>

            <line x1="24" y1="492" x2="1176" y2="492" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <text x="24" y="510" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">LEGEND</text>
            <rect x="24" y="522" width="16" height="12" rx="2" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="0.9"/>
            <text x="48" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Raw Input</text>
            <rect x="172" y="522" width="16" height="12" rx="2" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="0.9"/>
            <text x="196" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Rules / Locked Split</text>
            <rect x="376" y="522" width="16" height="12" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="0.9"/>
            <text x="400" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Filter / Split Output</text>
            <rect x="572" y="522" width="16" height="12" rx="2" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1"/>
            <text x="596" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">LLM + Code Gate</text>
          </svg>
        </div>
      </div>

      <div class="node-hint-bar">
        <span>Click any box in the diagram above to inspect its Problem, Purpose, Input/Output, and clickable Code or Prompts.</span>
        <span>1,177 cohort &rarr; 1,088 usable &rarr; 783 / 150 / 244 locked split</span>
      </div>
    </section>

    <!-- ====================================================================== -->
    <!-- DIAGRAM 2: P2 PROMPT & HYBRID RAG N4 -->
    <!-- ====================================================================== -->
    <section class="stage" id="stage-4-5">
      <p class="eyebrow">Diagram 2 · Stages 4 to 5 Detail</p>
      <h2>P2 Citation Format, Offline Store &amp; Hybrid RRF RAG (N4)</h2>
      <p class="lead">
        There is no external vector database: the 783 training patients are pre-indexed once into a {tlink("bm25", "BM25")} IDF table and a NumPy matrix ({tlink("npz-store", "qwen3emb.npz")}). Per query, BM25 and {tlink("qwen-emb", "Qwen3-Embedding-0.6B")} rank all 783 cases in parallel, {tlink("hybrid-rrf", "Hybrid RRF")} fuses their ranks, and Top-20 {tlink("card-voting", "Card Voting")} selects 3 deterministic {tlink("disease-cards", "disease cards")} before {tlink("p2-prompt", "P2")} is assembled.
      </p>

      <div class="concept-strip">
        <span class="concept-strip-label">Key Concepts:</span>
        {tlink("p2-prompt", "P0 / P1 / P2")} {tlink("r-lines", "R-lines")} {tlink("candidates-c", "Candidates C1..C3")} {tlink("source-tags", "Source Tags")} {tlink("line-prefixes", "S# / I# / K#")} {tlink("cite-check", "cite_check.py")} {tlink("rag", "RAG")} {tlink("bm25", "BM25")} {tlink("qwen-emb", "Qwen3-Embedding-0.6B")} {tlink("npz-store", ".npz Store")} {tlink("hybrid-rrf", "Hybrid RRF")} {tlink("retrieval-metrics", "MRR@10 & Hit@k")} {tlink("disease-cards", "Disease Cards")} {tlink("card-voting", "Card Voting")} {tlink("n4-setup", "N4")}
      </div>

      {zoom_bar("d2", "Stages 4 to 5: P2 Prompt & Hybrid RRF RAG (N4)")}
      <div class="diagram-container" id="wrap-d2">
        <div class="diagram-zoom-stage" id="stage-d2">
          <svg viewBox="0 0 1200 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d2-rag-title d2-rag-desc">
            <title id="d2-rag-title">P2 Prompt and Hybrid RRF RAG N4 Architecture</title>
            <desc id="d2-rag-desc">Detailed retrieval architecture showing masked query input, offline 783-patient store, parallel BM25 and Qwen3-Embedding-0.6B rankers, Hybrid RRF fusion, Top-2 patient retrieval, Top-20 card voting, P2 prompt assembly, and frozen metric scoring.</desc>
            <defs>
              <marker id="d2-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
              <marker id="d2-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
              <marker id="d2-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
            </defs>

            <rect width="100%" height="100%" fill="#f5f5f5"/>

            <rect x="252" y="76" width="204" height="340" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="264" y="80" width="144" height="14" rx="2" fill="#f5f5f5"/>
            <text x="268" y="90" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">PARALLEL RANKERS</text>

            <rect x="756" y="76" width="204" height="340" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="768" y="80" width="148" height="14" rx="2" fill="#f5f5f5"/>
            <text x="772" y="90" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">N4 CONTEXT BUILDER</text>

            <path d="M 118,116 V 52 Q 118,44 126,44 H 1078 Q 1086,44 1086,52 V 116"
                  fill="none" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#d2-arrow)"/>
            <rect x="560" y="22" width="84" height="12" rx="2" fill="#f5f5f5"/>
            <text x="602" y="31" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">CASE S#/I#</text>

            <line x1="204" y1="144" x2="268" y2="144" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d2-arrow)"/>
            <path d="M 204,180 H 216 Q 224,180 224,188 V 320 Q 224,328 232,328 H 236 a 8,8 0 0,1 16,0 H 268"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d2-arrow)"/>
            <path d="M 204,344 H 236 Q 244,344 244,336 V 184 Q 244,176 252,176 H 268"
                  fill="none" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#d2-arrow)"/>
            <line x1="204" y1="368" x2="268" y2="368" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#d2-arrow)"/>

            <path d="M 440,160 H 460 Q 468,160 468,168 V 224 Q 468,232 476,232 H 520"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d2-arrow)"/>
            <rect x="474" y="190" width="42" height="12" rx="2" fill="#f5f5f5"/>
            <text x="495" y="199" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">RANK rB</text>

            <path d="M 440,344 H 460 Q 468,344 468,336 V 280 Q 468,272 476,272 H 520"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d2-arrow-accent)"/>
            <rect x="474" y="302" width="42" height="12" rx="2" fill="#f5f5f5"/>
            <text x="495" y="311" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">RANK rE</text>

            <path d="M 692,232 H 708 Q 716,232 716,224 V 168 Q 716,160 724,160 H 772"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d2-arrow)"/>
            <rect x="722" y="190" width="32" height="12" rx="2" fill="#f5f5f5"/>
            <text x="738" y="199" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">TOP 2</text>

            <path d="M 692,272 H 708 Q 716,272 716,280 V 336 Q 716,344 724,344 H 772"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d2-arrow-accent)"/>
            <rect x="722" y="302" width="32" height="12" rx="2" fill="#f5f5f5"/>
            <text x="738" y="311" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">TOP20</text>

            <line x1="944" y1="160" x2="1004" y2="160" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d2-arrow)"/>
            <path d="M 944,344 H 968 Q 976,344 976,336 V 192 Q 976,184 984,184 H 1004"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d2-arrow-accent)"/>
            <line x1="1086" y1="204" x2="1086" y2="296" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d2-arrow-accent)"/>
            <rect x="1094" y="244" width="60" height="12" rx="2" fill="#f5f5f5"/>
            <text x="1124" y="253" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">P2 REPLY</text>

            <rect x="32" y="116" width="172" height="84" rx="6" fill="#f5f5f5"/>
            <rect x="32" y="116" width="172" height="84" rx="6" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="1" data-node="d2-query"/>
            <rect x="40" y="124" width="44" height="12" rx="2" fill="transparent" stroke="rgba(90,101,128,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="62" y="133" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">QUERY</text>
            <text x="118" y="158" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Masked Case</text>
            <text x="118" y="176" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">vignette + captions</text>
            <text x="118" y="189" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">1 query per run</text>

            <rect x="32" y="300" width="172" height="84" rx="6" fill="#f5f5f5"/>
            <rect x="32" y="300" width="172" height="84" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d2-library"/>
            <rect x="40" y="308" width="54" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="67" y="317" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">OFFLINE</text>
            <text x="118" y="342" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Train Library (783)</text>
            <text x="118" y="360" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">index + qwen3emb.npz</text>
            <text x="118" y="373" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">block: gold+S#/I#/K#</text>

            <rect x="268" y="112" width="172" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="268" y="112" width="172" height="92" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d2-bm25"/>
            <rect x="276" y="120" width="46" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="299" y="129" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">LEXICAL</text>
            <text x="354" y="154" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">BM25 Ranker</text>
            <text x="354" y="172" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">k1=1.2 · b=0.75 (CPU)</text>
            <text x="354" y="186" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">IDF rare words -&gt; rB</text>

            <rect x="268" y="296" width="172" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="268" y="296" width="172" height="92" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d2-emb"/>
            <rect x="276" y="304" width="38" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="295" y="313" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">DENSE</text>
            <text x="354" y="338" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Qwen3-Emb-0.6B</text>
            <text x="354" y="356" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">lib @ q (cosine sim)</text>
            <text x="354" y="370" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">semantic rank -&gt; rE</text>

            <rect x="520" y="200" width="172" height="100" rx="6" fill="#f5f5f5"/>
            <rect x="520" y="200" width="172" height="100" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d2-rrf"/>
            <rect x="528" y="208" width="42" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="549" y="217" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">FUSION</text>
            <text x="606" y="244" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Hybrid RRF</text>
            <text x="606" y="262" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0.25/(60+rB)+0.75/(60+rE)</text>
            <text x="606" y="276" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">Train MRR@10 = 0.63</text>

            <rect x="772" y="112" width="172" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="772" y="112" width="172" height="92" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d2-top2"/>
            <rect x="780" y="120" width="52" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="806" y="129" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">RANK 1-2</text>
            <text x="858" y="154" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Past Patients [T1, T2]</text>
            <text x="858" y="172" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">full S# + I# + K# block</text>
            <text x="858" y="186" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">own article excluded</text>

            <rect x="772" y="296" width="172" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="772" y="296" width="172" height="92" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d2-vote"/>
            <rect x="780" y="304" width="58" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="809" y="313" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">RANK 1-20</text>
            <text x="858" y="338" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Card Vote [G1..G3]</text>
            <text x="858" y="356" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">sum(1/rank) -&gt; 3 cards</text>
            <text x="858" y="370" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">83% card recall (vs 57%)</text>

            <rect x="1004" y="116" width="164" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="1004" y="116" width="164" height="88" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d2-prompt"/>
            <rect x="1012" y="124" width="44" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="1034" y="133" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">PROMPT</text>
            <text x="1086" y="158" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">P2 Prompt (N4)</text>
            <text x="1086" y="176" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">T1..2 + G1..3 + Case</text>
            <text x="1086" y="189" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">R1..10 · C1..3 · Final</text>

            <rect x="1004" y="296" width="164" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="1004" y="296" width="164" height="96" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d2-scorers"/>
            <rect x="1012" y="304" width="48" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="1036" y="313" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">FROZEN</text>
            <text x="1086" y="340" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Frozen Scorers</text>
            <text x="1086" y="358" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">score_v2 + cite_check</text>
            <text x="1086" y="372" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">Val 1.7B: 0.27 -&gt; 0.50 F1</text>

            <text x="580" y="458" fill="#2d3142" font-size="14" font-style="italic" font-family="'Instrument Serif', 'Noto Serif', serif" text-anchor="middle">No Vector DB needed: 783 vectors multiply in &lt;1 ms via NumPy lib @ q</text>
            <path d="M 436 452 Q 390 426 354 392" fill="none" stroke="rgba(45,49,66,0.40)" stroke-width="1" stroke-dasharray="4,3"/>
            <circle cx="354" cy="392" r="2" fill="#2d3142"/>

            <line x1="24" y1="492" x2="1176" y2="492" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <text x="24" y="510" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">LEGEND</text>
            <rect x="24" y="522" width="16" height="12" rx="2" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="0.9"/>
            <text x="48" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Per-Query Input</text>
            <rect x="184" y="522" width="16" height="12" rx="2" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="0.9"/>
            <text x="208" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Offline Store / P2</text>
            <rect x="364" y="522" width="16" height="12" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="0.9"/>
            <text x="388" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Ranker / Selector</text>
            <rect x="544" y="522" width="16" height="12" rx="2" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1"/>
            <text x="568" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Focal Fusion / Scorer</text>
            <line x1="744" y1="528" x2="776" y2="528" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#d2-arrow)"/>
            <text x="784" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Pre-Indexed / Passive</text>
          </svg>
        </div>
      </div>

      <div class="node-hint-bar">
        <span>Click any box in the diagram above to inspect its Problem, Purpose, Input/Output, and clickable Code or Prompts.</span>
        <span>Stage decisions pinned in {fchip("exp2/SETUP.sha256.json")}</span>
      </div>

      <div class="cards" style="grid-template-columns: 1fr;">
        <div class="card">
          <h3><span class="dot dot-accent"></span>Validation Ablation Decisions (150 Cases)</h3>
          <div class="metric-row"><span>No RAG (mean 1.7B)</span><span class="metric-val">0.27 F1</span></div>
          <div class="metric-row"><span>Random patients (floor)</span><span class="metric-val">0.22 F1</span></div>
          <div class="metric-row"><span>{tlink("bm25", "BM25")}, 2 patients (B1)</span><span class="metric-val">0.41 F1</span></div>
          <div class="metric-row"><span>3 {tlink("card-voting", "voted cards")} only (N2)</span><span class="metric-val">0.39 F1</span></div>
          <div class="metric-row"><span>{tlink("n4-setup", "Final N4")}: 2 patients + 3 voted cards</span><span class="metric-val">0.50 F1</span></div>
          <div class="metric-row"><span>Oracle true-disease ceiling (L2)</span><span class="metric-val">0.75 F1</span></div>
        </div>
      </div>
    </section>

    <!-- ====================================================================== -->
    <!-- DIAGRAM 3: TEACHER & LORA FINE-TUNING -->
    <!-- ====================================================================== -->
    <section class="stage" id="stage-6-7">
      <p class="eyebrow">Diagram 3 · Stages 6 to 7 Detail</p>
      <h2>Teacher Trace Distillation &amp; LoRA Fine-Tuning of Qwen3-1.7B</h2>
      <p class="lead">
        Base <code class="inline">Qwen3-1.7B</code> with {tlink("n4-setup", "N4")} RAG still suffered 26 to 29% {tlink("macro-f1", "format failures")} and hallucinated 17 to 25% of RAG citations. We distilled 603 verified {tlink("teacher-traces", "teacher traces")} from Gemini Hydrogen High (solving masked training cases blind) into a {tlink("thinking-mode", "thinking-off")} bf16 {tlink("lora", "LoRA")} adapter via {tlink("sft", "SFT")}.
      </p>

      <div class="concept-strip">
        <span class="concept-strip-label">Key Concepts:</span>
        {tlink("teacher-traces", "Teacher Traces")} {tlink("sft", "SFT")} {tlink("lora", "LoRA (bf16)")} {tlink("thinking-mode", "Thinking On vs. Off")} {tlink("wrong-ctx", "Followed Wrong Context")} {tlink("cite-check", "Real Citations")}
      </div>

      {zoom_bar("d3", "Stages 6 to 7: Teacher Distillation & LoRA SFT")}
      <div class="diagram-container" id="wrap-d3">
        <div class="diagram-zoom-stage" id="stage-d3">
          <svg viewBox="0 0 1200 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d3-ft-title d3-ft-desc">
            <title id="d3-ft-title">Teacher Distillation and LoRA Fine-Tuning Pipeline</title>
            <desc id="d3-ft-desc">Workflow showing 694 usable training cases with N4 context and P2 teacher prompt passed to Gemini Hydrogen High, filtered to 603 clean traces, stripped back to student P2 format by build_sft.py, fine-tuned with bf16 LoRA on Qwen3-1.7B, merged at epoch 3, and checked on validation.</desc>
            <defs>
              <marker id="d3-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
              <marker id="d3-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
              <marker id="d3-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
            </defs>

            <rect width="100%" height="100%" fill="#f5f5f5"/>

            <rect x="24" y="68" width="460" height="348" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="36" y="72" width="184" height="14" rx="2" fill="#f5f5f5"/>
            <text x="40" y="82" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">TEACHER/ · DISTILLATION</text>

            <rect x="512" y="68" width="664" height="348" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="524" y="72" width="212" height="14" rx="2" fill="#f5f5f5"/>
            <text x="528" y="82" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">FINETUNE/ · LORA SFT (BF16)</text>

            <path d="M 220,156 H 244 Q 252,156 252,164 V 224 Q 252,232 260,232 H 284"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d3-arrow)"/>
            <path d="M 220,340 H 244 Q 252,340 252,332 V 276 Q 252,268 260,268 H 284"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d3-arrow)"/>
            <path d="M 468,250 H 492 Q 500,250 500,242 V 164 Q 500,156 508,156 H 532"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d3-arrow-accent)"/>
            <line x1="624" y1="200" x2="624" y2="296" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d3-arrow-accent)"/>
            <rect x="632" y="242" width="76" height="12" rx="2" fill="#f5f5f5"/>
            <text x="670" y="251" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">603 TRACES</text>
            <path d="M 716,340 H 740 Q 748,340 748,332 V 258 Q 748,250 756,250 H 780"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d3-arrow-accent)"/>
            <path d="M 964,250 H 980 Q 988,250 988,242 V 164 Q 988,156 996,156 H 1012"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d3-arrow-accent)"/>
            <line x1="1088" y1="200" x2="1088" y2="296" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d3-arrow-accent)"/>

            <rect x="36" y="112" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="36" y="112" width="184" height="88" rx="6" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="1" data-node="d3-input"/>
            <rect x="44" y="120" width="44" height="12" rx="2" fill="transparent" stroke="rgba(90,101,128,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="66" y="129" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">INPUT</text>
            <text x="128" y="156" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">694 Train + N4</text>
            <text x="128" y="174" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">masked + leave-1-art-out</text>
            <text x="128" y="187" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">no gold label · no web</text>

            <rect x="36" y="296" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="36" y="296" width="184" height="88" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d3-tprompt"/>
            <rect x="44" y="304" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="68" y="313" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">PROMPT</text>
            <text x="128" y="340" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">P2 Teacher Prompt</text>
            <text x="128" y="358" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">P2 + 5 TEACHER lines</text>
            <text x="128" y="371" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">keep negations · diff C1-C3</text>

            <rect x="284" y="200" width="184" height="100" rx="6" fill="#f5f5f5"/>
            <rect x="284" y="200" width="184" height="100" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d3-teacher"/>
            <rect x="292" y="208" width="54" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="319" y="217" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">TEACHER</text>
            <text x="376" y="244" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Gemini Hydrogen High</text>
            <text x="376" y="262" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0.84 F1 · 87% Top-1</text>
            <text x="376" y="276" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0% fail · 100% real cit.</text>

            <rect x="532" y="112" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="532" y="112" width="184" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d3-filter"/>
            <rect x="540" y="120" width="48" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="564" y="129" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">FILTER</text>
            <text x="624" y="154" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Trace Filtering</text>
            <text x="624" y="172" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">-90 wrong · -1 batch leak</text>
            <text x="624" y="185" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">694 -&gt; 603 clean traces</text>

            <rect x="532" y="296" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="532" y="296" width="184" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d3-sftdata"/>
            <rect x="540" y="304" width="52" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="566" y="313" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">DATASET</text>
            <text x="624" y="338" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">build_sft.py</text>
            <text x="624" y="356" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">strip 5 lines -&gt; plain P2</text>
            <text x="624" y="369" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">no trunc · loss reply only</text>

            <rect x="780" y="200" width="184" height="100" rx="6" fill="#f5f5f5"/>
            <rect x="780" y="200" width="184" height="100" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d3-lora"/>
            <rect x="788" y="208" width="44" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="810" y="217" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">LORA</text>
            <text x="872" y="244" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">LoRA SFT Qwen3-1.7B</text>
            <text x="872" y="262" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">bf16 · r=16 · lr 2e-4</text>
            <text x="872" y="276" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">thinking off · 3 ep (114 st)</text>

            <rect x="1012" y="112" width="152" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="1012" y="112" width="152" height="88" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d3-merge"/>
            <rect x="1020" y="120" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="1044" y="129" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">MERGE</text>
            <text x="1088" y="156" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Merge Epoch 3</text>
            <text x="1088" y="174" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">finetune/merge.py</text>
            <text x="1088" y="187" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">tag: ft2e3</text>

            <rect x="1012" y="296" width="152" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="1012" y="296" width="152" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d3-val"/>
            <rect x="1020" y="304" width="42" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="1041" y="313" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">VAL</text>
            <text x="1088" y="338" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Val Check (150)</text>
            <text x="1088" y="356" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">fail 29% -&gt; 2%</text>
            <text x="1088" y="369" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">99% real · 33% shorter</text>

            <text x="720" y="458" fill="#bf4520" font-size="14" font-style="italic" font-family="'Instrument Serif', 'Noto Serif', serif" text-anchor="middle">No QLoRA &amp; no truncation (max 10,240 tok): keeps Final diagnosis intact</text>
            <path d="M 820 440 Q 852 372 872 304" fill="none" stroke="rgba(191,69,32,0.50)" stroke-width="1" stroke-dasharray="4,3"/>
            <circle cx="872" cy="304" r="2" fill="#bf4520"/>

            <line x1="24" y1="492" x2="1176" y2="492" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <text x="24" y="510" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">LEGEND</text>
            <rect x="24" y="522" width="16" height="12" rx="2" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="0.9"/>
            <text x="48" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Training Input</text>
            <rect x="184" y="522" width="16" height="12" rx="2" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="0.9"/>
            <text x="208" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Prompt / Checkpoint</text>
            <rect x="372" y="522" width="16" height="12" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="0.9"/>
            <text x="396" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Filter / SFT Builder / Eval</text>
            <rect x="596" y="522" width="16" height="12" rx="2" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1"/>
            <text x="620" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Teacher / LoRA Training</text>
          </svg>
        </div>
      </div>

      <div class="node-hint-bar">
        <span>Click any box in the diagram above to inspect its Problem, Purpose, Input/Output, and clickable Code or Prompts.</span>
        <span>LoRA config: r=16, alpha=32, lr=2e-4, 3 epochs (114 steps)</span>
      </div>

      <div class="cards" style="grid-template-columns: 1fr;">
        <div class="card">
          <h3><span class="dot dot-accent"></span>Validation Gains (150 Cases, Final N4)</h3>
          <div class="metric-row"><span>{tlink("macro-f1", "Format Failures")} (Base off &rarr; FT)</span><span class="metric-val">29% &rarr; 2%</span></div>
          <div class="metric-row"><span>{tlink("cite-check", "Real RAG Citations")}</span><span class="metric-val">83% &rarr; 99%</span></div>
          <div class="metric-row"><span>{tlink("wrong-ctx", "Wrong-Context Copying")}</span><span class="metric-val">35/60 &rarr; 26/60</span></div>
          <div class="metric-row"><span>{tlink("macro-f1", "Top-1 / Top-3 Accuracy")}</span><span class="metric-val">54/75% &rarr; 57/79%</span></div>
          <div class="metric-row"><span>Median Reply Length</span><span class="metric-val">1,382 &rarr; 927 tok</span></div>
        </div>
      </div>
    </section>

    <!-- ====================================================================== -->
    <!-- DIAGRAM 4: FINAL TEST & REASONING VERIFICATION -->
    <!-- ====================================================================== -->
    <section class="stage" id="stage-8-9">
      <p class="eyebrow">Diagram 4 · Stages 8 to 9 Detail</p>
      <h2>Held-Out Test (244 Cases) &amp; Causal Reasoning Verification</h2>
      <p class="lead">
        99% {tlink("cite-check", "real citations")} proves the model quotes real text, not that its claims follow logically or drive the final answer. On the 244 held-out test cases, {tlink("nli-check", "Claim-to-Quote NLI")}, {tlink("truncation-check", "Early Answering / Truncation")}, and {tlink("corruption-check", "Step Corruption")} prove both step-level entailment and causal faithfulness.
      </p>

      <div class="concept-strip">
        <span class="concept-strip-label">Key Concepts:</span>
        {tlink("macro-f1", "Macro-F1 & Top-k")} {tlink("mcnemar", "Exact McNemar Test")} {tlink("wrong-ctx", "Followed Wrong Context")} {tlink("nli-check", "Check 1: NLI")} {tlink("truncation-check", "Check 2A: Truncation")} {tlink("corruption-check", "Check 2B: Step Corruption")}
      </div>

      {zoom_bar("d4", "Stages 8 to 9: Held-Out Test & Reasoning Verification")}
      <div class="diagram-container" id="wrap-d4">
        <div class="diagram-zoom-stage" id="stage-d4">
          <svg viewBox="0 0 1200 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="d4-eval-title d4-eval-desc">
            <title id="d4-eval-title">Held-Out Test and Reasoning Faithfulness Verification</title>
            <desc id="d4-eval-desc">Evaluation flow running the merged fine-tuned Qwen3-1.7B model once on 244 held-out test cases with N4 RAG, then verifying reasoning via DeBERTa-v3 NLI entailment, early-answering truncation, and step corruption before compiling the 22-slide report.</desc>
            <defs>
              <marker id="d4-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
              <marker id="d4-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
              <marker id="d4-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
            </defs>

            <rect width="100%" height="100%" fill="#f5f5f5"/>

            <rect x="572" y="56" width="316" height="384" rx="8" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <rect x="584" y="60" width="248" height="14" rx="2" fill="#f5f5f5"/>
            <text x="588" y="70" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="500" letter-spacing="0.14em">EVAL_REASONING/ · FAITHFULNESS</text>

            <path d="M 220,156 H 252 Q 260,156 260,164 V 224 Q 260,232 268,232 H 296"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d4-arrow)"/>
            <path d="M 220,340 H 252 Q 260,340 260,332 V 276 Q 260,268 268,268 H 296"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d4-arrow-accent)"/>

            <path d="M 504,224 H 528 Q 536,224 536,216 V 140 Q 536,132 544,132 H 592"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d4-arrow)"/>
            <line x1="504" y1="252" x2="592" y2="252" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d4-arrow)"/>
            <path d="M 504,280 H 528 Q 536,280 536,288 V 364 Q 536,372 544,372 H 592"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d4-arrow-accent)"/>

            <path d="M 868,132 H 916 Q 924,132 924,140 V 216 Q 924,224 932,224 H 964"
                  fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d4-arrow)"/>
            <line x1="868" y1="252" x2="964" y2="252" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#d4-arrow)"/>
            <path d="M 868,372 H 916 Q 924,372 924,364 V 288 Q 924,280 932,280 H 964"
                  fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#d4-arrow-accent)"/>

            <rect x="36" y="112" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="36" y="112" width="184" height="88" rx="6" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="1" data-node="d4-testin"/>
            <rect x="44" y="120" width="44" height="12" rx="2" fill="transparent" stroke="rgba(90,101,128,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="66" y="129" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">TEST</text>
            <text x="128" y="156" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">244 Held-Out + N4</text>
            <text x="128" y="174" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">finetune/build_test.py</text>
            <text x="128" y="187" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">locked · run once</text>

            <rect x="36" y="296" width="184" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="36" y="296" width="184" height="88" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d4-model"/>
            <rect x="44" y="304" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="68" y="313" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">MODEL</text>
            <text x="128" y="340" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Merged Qwen3 (FT)</text>
            <text x="128" y="358" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">ft2e3 · thinking off</text>
            <text x="128" y="371" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">vs. Base off &amp; Base on</text>

            <rect x="296" y="200" width="208" height="104" rx="6" fill="#f5f5f5"/>
            <rect x="296" y="200" width="208" height="104" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d4-run"/>
            <rect x="304" y="208" width="60" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="334" y="217" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">FINAL RUN</text>
            <text x="400" y="244" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Final Test (244)</text>
            <text x="400" y="262" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">64% Top-1 (p=0.02) · 0.53 F1</text>
            <text x="400" y="276" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">1% fail · 99% real · 936 tok</text>

            <rect x="592" y="88" width="276" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="592" y="88" width="276" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d4-nli"/>
            <rect x="600" y="96" width="52" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="626" y="105" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">CHECK 1</text>
            <text x="730" y="130" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Claim-to-Quote Entailment (NLI)</text>
            <text x="730" y="148" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">DeBERTa-v3 · 38.4% -&gt; 61.4% sup.</text>
            <text x="730" y="161" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">RAG contradictions: 22.5% -&gt; 4.7%</text>

            <rect x="592" y="208" width="276" height="88" rx="6" fill="#f5f5f5"/>
            <rect x="592" y="208" width="276" height="88" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1" data-node="d4-trunc"/>
            <rect x="600" y="216" width="56" height="12" rx="2" fill="transparent" stroke="rgba(45,49,66,0.35)" stroke-width="0.8" pointer-events="none"/>
            <text x="628" y="225" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">CHECK 2A</text>
            <text x="730" y="250" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Early Answering / Truncation</text>
            <text x="730" y="268" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0% / 50% / 100% / Full prefill</text>
            <text x="730" y="281" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">3.7% / 7.0% / 27.5% / 63.5% Top-1</text>

            <rect x="592" y="328" width="276" height="92" rx="6" fill="#f5f5f5"/>
            <rect x="592" y="328" width="276" height="92" rx="6" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1.2" data-node="d4-corrupt"/>
            <rect x="600" y="336" width="56" height="12" rx="2" fill="transparent" stroke="rgba(191,69,32,0.45)" stroke-width="0.8" pointer-events="none"/>
            <text x="628" y="345" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">CHECK 2B</text>
            <text x="730" y="370" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Step Corruption (n=155)</text>
            <text x="730" y="388" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">94.2% flip · 71.6% follow donor</text>
            <text x="730" y="402" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">0.0% kept original (causally faithful)</text>

            <rect x="964" y="204" width="200" height="96" rx="6" fill="#f5f5f5"/>
            <rect x="964" y="204" width="200" height="96" rx="6" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="1" data-node="d4-result"/>
            <rect x="972" y="212" width="48" height="12" rx="2" fill="transparent" stroke="rgba(79,93,117,0.40)" stroke-width="0.8" pointer-events="none"/>
            <text x="996" y="221" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.08em" pointer-events="none">RESULT</text>
            <text x="1064" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle" pointer-events="none">Verified Test Result</text>
            <text x="1064" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">64% Top-1 · 0.53 F1 · 99% real</text>
            <text x="1064" y="280" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" pointer-events="none">61.4% NLI · 0.0% kept on corrupt</text>

            <text x="412" y="464" fill="#bf4520" font-size="14" font-style="italic" font-family="'Instrument Serif', 'Noto Serif', serif" text-anchor="middle">When R1..Rn are swapped for another disease, FT never clings to the old answer</text>
            <path d="M 608 456 Q 668 448 724 424" fill="none" stroke="rgba(191,69,32,0.50)" stroke-width="1" stroke-dasharray="4,3"/>
            <circle cx="724" cy="424" r="2" fill="#bf4520"/>

            <line x1="24" y1="492" x2="1176" y2="492" stroke="rgba(45,49,66,0.10)" stroke-width="0.8"/>
            <text x="24" y="510" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">LEGEND</text>
            <rect x="24" y="522" width="16" height="12" rx="2" fill="rgba(79,93,117,0.10)" stroke="#5a6580" stroke-width="0.9"/>
            <text x="48" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Locked Test Input</text>
            <rect x="192" y="522" width="16" height="12" rx="2" fill="rgba(45,49,66,0.05)" stroke="#4f5d75" stroke-width="0.9"/>
            <text x="216" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Model / Final Result</text>
            <rect x="364" y="522" width="16" height="12" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="0.9"/>
            <text x="388" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Verification Check</text>
            <rect x="548" y="522" width="16" height="12" rx="2" fill="rgba(191,69,32,0.08)" stroke="#bf4520" stroke-width="1"/>
            <text x="572" y="531" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif">Focal Test / Causal Proof</text>
          </svg>
        </div>
      </div>

      <div class="node-hint-bar">
        <span>Click any box in the diagram above to inspect its Problem, Purpose, Input/Output, and clickable Code or Results.</span>
        <span>Single held-out test run across 244 cases (Base off, Base on, Fine-tuned)</span>
      </div>

      <div class="cards" style="grid-template-columns: 1fr;">
        <div class="card">
          <h3><span class="dot dot-accent"></span>Final Test Comparison (244 Cases)</h3>
          <div class="metric-row"><span>Base off &rarr; Fine-tuned Top-1 ({tlink("mcnemar", "McNemar")})</span><span class="metric-val">57% &rarr; 64% (p=0.02)</span></div>
          <div class="metric-row"><span>{tlink("thinking-mode", "Base on")} &rarr; Fine-tuned Top-1</span><span class="metric-val">59% &rarr; 64% (40% shorter)</span></div>
          <div class="metric-row"><span>Format Failures (Base on vs FT)</span><span class="metric-val">36% vs 1%</span></div>
          <div class="metric-row"><span>{tlink("wrong-ctx", "Wrong-Context Copying")} (Base off &rarr; FT)</span><span class="metric-val">51/103 &rarr; 37/103</span></div>
          <div class="metric-row"><span>{tlink("corruption-check", "Step Corruption")}: Flipped / Donor</span><span class="metric-val">94.2% / 71.6%</span></div>
        </div>
      </div>
    </section>

    <footer>
      <span>SLM-v2 Pipeline Atlas · Generated from branch origin/exp/rag-v2</span>
      <span>Default Editorial Skin · Interactive Code/Prompt/SVG Zoom Viewer</span>
    </footer>
  </div>

  <!-- Floating Return Pill after jumping to Glossary -->
  <button type="button" id="return-pill">Return to previous section</button>

  <!-- Unified Popup Modal (Files, Prompts, Code, Diagrams) -->
  <div class="modal-backdrop" id="viewer-modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
    <div class="modal-dialog">
      <div class="modal-head">
        <div class="modal-title-wrap">
          <div class="modal-title" id="modal-title">File Viewer</div>
          <div class="modal-meta" id="modal-meta"></div>
        </div>
        <div class="modal-controls">
          <input type="search" id="modal-search" class="modal-search" placeholder="Find in file...">
          <button type="button" class="m-btn" id="m-back" style="display:none;">&lt; Back</button>
          <button type="button" class="m-btn" id="m-prev" style="display:none;">&lt; Prev Stage</button>
          <button type="button" class="m-btn" id="m-next" style="display:none;">Next Stage &gt;</button>
          <button type="button" class="m-btn" id="m-zoom-out" title="Zoom out (-)">- Zoom Out</button>
          <span class="z-pct" id="m-zoom-pct">100%</span>
          <button type="button" class="m-btn" id="m-zoom-in" title="Zoom in (+)">+ Zoom In</button>
          <button type="button" class="m-btn" id="m-zoom-reset">Fit / Reset</button>
          <button type="button" class="m-btn" id="m-copy">Copy</button>
          <button type="button" class="m-btn close-btn" id="m-close">Close (Esc)</button>
        </div>
      </div>
      <div class="modal-body" id="modal-body"></div>
      <div class="modal-caption" id="modal-caption">
        <span id="modal-caption-text"></span>
        <span class="modal-caption-hint" id="modal-caption-hint">Drag to pan · Scroll / +/- to zoom · Esc to close</span>
      </div>
    </div>
  </div>

  <script type="application/json" id="repo-files-data">__FILES_JSON__</script>
  <script type="application/json" id="node-info-data">__NODES_JSON__</script>
  <script>__JS_CODE__</script>
</body>
</html>
"""

    js_code = r"""
    (function () {
      const FILES = JSON.parse(document.getElementById("repo-files-data").textContent);
      const NODES = JSON.parse(document.getElementById("node-info-data").textContent);

      // ------------------------------------------------------------------
      // 0. Mode Switcher (Presenting default vs. Understanding)
      // ------------------------------------------------------------------
      let currentMode = "presenting";
      const btnUnd = document.getElementById("btn-mode-understanding");
      const btnPres = document.getElementById("btn-mode-presenting");

      function setMode(mode) {
        currentMode = mode;
        const isPres = mode === "presenting";
        document.body.classList.toggle("presenting-mode", isPres);
        btnUnd.classList.toggle("active", !isPres);
        btnPres.classList.toggle("active", isPres);
        btnUnd.setAttribute("aria-selected", String(!isPres));
        btnPres.setAttribute("aria-selected", String(isPres));
        if (isPres) {
          document.getElementById("return-pill").style.display = "none";
          window.scrollTo({ top: 0, behavior: "smooth" });
        }
      }

      btnUnd.addEventListener("click", () => setMode("understanding"));
      btnPres.addEventListener("click", () => setMode("presenting"));

      const STAGE_ORDER = ["d1", "d2", "d3", "d4"];
      const STAGE_INFO = {
        d1: {
          title: "Stages 1 to 3: Data Labeling, v4 Delete-Only Masking & Locked Split",
          section: "stage-1-3",
          summary: "2,298 regex hits -> quote-verified checklist labels (1,177 pts) -> verbatim delete-only masking (1,088 usable) -> article-locked 783/150/244 split."
        },
        d2: {
          title: "Stages 4 to 5: P2 Citation Contract & Hybrid RRF RAG (N4)",
          section: "stage-4-5",
          summary: "783 train cases pre-indexed in BM25 + qwen3emb.npz -> per-query Hybrid RRF (0.25/0.75) -> Top-2 patients [T1,T2] + Top-20 Card Vote [G1..G3] -> P2 prompt."
        },
        d3: {
          title: "Stages 6 to 7: Teacher Distillation & LoRA SFT on Qwen3-1.7B",
          section: "stage-6-7",
          summary: "Gemini Hydrogen High solves 694 train cases blind -> 603 verified traces -> bf16 LoRA (r=16, lr=2e-4, epoch 3) cuts val format failures from 29% to 2%."
        },
        d4: {
          title: "Stages 8 to 9: Held-Out Test (244) & Causal Reasoning Verification",
          section: "stage-8-9",
          summary: "Test Top-1 jumps 57% -> 64% (p=0.02), 99% real citations, 61.4% NLI-supported steps, and 0.0% kept original disease when reasoning steps are corrupted."
        }
      };

      function openStageDetail(detailId, opts) {
        opts = opts || {};
        if (!opts.keepStack) navStack = [];
        const info = STAGE_INFO[detailId];
        const stageEl = document.getElementById("stage-" + detailId);
        if (!info || !stageEl) return;
        openSvgModal(stageEl.innerHTML, info.title, { detailId, caption: info.summary });
      }

      // Click handlers on Overview (d0) stage boxes, Detail (d1..d4) nodes, and Presenting pills
      document.addEventListener("click", (e) => {
        const box = e.target.closest("svg rect[data-detail]");
        if (box) {
          const did = box.dataset.detail;
          if (currentMode === "presenting") {
            openStageDetail(did);
          } else {
            const sec = STAGE_INFO[did] && document.getElementById(STAGE_INFO[did].section);
            if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
          }
          return;
        }
        const nodeBox = e.target.closest("svg rect[data-node]");
        if (nodeBox) {
          const inModal = !!mBody.contains(nodeBox);
          if (inModal && dragDist >= 5) { dragDist = 0; return; }
          const nid = nodeBox.dataset.node;
          if (inModal && currentDetailId) {
            navStack.push({ type: "svg", detailId: currentDetailId, label: "< Back to Diagram" });
          } else if (!inModal) {
            navStack = [];
          }
          openNodeModal(nid);
          return;
        }
        const pill = e.target.closest("[data-open-detail]");
        if (pill) {
          openStageDetail(pill.dataset.openDetail);
        }
      });

      // ------------------------------------------------------------------
      // 1. Glossary Search & Category Filter + Jump Back Pill
      // ------------------------------------------------------------------
      const searchInput = document.getElementById("glossary-search");
      const catBtns = Array.from(document.querySelectorAll("#cat-filters .cat-btn"));
      const gRows = Array.from(document.querySelectorAll("#glossary-table tbody tr"));
      let activeCat = "all";

      function filterGlossary() {
        const q = (searchInput.value || "").trim().toLowerCase();
        for (const tr of gRows) {
          const catOk = activeCat === "all" || tr.dataset.cat === activeCat;
          const txtOk = !q || (tr.dataset.search || "").includes(q);
          tr.style.display = (catOk && txtOk) ? "" : "none";
        }
      }

      searchInput.addEventListener("input", filterGlossary);
      for (const b of catBtns) {
        b.addEventListener("click", () => {
          for (const x of catBtns) x.classList.remove("active");
          b.classList.add("active");
          activeCat = b.dataset.cat;
          filterGlossary();
        });
      }

      const returnPill = document.getElementById("return-pill");
      let lastScrollY = null;

      document.addEventListener("click", (e) => {
        const a = e.target.closest("a.term-link");
        if (!a) return;
        const targetId = (a.getAttribute("href") || "").slice(1);
        const row = document.getElementById(targetId);
        if (!row) return;
        e.preventDefault();
        lastScrollY = window.scrollY;
        if (row.style.display === "none") {
          searchInput.value = "";
          activeCat = "all";
          for (const x of catBtns) x.classList.toggle("active", x.dataset.cat === "all");
          filterGlossary();
        }
        row.scrollIntoView({ behavior: "smooth", block: "center" });
        row.classList.remove("flash-row");
        void row.offsetWidth;
        row.classList.add("flash-row");
        setTimeout(() => row.classList.remove("flash-row"), 1800);
        returnPill.style.display = "block";
      });

      returnPill.addEventListener("click", () => {
        if (lastScrollY !== null) {
          window.scrollTo({ top: lastScrollY, behavior: "smooth" });
          lastScrollY = null;
        }
        returnPill.style.display = "none";
      });

      // ------------------------------------------------------------------
      // 2. Inline SVG Diagram Zoom & Drag-to-Pan Controls
      // ------------------------------------------------------------------
      const diagramZooms = {};
      for (const bar of document.querySelectorAll(".diagram-toolbar")) {
        const id = bar.dataset.diagram;
        diagramZooms[id] = 1.0;
        const pctEl = bar.querySelector(".z-pct");
        const stage = document.getElementById("stage-" + id);
        bar.addEventListener("click", (e) => {
          const btn = e.target.closest(".z-btn");
          if (!btn) return;
          const act = btn.dataset.action;
          if (act === "in") diagramZooms[id] = Math.min(2.4, +(diagramZooms[id] + 0.15).toFixed(2));
          else if (act === "out") diagramZooms[id] = Math.max(0.6, +(diagramZooms[id] - 0.15).toFixed(2));
          else if (act === "reset") diagramZooms[id] = 1.0;
          else if (act === "expand") {
            navStack = [];
            openSvgModal(stage.innerHTML, btn.dataset.title || "Diagram", {
              detailId: STAGE_INFO[id] ? id : null,
              caption: STAGE_INFO[id] ? STAGE_INFO[id].summary : ""
            });
            return;
          }
          pctEl.textContent = Math.round(diagramZooms[id] * 100) + "%";
          stage.style.width = (1200 * diagramZooms[id]) + "px";
          const svg = stage.querySelector("svg");
          if (svg) {
            svg.style.width = (1200 * diagramZooms[id]) + "px";
            svg.style.minWidth = (1200 * diagramZooms[id]) + "px";
          }
        });
      }

      // Smooth drag-to-scroll inside inline diagram containers
      for (const wrap of document.querySelectorAll(".diagram-container")) {
        let down = false, sx = 0, sy = 0, sl = 0, st = 0;
        wrap.addEventListener("pointerdown", (e) => {
          if (e.target.closest("rect[data-detail]")) return;
          if (wrap.scrollWidth <= wrap.clientWidth && wrap.scrollHeight <= wrap.clientHeight) return;
          down = true; sx = e.clientX; sy = e.clientY; sl = wrap.scrollLeft; st = wrap.scrollTop;
          wrap.setPointerCapture(e.pointerId);
        });
        wrap.addEventListener("pointermove", (e) => {
          if (!down) return;
          wrap.scrollLeft = sl - (e.clientX - sx);
          wrap.scrollTop = st - (e.clientY - sy);
        });
        const stopInline = () => { down = false; };
        wrap.addEventListener("pointerup", stopInline);
        wrap.addEventListener("pointercancel", stopInline);
      }

      // ------------------------------------------------------------------
      // 3. Lightweight Offline Syntax Highlighter
      // ------------------------------------------------------------------
      function esc(s) {
        return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      }

      const PY_KW = new Set(["def","class","return","import","from","as","if","elif","else","for","while","in","not","and","or","is","None","True","False","try","except","raise","with","yield","lambda","pass","continue","break","assert","global"]);
      const SH_KW = new Set(["if","then","else","fi","for","do","done","case","esac","in","export","set","cd","echo","exit","shift"]);

      function highlightLine(raw, lang) {
        if (lang === "json") {
          return esc(raw)
            .replace(/"([^"\\]*(?:\\.[^"\\]*)*)"(\s*:)?/g, (m, _body, colon) => {
              if (colon) return `<span class="tok-key">${m.slice(0, -colon.length)}</span>${colon}`;
              return `<span class="tok-str">${m}</span>`;
            })
            .replace(/\b(true|false|null)\b/g, '<span class="tok-kw">$1</span>')
            .replace(/\b(-?\d+(?:\.\d+)?)\b/g, '<span class="tok-num">$1</span>');
        }
        if (lang === "latex") {
          const ci = raw.indexOf("%");
          const code = ci >= 0 ? raw.slice(0, ci) : raw;
          const com = ci >= 0 ? raw.slice(ci) : "";
          const out = esc(code)
            .replace(/(\\[a-zA-Z@]+)/g, '<span class="tok-kw">$1</span>')
            .replace(/([{}])/g, '<span class="tok-num">$1</span>');
          return com ? out + `<span class="tok-com">${esc(com)}</span>` : out;
        }
        if (lang === "markdown") {
          if (/^#{1,6}\s/.test(raw)) return `<span class="tok-kw">${esc(raw)}</span>`;
          if (/^```/.test(raw)) return `<span class="tok-tag">${esc(raw)}</span>`;
          return esc(raw).replace(/`([^`]+)`/g, '<span class="tok-str">`$1`</span>');
        }
        if (lang === "text") {
          return esc(raw)
            .replace(/(\[(?:CASE|[TG]\d+)-&gt;[SIK]\d+:[^\]]*\]|\[OWN\]|\[[TG]\d+\])/g, '<span class="tok-tag">$1</span>')
            .replace(/^([SIKR]\d+|C\d+)(:|\.)/g, '<span class="tok-kw">$1$2</span>');
        }
        if (lang === "python" || lang === "bash") {
          const kwSet = lang === "python" ? PY_KW : SH_KW;
          const parts = [];
          let i = 0, n = raw.length;
          while (i < n) {
            const ch = raw[i];
            if (ch === "#") {
              parts.push(`<span class="tok-com">${esc(raw.slice(i))}</span>`);
              break;
            }
            if (ch === '"' || ch === "'") {
              const q = ch;
              let j = i + 1;
              while (j < n) {
                if (raw[j] === "\\") { j += 2; continue; }
                if (raw[j] === q) { j++; break; }
                j++;
              }
              parts.push(`<span class="tok-str">${esc(raw.slice(i, j))}</span>`);
              i = j;
              continue;
            }
            if (/[a-zA-Z_]/.test(ch)) {
              let j = i + 1;
              while (j < n && /[a-zA-Z0-9_]/.test(raw[j])) j++;
              const w = raw.slice(i, j);
              parts.push(kwSet.has(w) ? `<span class="tok-kw">${esc(w)}</span>` : esc(w));
              i = j;
              continue;
            }
            if (/[0-9]/.test(ch)) {
              let j = i + 1;
              while (j < n && /[0-9.eE_-]/.test(raw[j])) j++;
              parts.push(`<span class="tok-num">${esc(raw.slice(i, j))}</span>`);
              i = j;
              continue;
            }
            parts.push(esc(ch));
            i++;
          }
          return parts.join("");
        }
        return esc(raw);
      }

      // ------------------------------------------------------------------
      // 4. Unified Popup Modal (Smooth Pan/Zoom SVG, Step Inspector, Code, PDF)
      // ------------------------------------------------------------------
      const modal = document.getElementById("viewer-modal");
      const mTitle = document.getElementById("modal-title");
      const mMeta = document.getElementById("modal-meta");
      const mBody = document.getElementById("modal-body");
      const mSearch = document.getElementById("modal-search");
      const mPct = document.getElementById("m-zoom-pct");
      const mCopy = document.getElementById("m-copy");
      const mBack = document.getElementById("m-back");
      const mPrev = document.getElementById("m-prev");
      const mNext = document.getElementById("m-next");
      const mCap = document.getElementById("modal-caption");
      const mCapText = document.getElementById("modal-caption-text");
      const mCapHint = document.getElementById("modal-caption-hint");

      let modalMode = "code"; // "code" | "svg" | "pdf" | "node"
      let modalZoom = 1.0;
      let panX = 0;
      let panY = 0;
      let currentFile = null;
      let currentDetailId = null;
      let currentNodeId = null;
      let navStack = [];

      function syncBackBtn() {
        if (navStack.length > 0) {
          const top = navStack[navStack.length - 1];
          mBack.style.display = "";
          mBack.textContent = top.label || "< Back";
        } else {
          mBack.style.display = "none";
        }
      }

      function applySvgTransform(animate) {
        const wrap = mBody.querySelector(".modal-svg-wrap");
        if (!wrap) return;
        wrap.classList.toggle("animate-zoom", !!animate);
        wrap.style.transform = `translate3d(${panX.toFixed(1)}px, ${panY.toFixed(1)}px, 0) scale(${modalZoom.toFixed(4)})`;
        mPct.textContent = Math.round(modalZoom * 100) + "%";
      }

      function fitSvgToViewport(animate) {
        const bw = mBody.clientWidth || 1000;
        const bh = mBody.clientHeight || 560;
        const pad = 28;
        const scale = Math.max(0.45, Math.min(1.8, Math.min((bw - pad) / 1200, (bh - pad) / 560)));
        modalZoom = +scale.toFixed(3);
        panX = (bw - 1200 * modalZoom) / 2;
        panY = (bh - 560 * modalZoom) / 2;
        applySvgTransform(animate);
      }

      function zoomSvgAt(newZoom, cx, cy, animate) {
        const clamped = Math.max(0.4, Math.min(3.5, newZoom));
        const ratio = clamped / modalZoom;
        panX = cx - (cx - panX) * ratio;
        panY = cy - (cy - panY) * ratio;
        modalZoom = +clamped.toFixed(4);
        applySvgTransform(animate);
      }

      function updateModalZoom(animate) {
        mPct.textContent = Math.round(modalZoom * 100) + "%";
        if (modalMode === "code") {
          const cv = mBody.querySelector(".code-view");
          if (cv) {
            const frac = mBody.scrollHeight > 0 ? mBody.scrollTop / mBody.scrollHeight : 0;
            cv.style.fontSize = (13 * modalZoom).toFixed(1) + "px";
            mBody.scrollTop = frac * mBody.scrollHeight;
          }
        } else if (modalMode === "node") {
          const sv = mBody.querySelector(".step-view");
          if (sv) sv.style.fontSize = modalZoom.toFixed(2) + "rem";
        } else if (modalMode === "svg") {
          applySvgTransform(animate);
        } else if (modalMode === "pdf") {
          const pf = mBody.querySelector(".pdf-frame");
          if (pf) {
            pf.style.width = (100 * modalZoom) + "%";
            pf.style.height = (100 * modalZoom) + "%";
          }
        }
      }

      function renderFileLines(filterQ) {
        if (!currentFile) return;
        const lines = currentFile.content.split(/\r?\n/);
        const q = (filterQ || "").trim().toLowerCase();
        let hits = 0;
        const htmlLines = lines.map((line, idx) => {
          const isMatch = q && line.toLowerCase().includes(q);
          if (isMatch) hits++;
          const rendered = highlightLine(line, currentFile.lang);
          return `<div class="code-line${isMatch ? ' match-line' : ''}"><span class="ln">${idx + 1}</span><span class="lc">${rendered || ' '}</span></div>`;
        });
        mBody.innerHTML = `<div class="code-view">${htmlLines.join("")}</div>`;
        updateModalZoom(false);
        if (q) {
          mMeta.textContent = `${currentFile.lang.toUpperCase()} · ${lines.length} lines · ${hits} matching lines (${currentFile.source})`;
          const firstHit = mBody.querySelector(".match-line");
          if (firstHit) firstHit.scrollIntoView({ block: "center" });
        } else {
          mMeta.textContent = `${currentFile.lang.toUpperCase()} · ${lines.length} lines · ${currentFile.content.length.toLocaleString()} bytes · ${currentFile.source}`;
        }
      }

      function showModal() {
        modal.classList.add("open");
        document.body.style.overflow = "hidden";
      }

      function openNodeModal(nodeId) {
        const info = NODES[nodeId];
        if (!info) return;
        modalMode = "node";
        modalZoom = 1.0;
        currentFile = null;
        currentDetailId = info.detailId || null;
        currentNodeId = nodeId;
        mTitle.textContent = info.title;
        mMeta.textContent = `${info.stageTitle} · Step Inspector`;
        mSearch.style.display = "none";
        mCopy.style.display = "none";
        mPrev.style.display = "none";
        mNext.style.display = "none";
        mCap.classList.remove("visible");
        mBody.classList.remove("svg-pan-mode", "is-dragging");
        syncBackBtn();

        const fileRows = (info.files || []).map((f) => {
          const entry = FILES[f.path];
          const cls = entry && entry.lang === "pdf" ? "file-chip pdf-chip" : "file-chip";
          return `<div class="step-file-row"><button type="button" class="${cls}" data-file="${esc(f.path)}">${esc(f.path)}</button><span>${esc(f.desc)}</span></div>`;
        }).join("");

        let diagramBlock = "";
        if (info.diagramSvg) {
          diagramBlock = `
            <div class="step-diagram-card">
              <div class="step-label">How This Step Works (Visual)</div>
              ${info.diagramSvg}
              ${info.diagramCap ? `<div class="step-diagram-cap">${esc(info.diagramCap)}</div>` : ""}
            </div>`;
        }

        let tableBlock = "";
        if (info.table) {
          const tbl = info.table;
          const hCol = typeof tbl.highlightColIndex === "number" ? tbl.highlightColIndex : -1;
          const hRow = typeof tbl.highlightRowIndex === "number" ? tbl.highlightRowIndex : -1;
          const ths = (tbl.headers || []).map((h, ci) => `<th class="${ci === hCol ? "win-col" : ""}">${esc(h)}</th>`).join("");
          const trs = (tbl.rows || []).map((row, ri) => {
            const tds = row.map((cell, ci) => `<td class="${ci === hCol ? "win-col" : ""}">${esc(cell)}</td>`).join("");
            return `<tr class="${ri === hRow ? "win-row" : ""}">${tds}</tr>`;
          }).join("");
          tableBlock = `
            <div class="step-table-wrap">
              <div class="step-label">${esc(tbl.title || "Results & Breakdown")}</div>
              <table class="step-table">
                <thead><tr>${ths}</tr></thead>
                <tbody>${trs}</tbody>
              </table>
              ${tbl.note ? `<div class="step-table-note">${esc(tbl.note)}</div>` : ""}
            </div>`;
        }

        let exampleBlock = "";
        if (info.example) {
          exampleBlock = `
            <div class="step-box">
              <div class="step-label">${esc(info.example.title || "Concrete Example")}</div>
              <pre class="step-ex">${esc(info.example.code || "")}</pre>
            </div>`;
        }

        mBody.innerHTML = `
          <div class="step-view">
            <div class="step-box focal-box">
              <div class="step-label">What Problem Led Here</div>
              <p>${esc(info.problem)}</p>
            </div>
            <div class="step-grid">
              <div class="step-box">
                <div class="step-label">Why We Need This Step</div>
                <p>${esc(info.why)}</p>
              </div>
              <div class="step-box">
                <div class="step-label">How This Step Helps</div>
                <p>${esc(info.how)}</p>
              </div>
            </div>
            ${diagramBlock}
            ${tableBlock}
            ${exampleBlock}
            <div class="step-io">
              <div class="step-box">
                <div class="step-label">Input</div>
                <p>${esc(info.inp)}</p>
              </div>
              <div class="step-box">
                <div class="step-label">Output</div>
                <p>${esc(info.out)}</p>
              </div>
            </div>
            <div class="step-box">
              <div class="step-label">Related Files, Code &amp; Artifacts (Click to inspect)</div>
              <div class="step-files">${fileRows || '<span style="font-size:0.84rem;color:var(--color-muted);">No direct files attached.</span>'}</div>
            </div>
          </div>`;
        updateModalZoom(false);
        showModal();
        mBody.scrollTop = 0;
      }

      function openFileModal(path) {
        const entry = FILES[path];
        currentDetailId = null;
        currentNodeId = null;
        mPrev.style.display = "none";
        mNext.style.display = "none";
        mCap.classList.remove("visible");
        mBody.classList.remove("svg-pan-mode", "is-dragging");
        syncBackBtn();
        if (!entry) {
          mTitle.textContent = path;
          mMeta.textContent = "Not embedded";
          mBody.innerHTML = `<p style="padding:1rem;">File <code>${esc(path)}</code> is not embedded in this bundle.</p>`;
          showModal();
          return;
        }
        if (entry.lang === "pdf") {
          modalMode = "pdf";
          modalZoom = 1.0;
          currentFile = null;
          mTitle.textContent = path;
          mMeta.textContent = `PDF Slides · ${entry.source} · Use built-in PDF controls or Zoom In/Out`;
          mSearch.style.display = "none";
          mCopy.style.display = "none";
          let pdfUrl = entry.content;
          if (entry.b64) {
            if (!entry._blobUrl) {
              const bin = atob(entry.b64);
              const bytes = new Uint8Array(bin.length);
              for (let k = 0; k < bin.length; k++) bytes[k] = bin.charCodeAt(k);
              entry._blobUrl = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
            }
            pdfUrl = entry._blobUrl;
          }
          mBody.innerHTML = `<div style="margin-bottom:0.5rem;font-family:var(--font-mono);font-size:0.78rem;display:flex;gap:1rem;flex-wrap:wrap;"><a href="${esc(pdfUrl)}" target="_blank" style="color:var(--color-link);">Open weekly_report.pdf in new tab</a><a href="${esc(pdfUrl)}" download="weekly_report.pdf" style="color:var(--color-link);">Download weekly_report.pdf</a></div><iframe class="pdf-frame" src="${esc(pdfUrl)}" title="${esc(path)}"></iframe>`;
          updateModalZoom(false);
          showModal();
          return;
        }
        modalMode = "code";
        modalZoom = 1.0;
        currentFile = entry;
        mTitle.textContent = path;
        mSearch.style.display = "";
        mSearch.value = "";
        mCopy.style.display = "";
        renderFileLines("");
        showModal();
        mBody.scrollTop = 0;
      }

      function openSvgModal(svgMarkup, title, opts) {
        opts = opts || {};
        modalMode = "svg";
        currentFile = null;
        currentNodeId = null;
        currentDetailId = opts.detailId || null;
        mTitle.textContent = title;
        mMeta.textContent = "Diagram Viewer · Click any node box for Step Inspector";
        mSearch.style.display = "none";
        mCopy.style.display = "none";
        syncBackBtn();
        if (currentDetailId && STAGE_ORDER.includes(currentDetailId)) {
          const idx = STAGE_ORDER.indexOf(currentDetailId);
          mPrev.style.display = "";
          mNext.style.display = "";
          mPrev.disabled = idx === 0;
          mNext.disabled = idx === STAGE_ORDER.length - 1;
        } else {
          mPrev.style.display = "none";
          mNext.style.display = "none";
        }
        if (opts.caption) {
          mCapText.textContent = opts.caption;
          mCap.classList.add("visible");
        } else {
          mCapText.textContent = "";
          mCap.classList.add("visible");
        }
        mCapHint.textContent = currentDetailId
          ? "Click a node box for details · Drag to pan · Scroll / +/- to zoom · Esc to close"
          : "Drag to pan · Scroll / +/- to zoom · Esc to close";
        const safeSvg = svgMarkup
          .replace(/id="([^"]+)"/g, 'id="modal-$1"')
          .replace(/url\(#([^)]+)\)/g, 'url(#modal-$1)')
          .replace(/aria-labelledby="([^"]+)"/g, 'aria-labelledby="modal-$1"');
        mBody.classList.add("svg-pan-mode");
        mBody.innerHTML = `<div class="modal-svg-wrap">${safeSvg}</div>`;
        const clonedSvg = mBody.querySelector(".modal-svg-wrap svg");
        if (clonedSvg) {
          clonedSvg.style.width = "";
          clonedSvg.style.minWidth = "";
        }
        showModal();
        requestAnimationFrame(() => fitSvgToViewport(false));
      }

      // Smooth drag-to-pan + wheel/pinch zoom inside modal SVG viewport
      let dragging = false;
      let dragCaptured = false;
      let dragDist = 0;
      let dragStartX = 0, dragStartY = 0, startPanX = 0, startPanY = 0;

      mBody.addEventListener("pointerdown", (e) => {
        if (modalMode !== "svg") return;
        dragging = true;
        dragCaptured = false;
        dragDist = 0;
        dragStartX = e.clientX;
        dragStartY = e.clientY;
        startPanX = panX;
        startPanY = panY;
        const wrap = mBody.querySelector(".modal-svg-wrap");
        if (wrap) wrap.classList.remove("animate-zoom");
      });

      mBody.addEventListener("pointermove", (e) => {
        if (!dragging || modalMode !== "svg") return;
        const dx = e.clientX - dragStartX;
        const dy = e.clientY - dragStartY;
        dragDist = Math.max(dragDist, Math.hypot(dx, dy));
        if (dragDist >= 5) {
          if (!dragCaptured) {
            dragCaptured = true;
            mBody.classList.add("is-dragging");
            try { mBody.setPointerCapture(e.pointerId); } catch (_) {}
          }
          panX = startPanX + dx;
          panY = startPanY + dy;
          applySvgTransform(false);
        }
      });

      function endDrag() {
        if (!dragging) return;
        dragging = false;
        dragCaptured = false;
        mBody.classList.remove("is-dragging");
      }
      mBody.addEventListener("pointerup", endDrag);
      mBody.addEventListener("pointercancel", () => { dragDist = 0; endDrag(); });

      mBody.addEventListener("wheel", (e) => {
        if (modalMode !== "svg") return;
        e.preventDefault();
        const rect = mBody.getBoundingClientRect();
        const cx = e.clientX - rect.left;
        const cy = e.clientY - rect.top;
        // Two-finger horizontal/diagonal swipe pans; vertical wheel or pinch (ctrlKey) zooms toward cursor
        if (!e.ctrlKey && !e.metaKey && Math.abs(e.deltaX) >= 3) {
          panX -= e.deltaX;
          panY -= e.deltaY;
          applySvgTransform(false);
        } else {
          const sensitivity = e.ctrlKey ? 0.008 : 0.0022;
          const factor = Math.exp(-e.deltaY * sensitivity);
          zoomSvgAt(modalZoom * factor, cx, cy, false);
        }
      }, { passive: false });

      mBody.addEventListener("dblclick", (e) => {
        if (modalMode !== "svg") return;
        const rect = mBody.getBoundingClientRect();
        if (modalZoom > 1.25) fitSvgToViewport(true);
        else zoomSvgAt(modalZoom * 1.45, e.clientX - rect.left, e.clientY - rect.top, true);
      });

      mPrev.addEventListener("click", () => {
        if (!currentDetailId) return;
        const idx = STAGE_ORDER.indexOf(currentDetailId);
        if (idx > 0) openStageDetail(STAGE_ORDER[idx - 1]);
      });

      mNext.addEventListener("click", () => {
        if (!currentDetailId) return;
        const idx = STAGE_ORDER.indexOf(currentDetailId);
        if (idx < STAGE_ORDER.length - 1) openStageDetail(STAGE_ORDER[idx + 1]);
      });

      mBack.addEventListener("click", () => {
        const target = navStack.pop();
        if (!target) return;
        if (target.type === "node") openNodeModal(target.nodeId);
        else if (target.type === "svg") openStageDetail(target.detailId, { keepStack: true });
      });

      document.addEventListener("click", (e) => {
        const chip = e.target.closest("button.file-chip");
        if (!chip) return;
        if (modal.classList.contains("open") && modalMode === "node" && currentNodeId) {
          navStack.push({ type: "node", nodeId: currentNodeId, label: "< Back to Step" });
        } else if (!modal.classList.contains("open")) {
          navStack = [];
        }
        openFileModal(chip.dataset.file);
      });

      document.getElementById("m-zoom-in").addEventListener("click", () => {
        if (modalMode === "svg") {
          zoomSvgAt(modalZoom * 1.2, mBody.clientWidth / 2, mBody.clientHeight / 2, true);
        } else {
          modalZoom = Math.min(2.5, +(modalZoom + 0.15).toFixed(2));
          updateModalZoom(true);
        }
      });

      document.getElementById("m-zoom-out").addEventListener("click", () => {
        if (modalMode === "svg") {
          zoomSvgAt(modalZoom / 1.2, mBody.clientWidth / 2, mBody.clientHeight / 2, true);
        } else {
          modalZoom = Math.max(0.5, +(modalZoom - 0.15).toFixed(2));
          updateModalZoom(true);
        }
      });

      document.getElementById("m-zoom-reset").addEventListener("click", () => {
        if (modalMode === "svg") {
          fitSvgToViewport(true);
        } else {
          modalZoom = 1.0;
          updateModalZoom(true);
        }
      });

      mSearch.addEventListener("input", () => {
        if (modalMode === "code") renderFileLines(mSearch.value);
      });

      mCopy.addEventListener("click", async () => {
        if (!currentFile) return;
        try {
          await navigator.clipboard.writeText(currentFile.content);
          mCopy.textContent = "Copied";
          setTimeout(() => (mCopy.textContent = "Copy"), 1200);
        } catch (_) {
          mCopy.textContent = "Copy failed";
          setTimeout(() => (mCopy.textContent = "Copy"), 1200);
        }
      });

      function closeModal() {
        modal.classList.remove("open");
        document.body.style.overflow = "";
        navStack = [];
      }
      document.getElementById("m-close").addEventListener("click", closeModal);
      modal.addEventListener("click", (e) => {
        if (e.target === modal) closeModal();
      });
      document.addEventListener("keydown", (e) => {
        if (!modal.classList.contains("open")) return;
        if (e.key === "Escape") closeModal();
        else if (modalMode === "svg" && e.key === "ArrowLeft" && currentDetailId) {
          const idx = STAGE_ORDER.indexOf(currentDetailId);
          if (idx > 0) openStageDetail(STAGE_ORDER[idx - 1]);
        } else if (modalMode === "svg" && e.key === "ArrowRight" && currentDetailId) {
          const idx = STAGE_ORDER.indexOf(currentDetailId);
          if (idx < STAGE_ORDER.length - 1) openStageDetail(STAGE_ORDER[idx + 1]);
        } else if ((e.metaKey || e.ctrlKey) && (e.key === "=" || e.key === "+")) {
          e.preventDefault();
          if (modalMode === "svg") zoomSvgAt(modalZoom * 1.2, mBody.clientWidth / 2, mBody.clientHeight / 2, true);
          else { modalZoom = Math.min(2.5, +(modalZoom + 0.15).toFixed(2)); updateModalZoom(true); }
        } else if ((e.metaKey || e.ctrlKey) && e.key === "-") {
          e.preventDefault();
          if (modalMode === "svg") zoomSvgAt(modalZoom / 1.2, mBody.clientWidth / 2, mBody.clientHeight / 2, true);
          else { modalZoom = Math.max(0.5, +(modalZoom - 0.15).toFixed(2)); updateModalZoom(true); }
        }
      });
    })();
    """

    html_body = (
        html_body.replace("__FILES_JSON__", files_json)
        .replace("__NODES_JSON__", nodes_json)
        .replace("__JS_CODE__", js_code)
    )

    # Verify zero em-dashes outside embedded repo-files-data JSON payload (check page + NODES_DATA + JS)
    marker = '<script type="application/json" id="repo-files-data">'
    head_part, tail_part = html_body.split(marker, 1)
    script_end = tail_part.find("</script>")
    js_part = tail_part[script_end:]
    prose_only = head_part + js_part
    em_hits = [m.start() for m in re.finditer("\u2014", prose_only)]
    if em_hits:
        raise SystemExit(f"ERROR: found {len(em_hits)} em-dashes in page prose/SVG/node-info!")

    OUT.write_text(html_body, encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes), embedded {len(files_data)} files, {len(NODES_DATA)} node inspectors, 0 em-dashes in page.")


if __name__ == "__main__":
    main()
