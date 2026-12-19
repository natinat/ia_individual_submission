"""Synthetic saved runs for the experiment tools (ADR-003): no API calls, known contents."""
import json
from pathlib import Path

QUESTIONS = [{"id": "Q1", "field": "health", "question": "What factors are associated with burnout among nurses?"},
             {"id": "Q2", "field": "technology", "question": "What factors influence policy compliance?"}]


def _publication(number, adaptive):
    pid = f"https://openalex.org/W{number}" if adaptive else f"W{number}"
    return {"publication_id": pid, "title": f"Study {number}", "abstract": f"Abstract of study {number}.",
            "authors": ["A. Author"], "publication_year": 2020 + number % 5, "relevance_score": 4}


def _statements(prefix, ids, contradictions=True):
    cite = lambda *n: [ids[i] for i in n]
    return {"claims": [{"text": f"{prefix} finding one.", "citation_ids": cite(0)},
                       {"text": f"{prefix} finding two.", "citation_ids": cite(0, 1)}],
            "evidence_gaps": [{"text": f"{prefix} gap.", "citation_ids": cite(1)}],
            "limitations": [{"text": f"{prefix} limitation.", "citation_ids": cite(0)}],
            "contradictions": [{"text": f"{prefix} contradiction.", "citation_ids": cite(0, 1)}] if contradictions else [],
            "recommendations": [{"text": f"{prefix} recommendation.", "citation_ids": cite(1)}],
            "assessment": {"text": f"{prefix} assessment paragraph.", "citation_ids": cite(0, 1)}}


def usage(cost, calls, tokens):
    return {"run_total": {"estimated_cost_usd": cost, "cost_complete": True, "calls": calls},
            "budgeted_total": {"calls": calls, "total_tokens": tokens},
            "components": {"assessment": {"calls": 1, "total_tokens": tokens, "latency_seconds": 1.0,
                                          "estimated_cost_usd": cost, "budgeted": True}}}


def adaptive_state(question, numbers, *, level="partial", source="model", contradictions=True, integrity=True):
    publications = [_publication(n, True) for n in numbers]
    ids = [p["publication_id"] for p in publications]
    return {"research_question": question,
            "execution": {"status": "coverage_met", "runtime_seconds": 30.0, "usage_summary": usage(0.004, 12, 40000)},
            "publications": publications, "assessment_evidence_ids": ids,
            "assessment_results": {"assessment_status": "completed", "assessment_format_version": 3,
                                   **_statements("Alpha", ids, contradictions), "evidence_sufficiency": level,
                                   "evidence_sufficiency_source": source, "coverage_counts": {"subq1": 2, "subq2": 1}},
            "verification_results": {"integrity_passed": integrity, "elapsed_seconds": 1.0,
                                     "metrics": {"bibliography": {"references": len(ids), "verified": len(ids)},
                                                 "notes_by_reason": {}}}}


def baseline_state(question, numbers, *, level="insufficient", source="model", contradictions=True, integrity=True):
    publications = [_publication(n, False) for n in numbers]
    ids = [p["publication_id"] for p in publications]
    return {"research_question": question,
            "execution": {"status": "completed", "runtime_seconds": 8.0, "usage_summary": usage(0.001, 2, 9000)},
            "publications": publications, "selected_publications": publications,
            "synthesis": {**_statements("Beta", ids, contradictions), "evidence_sufficiency": level},
            "evidence_outcome": {"evidence_sufficiency": level, "evidence_sufficiency_source": source},
            "verification": {"integrity_passed": integrity, "elapsed_seconds": 0.5,
                             "metrics": {"bibliography": {"references": len(ids), "verified": len(ids)},
                                         "notes_by_reason": {}}},
            "report_files": {"report_md": "report.md"}}


def write_comparison(directory, question, run, *, adaptive=None, baseline=None):
    directory = Path(directory)
    numbers = [1 + run, 2 + run, 3]
    states = {"adaptive": adaptive or adaptive_state(question, numbers),
              "baseline": baseline or baseline_state(question, [3, 4, 5])}
    paths = {"adaptive": directory / "adaptive" / "run_20261220_000000_000000" / "research_state.json",
             "baseline": directory / "baseline" / "state.json"}
    for system, path in paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(states[system]), encoding="utf-8")
    runs = {s: {"status": states[s]["execution"]["status"], "exit_code": 0, "state_path": str(paths[s].resolve())}
            for s in paths}
    (directory / "comparison.json").write_text(json.dumps({"runs": runs}), encoding="utf-8")
    return paths


def write_experiment(directory, *, runs=2, overrides=None):
    """An experiment directory as run_experiment.py writes it, with synthetic states."""
    directory = Path(directory)
    directory.mkdir(parents=True)
    units = []
    for run in range(1, runs + 1):
        for q in QUESTIONS:
            comparison = directory / q["id"] / f"run{run}"
            states = (overrides or {}).get((q["id"], run), {})
            paths = write_comparison(comparison, q["question"], run, **states)
            for system in ("adaptive", "baseline"):
                units.append({"unit": f"{q['id']}/run{run}/{system}", "question_id": q["id"], "run": run,
                              "system": system, "counted_attempt": 0, "outcome": "completed",
                              "attempts": [{"comparison_dir": f"{q['id']}/run{run}", "status": "completed",
                                            "state_path": str(paths[system].relative_to(directory))}]})
    manifest = {"format": 1, "dry_run": False, "frozen": True, "questions": QUESTIONS, "units": units}
    (directory / "experiment.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory
