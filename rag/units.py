"""Numbered lines: what the model can cite, and what the scorer checks citations against.

Every source in a request has numbered lines:
  CASE (this patient)    S1, S2, ... sentences of the masked case; I1, I2, ... image descriptions
  T1, T2, ... (past patients, RAG)
                         S# sentences of its ORIGINAL case text; I# image captions; K# the lines saying how the
                         diagnosis was confirmed and which findings supported it
  G1, G2, ... (reference notes, later)   S# sentences
A citation is [SOURCE->LINE: "exact words"], e.g. [CASE->S3: "..."], [T1->K2: "..."], or [OWN].

split_sentences() is the labeller's sentence split (rewrite/check_rewrite.sentences) with pieces cut off after an
abbreviation joined back ("... (Fig." + "1)." -> one sentence). It also returns the old -> new number map, so the
labeller's and rewriter's S# references can be moved to the new numbers.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rewrite"))
from check_rewrite import sentences  # noqa: E402

# a sentence ending in one of these was cut at an abbreviation, not at a real sentence end
FIG = re.compile(r"(?i)(?:^|[\s(\[])(?:figs?|figures?|tabs?)\.$")  # "(Fig." + "1)." : always joined
ABBREV = re.compile(r"(?i)(?:^|[\s(\[])(?:no|nos|spp|sp|vs|approx|dr|ca|et al|e\.g|i\.e|[a-z])\.$")  # "S." + "Typhi.": joined
# only when the next piece is short (<= 3 words), so "... hepatitis B." + "The patient ..." stay two sentences
NO_CONTEXT = "(no retrieved context for this case)"


def split_sentences(text):
    """-> (sentences, old2new) where old2new[i] is the new 1-based number of the labeller's sentence i+1"""
    old = sentences(text)
    new, old2new = [], []
    for s in old:
        short = len(s.split()) <= 3
        if new and (FIG.search(new[-1]) or (ABBREV.search(new[-1]) and short)
                    or (short and re.match(r"(?i)^[(\[]?(?:figs?|figures?|tabs?)\.?(?: ?\d|$)", s))):  # a lone "Fig. 1."
            new[-1] += " " + s
        else:
            new.append(s)
        old2new.append(len(new))
    return new, old2new


def case_block(text, captions):
    """the patient's case as the model sees it: numbered sentences, then numbered image descriptions"""
    sents, _ = split_sentences(text)
    parts = ["Case:\n" + "\n".join(f"S{i}: {s}" for i, s in enumerate(sents, 1))]
    if captions:
        parts.append("Image descriptions (taken before the diagnosis was made):\n"
                     + "\n".join(f"I{i}: {c}" for i, c in enumerate(captions, 1)))
    return "\n\n".join(parts)


def user_message(text, captions, context=None):
    return "\n\n".join(["Retrieved context:\n" + (context or NO_CONTEXT), case_block(text, captions)])


LINE = re.compile(r"^([SIK]\d+): (.*)$")


def parse_units(message):
    """user message -> {"CASE": {"S1": text, ..., "I1": ...}, "T1": {"S1": ..., "K1": ...}, ...}
    (exactly the lines the model was shown; a trailing [S#] reference on a K line is dropped)"""
    ctx, _, case = message.partition("\n\nCase:\n")
    units, cur = {"CASE": {}}, None
    for line in ctx.splitlines():
        m = re.match(r"^\[([TG]\d+)\] ", line)
        if m:
            cur = m.group(1)
            units[cur] = {}
            continue
        m = LINE.match(line)
        if m and cur:
            units[cur][m.group(1)] = re.sub(r"\s*\[[SI]\d+(?:, [SI]\d+)*\]$", "", m.group(2))
    for line in case.splitlines():
        m = LINE.match(line)
        if m:
            units["CASE"][m.group(1)] = m.group(2)
    return units
