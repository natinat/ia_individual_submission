"""Deterministic preliminary literature report writer; no LLM/API calls.

Uses Python coverage counts and the post-loop Assessment Judge's synthesis.
The report remains an unverified draft until claim-to-source checking.
"""
from pathlib import Path
from typing import Any

MIN_MAPPED_PUBLICATIONS = 2


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value: Any, fallback: str = "Not available") -> str:
    return str(value).strip() if value is not None and str(value).strip() else fallback


def _section_items(lines: list[str], heading: str, items: Any) -> None:
    lines.extend(["", f"### {heading}", ""])
    if isinstance(items, list) and items:
        lines.extend(f"- {_text(item)}" for item in items)
    else:
        lines.append("Not identified from the available evidence.")


def _publication_reference(publication: dict) -> str:
    """Use saved metadata only; do not fabricate citation details."""
    authors = publication.get("authors") or []
    if isinstance(authors, list):
        authors = ", ".join(
            a if isinstance(a, str) else _as_dict(a).get("name", "")
            for a in authors
        )
    details = [str(x) for x in (authors, publication.get("publication_year")) if x]
    parts = [f"**{_text(publication.get('title'), 'Untitled publication')}**"]
    if details:
        parts.append(" — " + "; ".join(details))
    identifiers = [
        f"{label}: {publication[key]}"
        for key, label in (("publication_id", "OpenAlex ID"), ("doi", "DOI"), ("url", "Link"))
        if publication.get(key)
    ]
    if identifiers:
        parts.append("  \n" + " | ".join(identifiers))
    return "".join(parts)


def write_report(state: dict[str, Any], output_path: str | Path | None = None) -> str:
    """Return a Markdown draft and optionally write it to disk."""
    plan = _as_dict(state.get("plan"))
    subquestions = [sq for sq in plan.get("subquestions", []) if isinstance(sq, dict)]
    publications = [p for p in state.get("publications", []) if isinstance(p, dict)]
    assessment = _as_dict(state.get("assessment_results"))
    execution = _as_dict(state.get("execution"))
    status = execution.get("status", "not_started")
    relevant = {p["publication_id"]: p for p in publications
                if p.get("publication_id") and (p.get("relevance_score") or 0) >= 3}

    # Operational coverage counts distinct relevant publications retrieved for each
    # subquestion. Retrieval association does not establish evidence support.
    counts = {
        sq["id"]: sum(
            1 for p in relevant.values()
            if sq["id"] in p.get("retrieved_for_subquestion_ids", [])
        )
        for sq in subquestions if sq.get("id")
    }
    unresolved = [sqid for sqid, count in counts.items() if count < MIN_MAPPED_PUBLICATIONS]

    lines = [
        "# Preliminary Literature Exploration Report", "",
        "> Unverified draft based on retrieved metadata and abstracts; not a systematic literature review.",
        "", "## 1. Research Question", "",
        _text(state.get("research_question"), "No research question recorded."),
        "", "## 2. Research Plan", "",
    ]
    if subquestions:
        lines.extend(f"- **{_text(sq.get('id'))}:** {_text(sq.get('question'))}" for sq in subquestions)
    else:
        lines.append("No research plan recorded.")

    lines.extend([
        "", "## 3. Evidence Coverage and Execution", "",
        f"- **Execution status:** `{status}`",
        f"- **Operational coverage threshold:** {MIN_MAPPED_PUBLICATIONS} distinct relevant publications retrieved per subquestion.",
        "- **Interpretation:** Meeting the threshold is not proof of scientific evidence sufficiency.",
    ])
    for sqid, count in counts.items():
        lines.append(f"- **{sqid}:** {count} publication(s) — {'Meets minimum' if count >= MIN_MAPPED_PUBLICATIONS else 'Below minimum'}")
    if unresolved:
        lines.append(f"- **Unresolved subquestions:** {', '.join(unresolved)}")
    if status == "operational_limit_reached":
        lines.append("- **Caveat:** An operational limit stopped retrieval; evidence gaps may remain.")
    elif status == "no_new_queries":
        lines.append("- **Caveat:** Retrieval stopped without additional distinct queries; evidence gaps may remain.")
    elif status == "coverage_met":
        lines.append("- **Caveat:** The operational coverage threshold was reached; evidence quality still requires assessment.")
    elif status == "failed":
        lines.append("- **Caveat:** Execution failed; the report may be incomplete.")

    lines.extend(["", "## 4. Cross-Publication Evidence Assessment", ""])
    synthesis = assessment.get("synthesised_findings_gaps")
    if isinstance(synthesis, str) and synthesis.strip():
        lines.append(synthesis.strip())
        if isinstance(assessment.get("evidence_sufficient"), bool):
            decision = (
                "Sufficient for preliminary research"
                if assessment["evidence_sufficient"]
                else "Insufficient for preliminary research"
            )
            lines.extend(["", "### Evidence sufficiency", "", decision])
        _section_items(lines, "Evidence strengths", assessment.get("evidence_strengths"))
        _section_items(lines, "Evidence limitations", assessment.get("evidence_limitations"))
        _section_items(lines, "Contradictions", assessment.get("contradictions"))
        _section_items(lines, "Future research directions", assessment.get("future_research_directions"))
        if assessment.get("justification"):
            lines.extend(["", "### Assessment rationale", "", str(assessment["justification"])])
    else:
        lines.append("Post-loop semantic assessment was not available. No cross-publication findings or gaps can be reported.")
        if assessment.get("justification"):
            lines.append(f"Reason: {_text(assessment['justification'])}")

    lines.extend(["", "## 5. Supporting Publications", ""])
    if relevant:
        for publication in relevant.values():
            lines.append(f"- {_publication_reference(publication)}")
    else:
        lines.append("No screened-relevant publications recorded.")
    lines.extend(["", "> References and claim-to-source alignment have not been independently verified.", ""])

    report = "\n".join(lines)
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report, encoding="utf-8")
    return report
