"""The pre-freeze changes to both systems (ADR-003): the evidence cap of 9, the
progress log, the Crossref cache for the experiment and the venue rule (ADR-004).
No network calls.
"""
import copy
import hashlib
import json
import re
from types import SimpleNamespace

import pytest

from agent import assessment_judge, baseline, controller as module, crossref, main as entry, progress, verifier
from agent.api_usage import FINAL_EVIDENCE_CAP
from agent.assessment_judge import EvidenceAssessment
from agent.fixed_search import select_publications
from agent.planner import ResearchPlan, SearchQuery, Subquestion
from agent.progress import Progress
from agent.report_finalise import finalise_report
from agent.report_write import NOT_PASSED_HEADING, write_report
from agent.shared_state import ResearchState
from agent.sufficiency import DEFINITIONS, INSTRUCTIONS
from evaluation import run_comparison
from tests.test_baseline import services  # noqa: F401 (fixture)
from tests.test_end_to_end import RQ as E2E_QUESTION, service  # noqa: F401 (fixture)

RQ = "What factors are associated with burnout among hospital nurses?"
PLAN = ResearchPlan(research_question=RQ,
                    subquestions=[Subquestion(id="subq1", question="Work factors?"),
                                  Subquestion(id="subq2", question="Personal factors?")],
                    search_queries=[SearchQuery(query="q1", subquestion_ids=["subq1"]),
                                    SearchQuery(query="q2", subquestion_ids=["subq2"])],
                    reasoning="Two aspects")
# Retrieval order W1..W12; W8 is not relevant. Score 5: W2, W6, W11; score 4:
# W3, W4, W7, W9, W12; score 3: W1, W5, W10. The cap keeps the eight scored 4
# or 5 and, of the three tied at 3, W1, retrieved first.
SCORES = {1: 3, 2: 5, 3: 4, 4: 4, 5: 3, 6: 5, 7: 4, 8: 2, 9: 4, 10: 3, 11: 5, 12: 4}
PASSED = ["W1", "W2", "W3", "W4", "W6", "W7", "W9", "W11", "W12"]
NOT_PASSED = ["W5", "W10"]


def oa(number):
    return f"https://openalex.org/W{number}"


@pytest.fixture
def harness(monkeypatch):
    sent = {}

    def plan(request, tracker=None, **kwargs):
        return PLAN

    def search(*, query, max_results, tracker=None, **kwargs):
        tracker.record_openalex_call()
        numbers = range(1, 7) if query == "q1" else range(7, 13)
        return [{"publication_id": oa(n), "title": f"Paper {n}", "abstract": f"Abstract {n}",
                 "authors": ["A. Author"], "publication_year": 2024, "doi": None} for n in numbers][:max_results]

    def screen(*, publications, **kwargs):
        return SimpleNamespace(results=[SimpleNamespace(
            publication_id=p["publication_id"], relevance_score=SCORES[int(p["publication_id"].rsplit("W", 1)[1])],
            relevance_justification="Scored", key_findings=["A finding"], gaps_by_subquestion={})
            for p in publications])

    def call_llm(tracker, component, create, *, input, text_format, **kwargs):
        context = json.loads(input[1]["content"])
        sent["publications"] = [p["publication_id"] for p in context["publications"]]
        sent["coverage_counts"] = context["coverage_counts"]
        claim = {"text": "Workload is associated with burnout.", "citation_ids": [oa(2)]}
        parsed = text_format.model_validate({"claims": [claim], "evidence_gaps": [], "limitations": [],
                                             "contradictions": [], "recommendations": [], "assessment": claim,
                                             "evidence_sufficiency": "partial"})
        return SimpleNamespace(status="completed", output_parsed=parsed)

    monkeypatch.setattr(module, "plan_research", plan)
    monkeypatch.setattr(module, "search_openalex", search)
    monkeypatch.setattr(module, "evaluate_screening_batch", screen)
    monkeypatch.setattr(assessment_judge, "call_llm", call_llm)
    return sent


def run_controller(progress=None, results=6):
    state = ResearchState(research_question=RQ).model_dump()
    return module.ResearchController(max_results_per_query=results, progress=progress).run(RQ, state)


# --- Evidence cap --------------------------------------------------------------

