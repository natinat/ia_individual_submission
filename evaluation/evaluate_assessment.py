"""Evaluate assessment_judge against an exported Excel evaluation sample.

Usage:
  python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --list
  python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --rows 4
  python -m evaluation.evaluate_assessment --input evaluation/data/assessement_evaluation_sample.xlsx --output "assessment_results.xlsx"

Requirements: pip install openpyxl openai python-dotenv pydantic
Run from the repository root; active components are imported from agent/.
Set OPENAI_API_KEY in your environment or .env file.

One LLM call per selected scenario. The source workbook is never overwritten.
"""
import argparse
import json
import re
from pathlib import Path

from openpyxl import load_workbook
from agent.assessment_judge import evaluate_assessment
from agent.planner import ResearchPlan, Subquestion

TAB = "Assessment evaluation"
HEADERS = {
    "research_question": "research_question",
    "subquestions": "all_existing_subquestions",
    "description": "scenario_description",
    "mappings": "publication_mappings",
    "evidence": "screened_publication_evidence",
    "history": "search_history",
}
OUTPUT_HEADERS = {
    "llm_synthesised_findings_gaps": "synthesised_findings_gaps",
    "revise_search - yes/no": "revise_search",
    "review_plan - yes/no": "review_plan",
    "suggested new sub questions": "proposed_subquestions",
    "suggested revised search queries": "suggested_search_queries",
    "final_decision": "decision",
    "retrieval_scope_next_iteration": "retrieval_scope",
}


def structured(value, label, row):
    """Parse JSON only; never invent missing evidence from prose."""
    if value is None or not str(value).strip():
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(str(value).strip())
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Row {row}, {label}: expected valid JSON. "
            "Please export structured data as JSON in this cell."
        ) from exc


def parse_subquestions(value, row):
    if not value:
        raise ValueError(f"Row {row}: missing subquestions")
    try:
        data = json.loads(str(value))
    except (ValueError, TypeError):
        data = None
    if isinstance(data, dict):
        data = [{"id": k, "question": v} for k, v in data.items()]
    if isinstance(data, list):
        result = []
        for index, entry in enumerate(data, 1):
            if isinstance(entry, str):
                match = re.match(r"^(SQ\d+)\s*[:.\-]\s*(.+)$", entry.strip(), re.I)
                if not match:
                    raise ValueError(f"Row {row}: subquestion {index} needs an SQ ID")
                result.append((match.group(1).upper(), match.group(2)))
            else:
                result.append((str(entry["id"]), str(entry["question"])))
        return result
    # Supports "SQ1: question" or "SQ1. question" per line.
    parts = re.split(r"\n(?=\s*SQ\d+\s*[:.\-])", str(value).strip(), flags=re.I)
    parsed = []
    for part in parts:
        match = re.match(r"^\s*(SQ\d+)\s*[:.\-]\s*(.*?)\s*$", part, re.I | re.S)
        if not match:
            raise ValueError(f"Row {row}: cannot parse subquestions. Use JSON or 'SQ1: ...' per line.")
        parsed.append((match.group(1).upper(), match.group(2).strip()))
    return parsed


def parse_mappings(value, row):
    if not value or not str(value).strip():
        return {}
    try:
        data = json.loads(str(value))
    except (ValueError, TypeError):
        data = None
    if isinstance(data, dict):
        return {str(k): [str(x) for x in v] for k, v in data.items()}
    # Supports "SQ1: S001, S002" on separate lines.
    result = {}
    for line in str(value).splitlines():
        if not line.strip():
            continue
        match = re.match(r"^\s*(SQ\d+)\s*[:=]\s*(.*)$", line, re.I)
        if not match:
            raise ValueError(f"Row {row}: cannot parse mappings: {line[:100]!r}")
        result[match.group(1).upper()] = re.findall(r"\bS\d+\b", match.group(2), re.I)
    return result


def parse_publications(value, row):
    """Parse the spreadsheet's plain-text S001 | URL | Title evidence blocks."""
    if not value or str(value).strip().lower() == "none":
        return []
    text = str(value)
    blocks = re.split(r"(?m)^\s*[─━-]{5,}\s*$", text)
    publications = []
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        match = re.match(r"^(S\d+)\s*\|\s*([^|\n]+)\s*\|\s*(.+?)(?:\n|$)", block, re.I)
        if not match:
            raise ValueError(f"Row {row}: unexpected evidence block: {block[:110]!r}")
        pid, url, title = match.groups()
        def section(label, next_labels):
            boundary = "|".join(re.escape(x) for x in next_labels)
            found = re.search(
                rf"(?ms)^{re.escape(label)}:\s*(.*?)(?=^(?:{boundary}):|\Z)",
                block,
            )
            return found.group(1).strip() if found else ""
        abstract = section("Abstract", ["Key findings", "Limitations"])
        findings = section("Key findings", ["Limitations"])
        limitations = section("Limitations", [])
        # Use abstract-derived evidence when an explicit findings field is absent.
        publications.append({
            "publication_id": pid.upper(),
            "title": title.strip(),
            "source_url": url.strip(),
            "key_findings": [findings] if findings else ([abstract] if abstract else []),
            "limitations": [limitations] if limitations else [],
            "relevance_score": 5,
        })
    return publications


