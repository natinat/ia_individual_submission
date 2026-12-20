"""Read saved runs into one plain form, the same for both systems (ADR-003).

The review sheet, the LLM judge and the analysis all read runs through this
module, so they see the same statements, evidence and sufficiency decision.
"""
import json
from pathlib import Path

from agent.fixed_search import work_id

KIND_LABELS = {"claims": "finding", "evidence_gaps": "evidence gap", "limitations": "limitation",
               "contradictions": "contradiction", "recommendations": "recommendation",
               "assessment": "assessment"}
KINDS = tuple(KIND_LABELS)
SYSTEMS = ("adaptive", "baseline")
COVERAGE_TARGET = 2


def normal_id(value):
    """One form of publication ID for both systems (the adaptive agent keeps the URL form).

    The form would otherwise tell a blind reviewer which system wrote a statement.
    """
    return work_id(value) or str(value)


def _statements(source):
    items = []
    for kind in KINDS[:-1]:
        for index, item in enumerate(source.get(kind) or []):
            items.append({"kind": kind, "index": index, "text": item.get("text", ""),
                          "citation_ids": [normal_id(i) for i in item.get("citation_ids") or []]})
    if isinstance(source.get("assessment"), dict):
        item = source["assessment"]
        items.append({"kind": "assessment", "index": 0, "text": item.get("text", ""),
                      "citation_ids": [normal_id(i) for i in item.get("citation_ids") or []]})
    return items


def _evidence(records):
    """The publications supplied to the final call, by normalised ID, with what a reviewer reads."""
    return {normal_id(p.get("publication_id")): {"title": p.get("title"), "year": p.get("publication_year"),
                                                 "abstract": p.get("abstract") or ""}
            for p in records if p.get("publication_id")}


def _read(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    # A failed adaptive run is saved as {"state": ..., "failure": ...}.
    return payload.get("state", payload) if "failure" in payload and "state" in payload else payload


def adaptive_unit(path):
    state = _read(path)
    assessment = state.get("assessment_results") or {}
    verification = state.get("verification_results") or {}
    completed = assessment.get("assessment_status") == "completed" and assessment.get(
        "assessment_format_version") in (2, 3)
    by_id = {p["publication_id"]: p for p in state.get("publications") or [] if p.get("publication_id")}
    supplied = [by_id[i] for i in state.get("assessment_evidence_ids") or [] if i in by_id]
    counts = assessment.get("coverage_counts") or {}
    return {
        "system": "adaptive", "state_path": str(path),
        "question": state.get("research_question"),
        "status": (state.get("execution") or {}).get("status"),
        "report_written": bool(verification),
        "statements": _statements(assessment) if completed else [],
        "evidence": _evidence(supplied),
        "sufficiency": {"level": assessment.get("evidence_sufficiency"),
                        "source": assessment.get("evidence_sufficiency_source"),
                        "assessment": next((s for s in _statements(assessment) if s["kind"] == "assessment"), None)
                        if completed else None},
        "integrity_passed": verification.get("integrity_passed") if verification else None,
        "bibliography": (verification.get("metrics") or {}).get("bibliography") if verification else None,
        "notes_by_reason": (verification.get("metrics") or {}).get("notes_by_reason") if verification else None,
        "usage_summary": (state.get("execution") or {}).get("usage_summary") or {},
        "runtime_seconds": (state.get("execution") or {}).get("runtime_seconds"),
        "verification_seconds": verification.get("elapsed_seconds") if verification else None,
        "retrieved_publications": len(state.get("publications") or []),
        "coverage": {"counts": counts, "target": COVERAGE_TARGET,
                     "meeting": sum(c >= COVERAGE_TARGET for c in counts.values()), "subquestions": len(counts)},
        "assessment_selection": state.get("assessment_selection"),
    }


def baseline_unit(path):
    state = _read(path)
    synthesis = state.get("synthesis") or {}
    verification = state.get("verification") or {}
    outcome = state.get("evidence_outcome") or {}
    statements = _statements(synthesis)
    return {
        "system": "baseline", "state_path": str(path),
        "question": state.get("research_question"),
        "status": (state.get("execution") or {}).get("status"),
        "report_written": bool(state.get("report_files")),
        "statements": statements,
        "evidence": _evidence(state.get("selected_publications") or []),
        "sufficiency": {"level": outcome.get("evidence_sufficiency"),
                        "source": outcome.get("evidence_sufficiency_source"),
                        "assessment": next((s for s in statements if s["kind"] == "assessment"), None)},
        "integrity_passed": verification.get("integrity_passed") if "integrity_passed" in verification else None,
        "bibliography": (verification.get("metrics") or {}).get("bibliography"),
        "notes_by_reason": (verification.get("metrics") or {}).get("notes_by_reason"),
        "usage_summary": (state.get("execution") or {}).get("usage_summary") or {},
        "runtime_seconds": (state.get("execution") or {}).get("runtime_seconds"),
        "verification_seconds": verification.get("elapsed_seconds"),
        "retrieved_publications": len(state.get("publications") or []),
        "coverage": None,
        "assessment_selection": None,
    }


def load_unit(system, path):
    return (adaptive_unit if system == "adaptive" else baseline_unit)(path)


def comparison_state_paths(directory):
    """The saved state of each system in one run_comparison directory."""
    directory = Path(directory)
    adaptive = (sorted(directory.glob("adaptive/run_*/research_state.json"))
                or sorted(directory.glob("adaptive/*research_state_*.json")))
    baseline = directory / "baseline" / "state.json"
    return {"adaptive": adaptive[-1] if adaptive else None, "baseline": baseline if baseline.exists() else None}


def load_experiment(directory):
    """Every unit of an experiment, from its experiment.json (run_experiment.py)."""
    directory = Path(directory)
    manifest = json.loads((directory / "experiment.json").read_text(encoding="utf-8"))
    # Older manifests (trial 5) have no status; they were only written complete.
    if manifest.get("status", "complete") != "complete":
        raise ValueError(f"The experiment is not complete (status {manifest['status']}); "
                         "resume it with run_experiment.py --resume first.")
    questions = {q["id"]: q for q in manifest["questions"]}
    units = []
    for entry in manifest["units"]:
        counted = entry.get("counted_attempt")
        attempt = entry["attempts"][counted] if entry.get("attempts") and counted is not None else {}
        path = attempt.get("state_path")
        base = {"unit": entry["unit"], "question_id": entry["question_id"], "run": entry["run"],
                "system": entry["system"], "field": questions[entry["question_id"]].get("field"),
                "outcome": entry.get("outcome")}
        if path and (directory / path).exists():
            units.append({**load_unit(entry["system"], directory / path), **base})
        else:
            units.append({**base, "status": "no_state", "report_written": False, "statements": [],
                          "evidence": {}, "sufficiency": {}, "integrity_passed": None,
                          "usage_summary": {}, "question": questions[entry["question_id"]]["question"]})
    return manifest, units


def load_comparisons(directories):
    """Dry run: run_comparison directories in order, as questions Q1, Q2, ... with one run each."""
    units = []
    for number, directory in enumerate(directories, 1):
        for system, path in comparison_state_paths(directory).items():
            if path is None:
                continue
            units.append({**load_unit(system, path), "unit": f"Q{number}/run1/{system}",
                          "question_id": f"Q{number}", "run": 1, "system": system, "field": None,
                          "outcome": "completed"})
    return units