def test_adaptive_assessment_gets_at_most_nine_by_score_with_ties_in_retrieval_order(harness):
    state = run_controller()
    assert [p.rsplit("/", 1)[1] for p in harness["publications"]] == PASSED
    assert state["assessment_evidence_ids"] == [oa(n[1:]) for n in PASSED]
    assert state["assessment_selection"] == {
        "cap": FINAL_EVIDENCE_CAP, "rule": "highest relevance score; ties in retrieval order",
        "screened_relevant": 11, "passed": 9, "cap_applied": True, "not_passed_ids": [oa(5), oa(10)]}
    # The assessment is told the counts of what it was given; the report keeps
    # the run's coverage, which includes the two left out.
    assert harness["coverage_counts"] == {"subq1": 5, "subq2": 4}
    assert state["assessment_results"]["coverage_counts"] == {"subq1": 6, "subq2": 5}


def test_tie_rule_keeps_retrieval_order_among_equal_scores():
    publications = [{"publication_id": f"P{i}", "relevance_score": 3} for i in range(1, 12)]
    passed, record = module.select_for_assessment(publications)
    assert [p["publication_id"] for p in passed] == [f"P{i}" for i in range(1, 10)]
    assert record["not_passed_ids"] == ["P10", "P11"]


def test_cap_not_reached_changes_nothing(harness):
    state = run_controller(results=3)
    assert state["assessment_selection"]["cap_applied"] is False
    assert state["assessment_selection"]["not_passed_ids"] == []
    assert NOT_PASSED_HEADING not in state["draft_report"]


def test_report_lists_the_publications_left_out_and_the_verifier_checks_them(harness, tmp_path):
    state = run_controller()
    draft = state["draft_report"]
    section = draft.split(f"### {NOT_PASSED_HEADING}")[1]
    assert all(f"OpenAlex ID: {oa(n[1:])}" in section for n in NOT_PASSED)
    assert "cap of 9" in section
    verification, _, files = finalise_report("adaptive", state, draft, lambda: write_report(state), tmp_path,
                                             lookups=False)
    assert verification["integrity_passed"] is True
    check = next(c for c in verification["consistency"]["rendered_values"] if c["field"] == "not_passed_to_assessment")
    assert check["result"] == "pass" and check["state"] == [oa(5), oa(10)]
    assert verification["evidence_set"] == [oa(n[1:]) for n in PASSED]
    html = (tmp_path / "report.html").read_text()
    assert 'id="not-passed"' in html and "W10" in html.split('id="not-passed"')[1]


def test_a_left_out_publication_missing_from_the_report_is_a_mismatch(harness, tmp_path):
    state = run_controller()
    draft = state["draft_report"].split(f"### {NOT_PASSED_HEADING}")[0]
    verification, _, _ = finalise_report("adaptive", state, draft, lambda: write_report(state), tmp_path,
                                         lookups=False)
    assert verification["integrity_passed"] is False


def test_state_saved_before_the_cap_renders_and_verifies_as_before(harness, tmp_path):
    state = run_controller(results=3)
    old = copy.deepcopy(state)
    del old["assessment_selection"]
    assert write_report(old) == write_report(state)
    inputs = verifier.adaptive_inputs(old)
    assert "not_passed_to_assessment" not in inputs["expected"]


def test_baseline_selects_up_to_nine_in_openalex_order():
    batch = [{"publication_id": f"W{i}", "abstract": "Text", "title": f"T{i}"} for i in range(1, 13)]
    _, selected, excluded = select_publications([("question", batch)], baseline.BaselineConfig().max_selected)
    assert [p["publication_id"] for p in selected] == [f"W{i}" for i in range(1, 10)]
    assert [e["publication_id"] for e in excluded if e["reason"] == "selection_limit"] == ["W10", "W11", "W12"]
    assert baseline.BaselineConfig().max_selected == FINAL_EVIDENCE_CAP == 9
    with pytest.raises(ValueError):
        baseline.BaselineConfig(max_selected=10)
    with pytest.raises(ValueError):
        select_publications([], 10)


