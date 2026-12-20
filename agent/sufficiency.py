"""Three-level evidence sufficiency, shared by both systems (ADR-006).

One definition is used by the Assessment Judge, the baseline synthesis, the
reports and the offline Agree / Disagree review, so that both systems are
judged against the same reference: the research question.
"""
import re
from typing import Literal

LEVELS = ("sufficient", "partial", "insufficient")
SufficiencyLevel = Literal["sufficient", "partial", "insufficient"]

# The format that introduced evidence_sufficiency. Earlier states hold the
# boolean evidence_sufficient and are rendered in their own wording, never
# mapped to a level: an old False could mean partial or insufficient (ADR-006).
SUFFICIENCY_FORMAT_VERSION = 3

# The definitions alone, as the offline review and the LLM judge are given them
# (evaluation/experiment/rubric.md, ADR-003); INSTRUCTIONS adds what the
# writer of the assessment must do.
DEFINITIONS = """- "sufficient": the supplied abstracts support a qualified answer to the research
  question as a whole: each essential aspect of the research question is addressed
  by at least one cited publication. Limitations (for example associations only,
  small or narrow samples) may remain and must be stated; they do not lower the
  level by themselves.
- "partial": the supplied abstracts support an answer to some aspects of the
  research question, but at least one important aspect has no supporting evidence
  in this sample. The assessment must name the aspects without evidence.
- "insufficient": the supplied abstracts do not support an answer to the research
  question or any important part of it: the evidence is absent, off-topic, or does
  not address the outcome the question asks about.
Conflicting findings on an aspect count as addressing it; state the conflict as a
limitation.
Partial coverage of the population or age range is a limitation, unless no
publication covers an essential part of it; only then is that part an aspect
without evidence.
"""

INSTRUCTIONS = ("""EVIDENCE SUFFICIENCY: judge the supplied abstracts against the original
research question, not the wider literature, and return evidence_sufficiency as one of:
"""
                + DEFINITIONS
                + """Use 'supports a qualified answer to the research question' only when the level is
sufficient. For partial, state which aspects the evidence answers and which have no
evidence.
""")

PLAIN_WORDS = {
    "sufficient": "the retrieved studies are enough for a qualified answer to the whole question",
    "partial": "the retrieved studies answer some parts of the question, but important parts have no evidence",
    "insufficient": "the retrieved studies are not enough to answer the question",
}

MODEL = "model assessment"
NO_EVIDENCE_RULE = "set by rule: no screened-relevant publications"

# The wording of formats 1 and 2, kept so old states render as they did.
LEGACY_VERDICT = {True: "Sufficient for a qualified preliminary answer",
                  False: "Insufficient evidence for a qualified answer"}

_LINE = re.compile(r"Evidence sufficiency \(([^()]*)\):\s*(Sufficient|Partial|Insufficient)\b")


def sufficiency_line(level, source=MODEL):
    """The report line: the level and its definition in plain words."""
    return f"Evidence sufficiency ({source}): {level.capitalize()} ({PLAIN_WORDS[level]})."


def parse_sufficiency(text):
    """The level a report line shows, or None (used by the verifier)."""
    match = _LINE.search(text or "")
    return match.group(2).lower() if match else None
