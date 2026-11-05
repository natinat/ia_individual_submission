"""Generate and optionally save a Markdown draft from research state."""

from pathlib import Path
from typing import Any


def _format_list(items: list[Any], empty_message: str) -> str:
    if not items:
        return f"- {empty_message}"
    return "\n".join(f"- {item}" for item in items)


def write_report(
    state: dict[str, Any],
    output_path: str | Path | None = None,
) -> str:
    """Build a report without making API calls; save it when a path is given."""
    research_question = state.get("research_question") or "Not provided"
    plan = state.get("plan") or {}
    subquestions = plan.get("subquestions", [])
    publications = state.get("publications", [])
    search_history = state.get("search_history", [])
    sufficiency_results = state.get("sufficiency_results", {})
    execution = state.get("execution", {})

    lines = [
        "# Preliminary Literature Exploration Report",
        "",
        "> Draft generated from retrieved metadata; this is not a verified "
        "systematic review or full-text synthesis.",
        "",
        "## Research Question",
        "",
        research_question,
        "",
        "## Research Plan",
        "",
    ]

    if subquestions:
        for subquestion in subquestions:
            if isinstance(subquestion, dict):
                identifier = subquestion.get("id", "")
                question = subquestion.get("question", "")
                label = f"{identifier}: " if identifier else ""
                lines.append(f"- {label}{question}")
            else:
                lines.append(f"- {subquestion}")
    else:
        lines.append("- No plan available.")

    lines.extend(["", "## Retrieved Publications", ""])
    if publications:
        for publication in publications:
            title = publication.get("title") or "Untitled publication"
            publication_id = publication.get("publication_id")
            suffix = f" ({publication_id})" if publication_id else ""
            lines.append(f"### {title}{suffix}")
            lines.append("")
            abstract = publication.get("abstract")
            if abstract:
                lines.append(str(abstract))
                lines.append("")
            details = []
            for field, label in (
                ("publication_year", "Year"),
                ("work_type", "Type"),
                ("cited_by_count", "Citations"),
                ("relevance_score", "Relevance score"),
            ):
                value = publication.get(field)
                if value is not None:
                    details.append(f"{label}: {value}")
            if details:
                lines.append("; ".join(details))
                lines.append("")
    else:
        lines.append("No publications were retrieved.")
        lines.append("")

    lines.extend(["## Search History", ""])
    if search_history:
        for record in search_history:
            if isinstance(record, dict):
                query = record.get("query", "")
                count = record.get("results_count", "unknown")
                lines.append(f"- {query} (results: {count})")
            else:
                lines.append(f"- {record}")
    else:
        lines.append("- No searches recorded.")

    lines.extend(["", "## Sufficiency Assessments", ""])
    if sufficiency_results:
        for subquestion_id, result in sufficiency_results.items():
            lines.append(f"### Subquestion {subquestion_id}")
            lines.append("")
            if isinstance(result, dict):
                score = result.get("sufficiency_score", "not reported")
                action = result.get("recommended_action", "not reported")
                justification = result.get("justification", "")
                lines.append(f"- Sufficiency score: {score}")
                lines.append(f"- Recommended action: {action}")
                if justification:
                    lines.append(f"- Justification: {justification}")
            else:
                lines.append(str(result))
            lines.append("")
    else:
        lines.append("No sufficiency assessments recorded.")

    lines.extend(["", "## Execution", ""])
    if isinstance(execution, dict):
        for field, label in (
            ("status", "Status"),
            ("iteration", "Iterations"),
            ("api_calls", "API calls"),
            ("tokens_used", "Tokens used"),
            ("runtime_seconds", "Runtime in seconds"),
        ):
            if field in execution:
                lines.append(f"- {label}: {execution[field]}")
    lines.append("")

    report = "\n".join(lines)
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report, encoding="utf-8")

    return report
