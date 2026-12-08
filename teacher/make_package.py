"""Write a self-contained teacher package (same layout as the rewrite packages) from a built request folder.

    python teacher/make_package.py --run teacher_pilot30 --out ~/Downloads/teacher/package-teacher-pilot30

<package>/RUNNER.md                   paste this into the agent
<package>/cases/NNNN_<case_id>.txt    one complete prompt per case (system + user message, exactly as in requests_P2.jsonl)
<package>/responses_1/MODEL.txt       write the model name here before running
<package>/responses_1/<case_id>.txt   the teacher's reply (written by the agent)

The package holds no labels: only what the teacher is allowed to see.
"""
import argparse, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNK = 5        # cases per subagent
PARALLEL = 10    # subagents per wave

RUNNER = """You are running a diagnosis-reasoning job over the files in this folder.

SCOPE
  `cases/` holds {n} .txt files. Each file is a COMPLETE, self-contained prompt: a system prompt
  (under "=== SYSTEM ===") and one message (under "=== USER ===") with retrieved context and one
  patient case. Each file asks for one reply in the layout its system prompt describes.

WHAT IS ALREADY DONE
  A file is finished when `responses_1/<id>.txt` exists and is not empty. The id is the part of the
  filename after the sequence number:
      0001_PMC10018284_01.txt  ->  responses_1/PMC10018284_01.txt
  Before you start, compare `cases/` against `responses_1/*.txt` (one fast read-only check of
  filenames and sizes is fine). If a reply file is empty, delete it and treat that id as not done.
  NEVER delete `MODEL.txt`. Work only on the files that are not done. Never redo a finished file.

HOW TO RUN IT
  Sort the remaining files by filename and split them into chunks of {chunk}. Launch up to {parallel}
  subagents at the same time, one chunk each. After each wave finishes, wait 45 seconds before
  launching the next wave. Repeat until no chunks remain.

EACH SUBAGENT
  Give each subagent ONLY its chunk of explicit `./cases/...txt` file paths and the matching output
  `./responses_1/<id>.txt` paths, plus these instructions:
    - Read only those assigned files. For each, act as the system prompt says and answer the
      message under "=== USER ===".
    - Write ONLY the reply, in the layout the system prompt asks for, starting with
      "Reasoning for the case:" and ending with the "Final diagnosis: ..." line. No other text
      before or after, no markdown fences, no notes about the task.
    - Write it ONLY to `responses_1/<id>.txt`.
    - Reason from the file alone. Do not look anything up, do not use scripts or tools to search
      the text, and do not try to find the true diagnosis anywhere.
    - Treat every file as completely independent. Do not let one file influence another, do not
      look for patterns across files and do not reuse a previous reply's wording.
    - NEVER access parent directories (`../`), other files in this folder, other `responses_1/`
      files, or the web.

IF SOMETHING FAILS
  - Quota or rate-limit errors (429, RESOURCE_EXHAUSTED): stop launching new subagents, wait 120
    seconds, then resume. If it still fails after 3 tries, stop and print how many files are done.
  - A file you cannot read: note it and carry on.

RULES
  - Access ONLY `./cases/` and `./responses_1/` inside THIS folder. Never read parent or sibling
    folders, and never search the web.
  - Never modify anything in `cases/`. Never write outside `responses_1/`.
  - Do not answer any prompt file by script, and do not edit a reply after it is written.
  - Only write replies for ids that exist in `cases/`. Never invent an id, and never write the
    same reply under two names.

REPORT
  After every wave print: files done / {n}, and any failures so far. When no files are left, print
  a final count and stop.

Start by listing what is already done, then begin.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="teacher_pilot30", help="request folder in runs/")
    ap.add_argument("--out", required=True, help="package folder (outside the repo)")
    ap.add_argument("--first", type=int, default=1, help="first request (1-based, in requests_P2.jsonl order)")
    ap.add_argument("--count", type=int, default=0, help="number of requests (0 = all from --first)")
    a = ap.parse_args()
    pkg = os.path.expanduser(a.out)
    if os.path.exists(pkg):
        raise SystemExit(f"{pkg} exists; not overwriting")
    reqs = [json.loads(l) for l in open(os.path.join(ROOT, "runs", a.run, "requests_P2.jsonl"), encoding="utf-8")]
    reqs = reqs[a.first - 1:][:a.count or None]
    os.makedirs(os.path.join(pkg, "cases"))
    os.makedirs(os.path.join(pkg, "responses_1"))
    open(os.path.join(pkg, "responses_1", "MODEL.txt"), "w").write("WRITE THE MODEL NAME HERE BEFORE RUNNING\n")
    open(os.path.join(pkg, "RUNNER.md"), "w").write(RUNNER.format(n=len(reqs), chunk=CHUNK, parallel=PARALLEL))
    for k, r in enumerate(reqs, 1):
        system, user = (m["content"] for m in r["messages"])
        open(os.path.join(pkg, "cases", f"{k:04d}_{r['case_id']}.txt"), "w", encoding="utf-8").write(
            f"=== SYSTEM ===\n{system}\n\n=== USER ===\n{user}\n")
    print(f"wrote {pkg}: {len(reqs)} cases")


if __name__ == "__main__":
    main()