def test_comparison_gives_the_baseline_its_own_result_count_and_can_run_one_system(tmp_path, monkeypatch):
    seen = {}

    def fake_baseline(question, directory, *, queries, config, progress):
        seen.update(queries=queries, config=config.model_dump())
        directory.mkdir()
        return {"execution": {"status": "completed"}, "verification": {"mechanical_checks_passed": True}}

    monkeypatch.setattr(run_comparison, "run_baseline", fake_baseline)
    monkeypatch.setattr(run_comparison, "run_adaptive", lambda args: pytest.fail("adaptive must not run"))
    code = run_comparison.main(["--question", RQ, "--output-dir", str(tmp_path / "c"), "--systems", "baseline",
                                "--max-queries", "1", "--baseline-max-results-per-query", "9", "--quiet"])
    manifest = json.loads((tmp_path / "c" / "comparison.json").read_text())
    assert code == 0
    assert manifest["runs"]["adaptive"] == {"status": "not_requested"}
    assert manifest["systems_run"] == ["baseline"]
    assert seen["queries"] == [RQ]
    assert (seen["config"]["max_results_per_query"], seen["config"]["max_selected"]) == (9, 9)
    assert manifest["shared_inputs"]["max_results_per_query"] == 3


# --- Progress log --------------------------------------------------------------

VOLATILE = {"runtime_seconds", "latency_seconds", "api_latency_seconds", "elapsed_seconds", "retrieved_at"}


def scrub(value):
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def test_controller_state_is_the_same_with_and_without_the_log(harness):
    log = Progress(quiet=True)
    with_log, without_log = run_controller(progress=log), run_controller()
    assert scrub(with_log) == scrub(without_log)
    text = "\n".join(log.lines)
    for expected in ("Assessment reserve: kept", "Plan: 2 subquestions, 2 search queries", "  subq1: Work factors?",
                     'Iteration 1 search for subq1: "q1": 6 results',
                     "Screening batch 1: 4 publications, 4 relevant (subq1 4, subq2 0)",
                     "Iteration 1 coverage (relevant/target): subq1 6/2, subq2 5/2",
                     "Iteration 1 decision: stop, every subquestion meets the coverage target",
                     "Assessment input: 9 of 11 screened-relevant publications (cap of 9 applied)",
                     "Assessment: completed; sufficiency partial (model)"):
        assert expected in text


