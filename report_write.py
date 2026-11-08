"""Assemble a six-section preliminary literature report from existing research state.

Deterministic: no LLM or API calls. The Assessment Judge supplies the synthesis.
The resulting report is a draft until independently verified.
"""
from pathlib import Path
from typing import Any

MIN_MAPPED_PUBLICATIONS = 2


def _dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value: Any, default: str = "Not recorded") -> str:
    if value is None or value == "":
        return default
    return str(value)


def _publication_reference(publication: dict) -> str:
    """Format saved metadata without inventing missing bibliographic details."""
    authors = publication.get("authors") or []
    if isinstance(authors, list):
        authors = ", ".join(
            a if isinstance(a, str) else _dict(a).get("name", "")
            for a in authors
        )
    parts = [f"**{_text(publication.get('title'), 'Untitled publication')}**"]
    details = []
    if authors:
        details.append(str(authors))
    if publication.get("publication_year") is not None:
        details.append(str(publication["publication_year"]))
    if details:
        parts.append(" — " + "; ".join(details))
    identifiers = []
    if publication.get("publication_id"):
        identifiers.append(f"OpenAlex ID: {publication['publication_id']}")
    if publication.get("doi"):
        identifiers.append(f"DOI: {publication['doi']}")
    if publication.get("url"):
        identifiers.append(f"Link: {publication['url']}")
    if identifiers:
        parts.append("  \n" + " | ".join(identifiers))
    return "".join(parts)


def write_report(state: dict[str, Any], output_path: str | Path | None = None) -> str:
    """Return a Markdown draft and optionally write it to output_path.

    Compatible with the controller's write_report(state, output_path=...) call.
    Uses the latest assessment_results.llm_synthesised_findings_gaps unchanged.
    """
    plan = _dict(state.get("plan"))
    subquestions = plan.get("subquestions") or []
    publications = [p for p in (state.get("publications") or []) if isinstance(p, dict)]
    mappings = _dict(state.get("publication_mappings"))
    assessment = _dict(state.get("assessment_results"))
    execution = _dict(state.get("execution"))

    lines = [
        "# Preliminary Literature Exploration Report",
        "",
        "> Unverified draft based on retrieved publication metadata and abstracts; "
        "not a systematic literature review.",
        "",
        "## 1. Research Question",
        "",
        _text(state.get("research_question"), "No research question recorded."),
        "",
        "## 2. Research Plan",
        "",
    ]

    if subquestions:
        for sq in subquestions:
            if isinstance(sq, dict):
                lines.append(
                    f"- **{_text(sq.get('id'), 'Unnumbered')}:** "
                    f"{_text(sq.get('question'), 'Question not recorded')}"
                )
            else:
                lines.append(f"- {sq}")
    else:
        lines.append("No research plan recorded.")

    lines += ["", "## 3. Research Findings and Evidence Gaps", ""]
    synthesis = assessment.get("llm_synthesised_findings_gaps")
    if isinstance(synthesis, str) and synthesis.strip():
        # Preserve the judge's prose and inline publication IDs verbatim.
        lines.append(synthesis.strip())
    elif isinstance(synthesis, (list, dict)) and synthesis:
        # Do not fabricate narrative prose when a structured value is supplied.
        import json
        lines.append("```json")
        lines.append(json.dumps(synthesis, ensure_ascii=False, indent=2))
        lines.append("```")
    else:
        lines.append(
            "No Assessment Judge synthesis recorded. "
            "Findings and evidence gaps cannot be reported from the available state."
        )

    lines += [
        "",
        "## 4. Evidence Coverage",
        "",
        f"Operational minimum: {MIN_MAPPED_PUBLICATIONS} distinct mapped "
        "publications per subquestion. Meeting this minimum does not, by itself, "
        "establish evidence sufficiency.",
        "",
    ]
    if subquestions:
        counts = _dict(assessment.get("coverage_counts"))
        for sq in subquestions:
            if not isinstance(sq, dict):
                continue
            sqid = sq.get("id")
            mapped_ids = set(mappings.get(sqid, []) or [])
            # Prefer the judge's own count when available; otherwise use mappings.
            count = counts.get(sqid)
            if not isinstance(count, int) or isinstance(count, bool):
                count = len(mapped_ids)
            status = "Meets minimum" if count >= MIN_MAPPED_PUBLICATIONS else "Below minimum"
            lines.append(f"- **{sqid}:** {count} publication(s) — {status}")
    else:
        lines.append("No subquestions available for coverage reporting.")

    lines += ["", "## 5. Research Assessment", ""]
    if assessment:
        lines.append(f"- **Judge recommendation:** {_text(assessment.get('decision'))}")
        lines.append(f"- **Justification:** {_text(assessment.get('justification'))}")
        needs_search = assessment.get("subquestions_needing_search") or []
        if needs_search:
            lines.append(f"- **Subquestions requiring further search:** {', '.join(map(str, needs_search))}")
        proposed = assessment.get("proposed_subquestions") or []
        if proposed:
            lines.append("- **Proposed additional subquestions:**")
            for item in proposed:
                lines.append(f"  - {_text(_dict(item).get('question'), str(item))}")
        refinements = assessment.get("suggested_search_queries") or []
        if refinements:
            lines.append("- **Suggested search refinements:**")
            for item in refinements:
                entry = _dict(item)
                queries = entry.get("suggested_search_queries") or []
                lines.append(
                    f"  - {_text(entry.get('subquestion_id'), 'Unspecified')}: "
                    + (", ".join(map(str, queries)) if queries else "None specified")
                )
    else:
        lines.append("No Assessment Judge result recorded.")
    lines.append(f"- **Controller execution status:** {_text(execution.get('status'))}")
    if execution.get("status") not in ("coverage_satisfied", "completed"):
        lines.append(
            "- **Caveat:** The research run did not record a completed/adequate-evidence "
            "status; unresolved gaps may remain."
        )

    lines += ["", "## 6. Supporting Publications", ""]
    if publications:
        for publication in publications:
            lines.append(f"- {_publication_reference(publication)}")
    else:
        lines.append("No publications recorded.")

    lines += [
        "",
        "> References and claim-to-source alignment have not been verified by this writer.",
        "",
    ]
    report = "\n".join(lines)
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report, encoding="utf-8")
    return report
