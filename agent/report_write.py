"""Deterministic preliminary literature report writer; no LLM/API calls.

Uses Python coverage counts and the post-loop Assessment Judge's synthesis.
The report remains an unverified draft until claim-to-source checking.
"""
from pathlib import Path
from typing import Any

from agent.api_usage import usage_report_lines
from agent.sufficiency import NO_EVIDENCE_RULE, SUFFICIENCY_FORMAT_VERSION, sufficiency_line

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


STATEMENT_KINDS = ("claims", "evidence_gaps", "limitations", "contradictions", "recommendations")


def cited_ids(source: Any) -> set[str]:
    """Every publication ID that a generated statement cites, exactly as written."""
    source = _as_dict(source)
    items = [item for kind in STATEMENT_KINDS for item in source.get(kind) or []]
    if isinstance(source.get("assessment"), dict):
        items.append(source["assessment"])
    return {str(pid) for item in items if isinstance(item, dict) for pid in item.get("citation_ids") or []}


def reference_lines(publications: list, cited: set[str], entry, uncited_note: str) -> list[str]:
    """Cited publications under References; every other one under Bibliography (ADR-004).

    Nothing that passed the relevance check (or, in the baseline, was selected)
    is left out of the report just because no statement cites it.
    """
    references = [p for p in publications if str(p.get("publication_id")) in cited]
    others = [p for p in publications if str(p.get("publication_id")) not in cited]
    lines = ["### References", ""]
    if references:
        lines.extend(f"- {entry(p)}" for p in references)
    else:
        lines.append("No publication is cited in this report.")
    lines.extend(["", "### Bibliography", "", uncited_note, ""])
    if others:
        lines.extend(f"- {entry(p)}" for p in others)
    else:
        lines.append("None: every one is cited above.")
    return lines


def _render_legacy_assessment(lines: list[str], assessment: dict) -> None:
    """Render historical unversioned/version-1 assessments without migration."""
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



def _render_structured_assessment(lines: list[str], assessment: dict, version: int) -> None:
    """Render only completed version-2 and version-3 assessments as findings/gaps.

    Version 2 holds the boolean evidence_sufficient and keeps its original
    wording; version 3 holds the three-level evidence_sufficiency (ADR-006).
    """
    levels = version == SUFFICIENCY_FORMAT_VERSION
    status = assessment.get('assessment_status', 'not_available')
    lines.append(f'Assessment status: `{status}`')
    if status != 'completed':
        no_evidence = (sufficiency_line('insufficient', NO_EVIDENCE_RULE) if levels else
                       'Insufficient evidence: no screened-relevant publications were available.')
        lines.extend(['', 'Post-loop semantic assessment was not available. No cross-publication findings or gaps can be reported.',
                      'Evidence sufficiency: not assessed.' if status != 'no_evidence' else no_evidence])
        if assessment.get('justification'):
            lines.append(f"Reason: {_text(assessment['justification'])}")
        return

    for heading, field in [('Research findings', 'claims'), ('Evidence gaps', 'evidence_gaps'),
                           ('Evidence limitations', 'limitations'), ('Contradictions', 'contradictions'),
                           ('Future research recommendations', 'recommendations')]:
        lines.extend(['', f'### {heading}', ''])
        items = assessment.get(field, [])
        if not items:
            lines.append('None identified in the supplied evidence.')
        for item in items:
            lines.append(f"- {_text(item.get('text'))} [{', '.join(item.get('citation_ids', []))}]")
    lines.extend(['', '### Evidence sufficiency', ''])
    if levels:
        level = assessment.get('evidence_sufficiency')
        lines.append(sufficiency_line(level) if level else 'Not assessed')
    else:
        verdict = assessment.get('evidence_sufficient')
        lines.append('Sufficient for a qualified preliminary answer' if verdict is True else
                     'Insufficient evidence for a qualified answer' if verdict is False else 'Not assessed')
    overall = assessment.get('assessment')
    if isinstance(overall, dict):
        lines.append(f"- {_text(overall.get('text'))} [{', '.join(overall.get('citation_ids', []))}]")
    lines.extend(['', '> Abstract-grounding is a model self-check; claim support and citation-to-abstract alignment require human review.'])