def _normal(text):
    text = re.sub(r"\d+\.\d+ s\b", "<t> s", text)
    text = re.sub(r"latency[^\n|,]*", "latency", text)
    # The latency column of the usage table.
    text = re.sub(r"\| \d+\.\d{2} \| (\d+\.\d{4}) \|", r"| <t> | \1 |", text)
    return re.sub(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC", "<date>", text)


def test_cli_run_is_the_same_with_and_without_printing_and_always_writes_the_log(service, tmp_path, capsys,
                                                                                monkeypatch):
    outputs = {}
    for name, extra in (("printed", []), ("quiet", ["--quiet"])):
        reports = tmp_path / name
        # Each run starts from an empty Crossref cache, as each experiment does.
        monkeypatch.setenv(verifier.CACHE_DIR_VARIABLE, str(tmp_path / f"cache-{name}"))
        capsys.readouterr()
        assert entry.main(["--question", E2E_QUESTION, "--reports-dir", str(reports), *extra]) == 0
        err = capsys.readouterr().err
        run_dir = next(reports.glob("run_*"))
        state = json.loads((run_dir / "research_state.json").read_text())
        for key in ("report_files", "human_review_path"):
            state.pop(key)
        state["final_report"] = _normal(state["final_report"])
        state["draft_report"] = _normal(state["draft_report"])
        log = (run_dir / "run_log.txt").read_text()
        outputs[name] = (scrub(state), _normal((run_dir / "report.md").read_text()), log, err)
    assert outputs["printed"][0] == outputs["quiet"][0]
    assert outputs["printed"][1] == outputs["quiet"][1]
    assert "Plan: 3 subquestions" in outputs["printed"][2] and "Plan: 3 subquestions" in outputs["quiet"][2]
    assert "Verification: completed; integrity passed" in outputs["quiet"][2]
    assert "Report: " in outputs["quiet"][2]
    assert "Plan: 3 subquestions" in outputs["printed"][3]
    assert "Plan: 3 subquestions" not in outputs["quiet"][3]


def test_baseline_state_is_the_same_with_and_without_the_log(tmp_path, services, monkeypatch):
    log = Progress(quiet=True)
    config = baseline.BaselineConfig(max_results_per_query=4)
    monkeypatch.setenv(verifier.CACHE_DIR_VARIABLE, str(tmp_path / "cache-a"))
    with_log = baseline.run_baseline("Sleep?", tmp_path / "a", config=config, progress=log)
    monkeypatch.setenv(verifier.CACHE_DIR_VARIABLE, str(tmp_path / "cache-b"))
    without_log = baseline.run_baseline("Sleep?", tmp_path / "b", config=config)
    strip = lambda s: scrub({k: v for k, v in s.items() if k not in ("report_files",)})
    a, b = strip(with_log), strip(without_log)
    a["verification"].pop("report_sha256", None), b["verification"].pop("report_sha256", None)
    assert a == b
    text = (tmp_path / "a" / "run_log.txt").read_text()
    assert not (tmp_path / "b" / "run_log.txt").exists()
    for expected in ('Search: "Sleep?": 4 results', "Selection: 2 of 3 retrieved (limit 9, in OpenAlex order)",
                     "Synthesis: completed", "Sufficiency: sufficient (model)", "Verification: ", "Report: "):
        assert expected in text


def test_log_lines_follow_the_redaction_rule(monkeypatch):
    monkeypatch.setenv("HOME", "/Users/example-person")
    monkeypatch.setattr(progress.socket, "gethostname", lambda: "example-host")
    log = Progress(quiet=True)
    log("Report: /Users/example-person/project/report.html on example-host")
    assert log.lines[0].endswith("Report: ~/project/report.html on <host>")


# --- Crossref cache and venue rule ---------------------------------------------

def test_experiment_cache_directory_is_used_when_set(monkeypatch, tmp_path):
    monkeypatch.setenv(verifier.CACHE_DIR_VARIABLE, str(tmp_path / "fresh"))
    assert verifier.crossref_client().cache_dir == tmp_path / "fresh"
    monkeypatch.delenv(verifier.CACHE_DIR_VARIABLE)
    assert verifier.crossref_client().cache_dir == crossref.CACHE_DIR


@pytest.mark.parametrize("ours,theirs,expected", [
    # Golden cases (ADR-004): one name contains the other, as whole words.
    ("Siriraj Medical Journal/San Sirirat", "Siriraj Medical Journal",
     {"result": "match", "note": "venue_contains_other", "crossref": "Siriraj Medical Journal"}),
    ("Siriraj Medical Journal", "Siriraj Medical Journal/San Sirirat",
     {"result": "match", "note": "venue_contains_other", "crossref": "Siriraj Medical Journal/San Sirirat"}),
    # Otherwise a differing venue stays unresolved.
    ("Journal of Sleep Research", "Sleep Medicine",
     {"result": "ambiguous", "reason": "venue_differs", "openalex": "Journal of Sleep Research",
      "crossref": "Sleep Medicine"}),
    ("Medical Journal", "Biomedical Journals",
     {"result": "ambiguous", "reason": "venue_differs", "openalex": "Medical Journal",
      "crossref": "Biomedical Journals"}),
])
def test_venue_rule(ours, theirs, expected):
    assert crossref.compare_venue(ours, [theirs]) == expected


def test_venue_containing_the_other_is_verified_with_a_note():
    publication = {"publication_id": "W1", "doi": "10.1234/x", "title": "A title", "authors": ["A. Author"],
                   "publication_year": 2024, "venue": "Siriraj Medical Journal/San Sirirat"}
    message = {"DOI": "10.1234/x", "title": ["A title"], "author": [{"family": "Author", "sequence": "first"}],
               "issued": {"date-parts": [[2024]]}, "container-title": ["Siriraj Medical Journal"]}
    client = SimpleNamespace(lookup=lambda doi: {"result": "found", "message": message, "source": "cache",
                                                 "pool": "public", "retrieved_at": "2026-12-19T10:00:00+00:00"})
    record = verifier.check_reference(publication, client)
    assert record["outcome"] == "verified"
    assert record["retrieved_at"] == "2026-12-19T10:00:00+00:00"
    assert record["notes"] == [{"field": "venue", "reason": "venue_contains_other",
                                "openalex": "Siriraj Medical Journal/San Sirirat",
                                "crossref": "Siriraj Medical Journal"}]
    publication["venue"] = "Thai Medical Review"
    assert verifier.check_reference(publication, client)["outcome"] == "unresolved"


# --- Sufficiency definitions ---------------------------------------------------

def test_definitions_are_part_of_the_unchanged_instructions():
    # The hash of the instructions before DEFINITIONS was split out of them.
    assert hashlib.sha256(INSTRUCTIONS.encode()).hexdigest() == (
        "823a0f250c5424f7e7a35d06152f097b191518445b32d057c990f94d97cc87b1")
    assert DEFINITIONS in INSTRUCTIONS
    assert "qualified answer to the research question' only" not in DEFINITIONS