def parse_history(value, row, sqids):
    """History is a semicolon-separated list of queries, not JSON."""
    if not value or str(value).strip().lower() == "none":
        return []
    queries = [q.strip() for q in str(value).split(";") if q.strip()]
    # History in the exported sheet has no per-SQ attribution.
    # Make it visible to each SQ requiring search without claiming attribution.
    return [
        {"subquestion_id": sqid, "query": q, "attribution": "shared_unattributed_history"}
        for sqid in sqids for q in queries
    ]


def yesno(value):
    return "yes" if value else "no"


def readable_proposals(items):
    return "\n".join(
        f"{x.question} | Why: {x.justification} | Sources: {', '.join(x.supporting_publication_ids)}"
        for x in items
    )


def readable_queries(items):
    return "\n".join(
        f"{x.subquestion_id}: " + " ; ".join(x.suggested_search_queries)
        for x in items
    )


def next_scope(result):
    if result.decision == "revise_plan":
        return "New subquestions only: " + " | ".join(x.question for x in result.proposed_subquestions)
    if result.decision == "refine_search":
        return "Existing subquestions: " + ", ".join(result.subquestions_needing_search)
    return "None (stop)"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, help="Excel export (.xlsx)")
    parser.add_argument("--output", help="Result workbook path (default: <input>_assessed.xlsx)")
    parser.add_argument("--tab", default=TAB)
    parser.add_argument("--rows", nargs="+", type=int, help="Excel row numbers to evaluate, e.g. --rows 2 4")
    parser.add_argument("--list", action="store_true", help="List scenarios without calling the API")
    args = parser.parse_args()

    source = Path(args.input)
    destination = Path(args.output) if args.output else source.with_name(source.stem + "_assessed.xlsx")
    if source.resolve() == destination.resolve() and not args.list:
        parser.error("Output must differ from input to protect the original workbook")
    wb = load_workbook(source)
    if args.tab not in wb.sheetnames:
        parser.error(f"Tab {args.tab!r} not found. Available: {wb.sheetnames}")
    ws = wb[args.tab]
    headers = {str(c.value).strip().lower(): c.column for c in ws[1] if c.value is not None}
    needed = list(HEADERS.values()) + list(OUTPUT_HEADERS)
    absent = [h for h in needed if h.lower() not in headers]
    if absent:
        parser.error(f"Missing expected headers: {absent}")
    col = lambda header: headers[header.lower()]
    rows = args.rows if args.rows is not None else [
        r for r in range(2, ws.max_row + 1)
        if ws.cell(r, col(HEADERS["description"])).value is not None
    ]
    rows = list(dict.fromkeys(rows))
    if any(r < 2 or r > ws.max_row for r in rows):
        parser.error(f"Rows must be between 2 and {ws.max_row}")

    for row in rows:
        description = ws.cell(row, col(HEADERS["description"])).value
        if args.list:
            print(f"Row {row}: {description}")
            continue
        try:
            research_question = str(ws.cell(row, col(HEADERS["research_question"])).value or "").strip()
            sqs = parse_subquestions(ws.cell(row, col(HEADERS["subquestions"])).value, row)
            mappings = parse_mappings(ws.cell(row, col(HEADERS["mappings"])).value, row)
            pubs = parse_publications(ws.cell(row, col(HEADERS["evidence"])).value, row)
            history = parse_history(ws.cell(row, col(HEADERS["history"])).value, row, [sqid for sqid, _ in sqs])
            known = {p["publication_id"] for p in pubs}
            missing_ids = sorted(set(pid for ids in mappings.values() for pid in ids) - known)
            if missing_ids:
                raise ValueError(
                    "Mapped publication IDs missing from exported evidence: "
                    + ", ".join(missing_ids)
                    + ". Excel cells are limited to 32,767 characters; "
                    "export the full-evidence scenario in multiple cells or use a separate evidence file."
                )
            if not research_question:
                raise ValueError("Missing research question")
            plan = ResearchPlan(
                research_question=research_question,
                subquestions=[
                    Subquestion(id=sqid, question=question, search_queries=[])
                    for sqid, question in sqs
                ],
                reasoning="Preliminary academic literature exploration.",
            )
            print(f"Evaluating Excel row {row}: {description}", flush=True)
            result = evaluate_assessment(
                plan=plan, publications=pubs,
                publication_mappings=mappings, search_history=history,
            )
            values = {
                "llm_synthesised_findings_gaps": result.synthesised_findings_gaps,
                "revise_search - yes/no": yesno(result.revise_search),
                "review_plan - yes/no": yesno(result.review_plan),
                "suggested new sub questions": readable_proposals(result.proposed_subquestions),
                "suggested revised search queries": readable_queries(result.suggested_search_queries),
                "final_decision": result.decision,
                "retrieval_scope_next_iteration": next_scope(result),
            }
            for header, value in values.items():
                ws.cell(row, col(header)).value = value
            # Save after each successful row, so partial progress survives errors.
            wb.save(destination)
            print(f"  Decision: {result.decision}; saved {destination}")
        except Exception as exc:
            print(f"  ERROR row {row}: {exc}")
            print("  Remaining rows will continue; the failed row is unchanged.")
    if not args.list:
        print(f"Done. Output: {destination}")


if __name__ == "__main__":
    main()