def _budget_lines(budget: dict) -> list[str]:
    """Plain-language account of the assessment reserve (ADR-002)."""
    lines = []
    for warning in budget.get("warnings", []):
        lines.append(f"- **Budget warning:** {_text(warning)}")
    if budget.get("reserve_enabled"):
        lines.append("- **Assessment reserve:** before each search, the agent checked that screening its "
                     "results and the final assessment would still fit in the remaining budget."
                     + (" This check stopped further searching." if budget.get("stopped_retrieval") else ""))
    if budget.get("assessment_estimate_tokens") is not None:
        actual = budget.get("assessment_actual_tokens")
        used = "not called" if actual is None else (
            f"{actual} tokens used" + (" (estimated; usage was not reported)" if budget.get("assessment_usage_estimated") else ""))
        lines.append(f"- **Final assessment budget:** estimated {budget['assessment_estimate_tokens']} tokens; {used}.")
    if lines:
        lines.append("- Limits are application safeguards, not provider or account spending caps.")
    return lines


def relevant_publications(state: dict[str, Any]) -> dict[str, dict]:
    """Screened-relevant publications (score 3 or more), by ID, in state order."""
    return {p["publication_id"]: p for p in state.get("publications", [])
            if isinstance(p, dict) and p.get("publication_id") and (p.get("relevance_score") or 0) >= 3}


NOT_PASSED_HEADING = "Not passed to the assessment"


def assessment_split(state: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    """The screened-relevant publications given to the assessment, and those the cap left out.

    A state saved before the cap has no selection record: every screened-relevant
    publication was given to the assessment (ADR-003).
    """
    relevant = relevant_publications(state)
    selection = state.get("assessment_selection")
    if not isinstance(selection, dict):
        return list(relevant.values()), []
    left_out = [pid for pid in selection.get("not_passed_ids") or [] if pid in relevant]
    return ([p for pid, p in relevant.items() if pid not in set(left_out)],
            [relevant[pid] for pid in left_out])


def not_passed_note(state: dict[str, Any]) -> str:
    selection = _as_dict(state.get("assessment_selection"))
    return (f"Screened-relevant publications beyond the cap of {selection.get('cap')} publications for the "
            f"assessment, which chose by {selection.get('rule')}. The assessment did not see them, so no "
            "statement can cite them.")


def coverage_counts(state: dict[str, Any]) -> dict[str, int]:
    """Distinct relevant publications retrieved for each subquestion.

    Shared by report.md and report.html, so both show the same figures.
    Retrieval association does not establish evidence support.
    """
    relevant = relevant_publications(state)
    subquestions = [sq for sq in _as_dict(state.get("plan")).get("subquestions", []) if isinstance(sq, dict)]
    return {sq["id"]: sum(1 for p in relevant.values() if sq["id"] in p.get("retrieved_for_subquestion_ids", []))
            for sq in subquestions if sq.get("id")}


def write_report(state: dict[str, Any], output_path: str | Path | None = None) -> str:
    """Return a Markdown draft and optionally write it to disk."""
    plan = _as_dict(state.get("plan"))
    subquestions = [sq for sq in plan.get("subquestions", []) if isinstance(sq, dict)]
    assessment = _as_dict(state.get("assessment_results"))
    execution = _as_dict(state.get("execution"))
    status = execution.get("status", "not_started")
    relevant = relevant_publications(state)
    counts = coverage_counts(state)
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
    elif status == "stopped_for_assessment_reserve":
        lines.append("- **Caveat:** Searching stopped early to keep enough budget for the final assessment; "
                     "further searches might have found more evidence.")
    lines.extend(_budget_lines(_as_dict(state.get("budget_reserve"))))

    lines.extend(["", "### API usage by component", ""])
    lines.extend(usage_report_lines(execution.get("usage_summary")))

    lines.extend(["", "## 4. Cross-Publication Evidence Assessment", ""])
    version = assessment.get('assessment_format_version', 1)
    if version == 1:
        _render_legacy_assessment(lines, assessment)
    elif version in (2, SUFFICIENCY_FORMAT_VERSION):
        _render_structured_assessment(lines, assessment, version)
    else:
        lines.append('Assessment format is unsupported by this report writer; inspect the saved state.')

    lines.extend(["", "## 5. Supporting Publications", ""])
    if relevant:
        completed = version in (2, SUFFICIENCY_FORMAT_VERSION) and assessment.get("assessment_status") == "completed"
        passed, left_out = assessment_split(state)
        lines.extend(reference_lines(passed, cited_ids(assessment) if completed else set(),
                                     _publication_reference,
                                     "Screened-relevant publications that no statement cites."))
        if left_out:
            lines.extend(["", f"### {NOT_PASSED_HEADING}", "", not_passed_note(state), ""])
            lines.extend(f"- {_publication_reference(p)}" for p in left_out)
    else:
        lines.append("No screened-relevant publications recorded.")
    lines.extend(["", "> References and claim-to-source alignment have not been independently verified.", ""])

    report = "\n".join(lines)
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report, encoding="utf-8")
    return report
