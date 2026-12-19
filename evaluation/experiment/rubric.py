"""Render rubric.md for the review sheet (human) or the LLM judge's prompt (judge).

One source for both, so the human and the judge apply the same rules
(ADR-003). The sufficiency definitions are read from agent/sufficiency.py,
never copied into the rubric.
"""
import hashlib
import re
from pathlib import Path

from agent.sufficiency import DEFINITIONS

RUBRIC_PATH = Path(__file__).with_name("rubric.md")
MARKER = "{{SUFFICIENCY_DEFINITIONS}}"
AUDIENCES = ("human", "judge")
_AUDIENCE = re.compile(r"^<!--\s*audience:\s*([a-z, ]+?)\s*-->$")


def sections(text=None):
    """[(title, audiences, body)] for every "## " section; the text before the first is not rendered."""
    text = RUBRIC_PATH.read_text(encoding="utf-8") if text is None else text
    parts = re.split(r"^## ", text, flags=re.M)[1:]
    if not parts:
        raise ValueError("The rubric has no sections.")
    result = []
    for part in parts:
        title, _, rest = part.partition("\n")
        lines = rest.strip("\n").split("\n")
        match = _AUDIENCE.match(lines[0].strip()) if lines else None
        if not match:
            raise ValueError(f"Rubric section {title.strip()!r} does not start with an audience comment.")
        audiences = {a.strip() for a in match.group(1).split(",")}
        if not audiences or audiences - set(AUDIENCES):
            raise ValueError(f"Rubric section {title.strip()!r} has an unknown audience: {sorted(audiences)}")
        result.append((title.strip(), audiences, "\n".join(lines[1:]).strip()))
    return result


def render(audience, text=None):
    """The sections for one audience, with the sufficiency definitions filled in."""
    if audience not in AUDIENCES:
        raise ValueError(f"Unknown audience: {audience}")
    chosen = [(title, body) for title, audiences, body in sections(text) if audience in audiences]
    rendered = "\n\n".join(f"## {title}\n\n{body}" for title, body in chosen)
    if MARKER in rendered:
        rendered = rendered.replace(MARKER, DEFINITIONS.strip())
    return rendered + "\n"


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def rubric_sha256():
    """The hash of the rubric file itself, recorded with the sheet and every judge result."""
    return hashlib.sha256(RUBRIC_PATH.read_bytes()).hexdigest()
