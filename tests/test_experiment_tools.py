"""The experiment tools of ADR-003, on synthetic data with known answers. No API calls."""
import json
import math
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from sklearn.metrics import cohen_kappa_score

from agent.api_usage import summarise_ledger
from agent.sufficiency import DEFINITIONS
from evaluation.experiment import analyse, make_review_sheet, report_judge, rubric, run_experiment, runs
from pathlib import Path

from tests.experiment_fixtures import QUESTIONS, adaptive_state, baseline_state, write_comparison, write_experiment

Z2 = analyse.Z ** 2


# --- Rubric ---------------------------------------------------------------------

def test_rubric_renders_one_source_for_both_audiences():
    human, judge = rubric.render("human"), rubric.render("judge")
    for text in (human, judge):
        assert DEFINITIONS.strip() in text and rubric.MARKER not in text
        assert "## Claim support" in text and "## Recommendations" in text and "## Population and age" in text
    assert "## Citation relevance" in judge and "## Citation relevance" not in human
    # The definitions are read from agent/sufficiency.py, never copied into the rubric.
    assert "each essential aspect of the research question" not in rubric.RUBRIC_PATH.read_text()


def test_rubric_section_without_an_audience_is_refused():
    with pytest.raises(ValueError, match="audience"):
        rubric.sections("intro\n## Claim support\nNo audience line.\n")
    with pytest.raises(ValueError, match="unknown audience"):
        rubric.sections("## A\n<!-- audience: reviewer -->\nText\n")


# --- Saved runs and the review sheet -------------------------------------------------

def test_saved_runs_have_one_id_form_for_both_systems(tmp_path):
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1))
    adaptive = next(u for u in units if u["system"] == "adaptive")
    assert set(adaptive["evidence"]) == {"W2", "W3"}
    assert all(not pid.startswith("http") for u in units for s in u["statements"] for pid in s["citation_ids"])


def test_sample_takes_one_statement_of_each_type_from_run_one_and_records_missing_types(tmp_path):
    overrides = {("Q2", 1): {"baseline": baseline_state(QUESTIONS[1]["question"], [3, 4], contradictions=False)}}
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=2, overrides=overrides))
    chosen, missing, decisions, excluded = make_review_sheet.sample(units, seed=7)
    assert len(chosen) == 4 * 6 - 1
    assert {c["ref"]["run"] for c in chosen} == {1}
    assert missing == [{"unit": "Q2/run1/baseline", "system": "baseline", "question_id": "Q2", "run": 1,
                        "kind": "contradictions", "reason": "no_statement_of_this_type"}]
    assert len(decisions) == 4 and excluded == []
    again = make_review_sheet.sample(units, seed=7)[0]
    assert [c["statement"] for c in again] == [c["statement"] for c in chosen]
    # Shuffled across systems and questions, not grouped.
    systems = [c["ref"]["system"] for c in chosen]
    assert systems != sorted(systems) and systems != sorted(systems, reverse=True)


def test_rule_set_sufficiency_is_excluded_from_the_review(tmp_path):
    overrides = {("Q1", 1): {"adaptive": adaptive_state(QUESTIONS[0]["question"], [2, 3], level="insufficient",
                                                        source="rule")}}
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1, overrides=overrides))
    _, _, decisions, excluded = make_review_sheet.sample(units, seed=1)
    assert len(decisions) == 3
    assert excluded == [{"unit": "Q1/run1/adaptive", "system": "adaptive", "question_id": "Q1", "run": 1,
                         "reason": "set_by_rule"}]


def test_review_sheet_is_blind_and_has_choice_lists(tmp_path):
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1))
    result = make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=3)
    book = load_workbook(result["sheet"])
    assert book.sheetnames == ["Instructions", "Statements", "Sufficiency"]
    text = "\n".join(str(c.value) for sheet in book.worksheets[1:] for row in sheet.iter_rows() for c in row
                     if c.value).lower()
    for revealing in ("adaptive", "baseline", "openalex.org", "subq", "run1", "q1/", "coverage"):
        assert revealing not in text
    statements = book["Statements"]
    assert [c.value for c in statements[1]] == list(make_review_sheet.STATEMENT_COLUMNS)
    assert statements.max_row == 25
    lists = {dv.formula1 for sheet in book.worksheets[1:] for dv in sheet.data_validations.dataValidation}
    assert lists == {'"Full,Partial,None"', '"Agree,Disagree"'}
    instructions = "\n".join(str(c.value) for c in book["Instructions"]["A"] if c.value)
    assert "Claim support" in instructions and "Citation relevance" not in instructions
    key = json.loads(result["key"].read_text())
    items = json.loads(result["items"].read_text())
    assert set(key["statements"]) == {s["item_id"] for s in items["statements"]}
    assert "adaptive" not in json.dumps(items).lower() and "baseline" not in json.dumps(items).lower()
    assert key["seed"] == 3 and key["rubric_sha256"] == rubric.rubric_sha256()


def test_sufficiency_tab_shows_all_evidence_supplied(tmp_path):
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1))
    result = make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=3)
    items = json.loads(result["items"].read_text())
    key = json.loads(result["key"].read_text())
    for decision in items["sufficiency"]:
        ref = key["sufficiency"][decision["item_id"]]
        unit = next(u for u in units if u["unit"] == ref["unit"])
        assert [e["publication_id"] for e in decision["evidence"]] == list(unit["evidence"])


# --- LLM judge ---------------------------------------------------------------------

def _items(tmp_path):
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1))
    return units, make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=3)


def test_judge_never_reads_labels_or_the_key(tmp_path):
    _, result = _items(tmp_path)
    for path in (result["sheet"], result["key"]):
        with pytest.raises(ValueError, match="never"):
            report_judge.items_from_file(path)
    labelled = json.loads(result["items"].read_text())
    labelled["statements"][0]["support"] = "Full"
    path = tmp_path / "labelled_items.json"
    path.write_text(json.dumps(labelled))
    with pytest.raises(ValueError, match="labels"):
        report_judge.items_from_file(path)


class FakeResponses:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        data = self.answer(kwargs)
        parsed = kwargs["text_format"].model_validate(data)
        return SimpleNamespace(status="completed", output_parsed=parsed,
                               usage=SimpleNamespace(input_tokens=900, output_tokens=60, total_tokens=960))


def _answer(kwargs):
    content = json.loads(kwargs["input"][1]["content"])
    if "statement" in content:
        return {"support": "Full", "justification": "",
                "citation_relevance": [{"publication_id": c["publication_id"], "relevance": "Relevant"}
                                       for c in content["cited_publications"]]}
    return {"agree": "Agree", "justification": ""}


def test_judge_scores_the_human_fields_with_the_rubric_prompt_and_its_own_ledger(tmp_path):
    _, result = _items(tmp_path)
    items = report_judge.items_from_file(result["items"])
    fake = FakeResponses(_answer)
    results, ledger, _ = report_judge.judge(items, client=SimpleNamespace(responses=fake))
    assert len(results) == 24 + 4 and all(r["status"] == "ok" for r in results)
    call = fake.calls[0]
    assert call["model"] == "gpt-6-sol" and call["temperature"] == 0 and call["reasoning"] == {"effort": "none"}
    assert rubric.render("judge") in call["input"][0]["content"]
    assert all(r["model"] == "gpt-6-sol" and r["prompt_sha256"] == report_judge.PROMPT_SHA256
               and r["rubric_sha256"] == rubric.rubric_sha256() for r in results)
    statement = next(r for r in results if r["kind"] == "statement")
    assert set(statement) >= {"support", "justification", "citation_relevance"}
    assert {r["component"] for r in ledger} == {"report_judge"} and len(ledger) == 28


def test_judge_records_invalid_and_failed_calls_without_retrying(tmp_path):
    _, result = _items(tmp_path)
    items = report_judge.items_from_file(result["items"])[:2]

    def broken(kwargs):
        raise RuntimeError("service down")

    results, ledger, _ = report_judge.judge(items, client=SimpleNamespace(responses=FakeResponses(broken)))
    assert [r["status"] for r in results] == ["failed", "failed"] and len(ledger) == 2


def test_judge_stops_calling_at_its_call_limit(tmp_path):
    _, result = _items(tmp_path)
    items = report_judge.items_from_file(result["items"])[:3]
    fake = FakeResponses(_answer)
    results, ledger, stopped = report_judge.judge(items, client=SimpleNamespace(responses=fake), max_calls=1)
    assert len(fake.calls) == 1 and len(ledger) == 1
    assert [r["status"] for r in results] == ["ok"] and stopped == "limit"
    # The limits cover the whole run: an earlier session's calls count.
    _, _, stopped = report_judge.judge(items, client=SimpleNamespace(responses=fake), max_calls=2, ledger=ledger * 2)
    assert stopped == "limit" and len(fake.calls) == 1
    _, _, stopped = report_judge.judge(items, client=SimpleNamespace(responses=fake), max_tokens=960)
    assert stopped == "limit" and len(fake.calls) == 2


def test_judge_output_records_its_total_cost_from_the_ledger(tmp_path, monkeypatch, capsys):
    _, result = _items(tmp_path)
    monkeypatch.setattr(report_judge, "make_client", lambda: SimpleNamespace(responses=FakeResponses(_answer)))
    output = tmp_path / "judge.json"
    assert report_judge.main(["sample", "--items", str(result["items"]), "--limit", "2",
                              "--output", str(output)]) == 0
    saved = json.loads(output.read_text(encoding="utf-8"))
    total = saved["usage_summary"]["run_total"]
    # 2 calls of 900 input and 60 output tokens at the gpt-6-sol list prices.
    assert total["calls"] == 2 and total["cost_complete"] is True
    assert total["estimated_cost_usd"] == pytest.approx(2 * (900 * 2.00 + 60 * 10.00) / 1_000_000)
    assert saved["usage_summary"] == summarise_ledger(saved["usage_ledger"])
    assert "estimated cost 0.0048 USD" in capsys.readouterr().out


def test_judge_client_reads_the_key_from_dot_env_in_the_working_directory(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("OPENAI_API_KEY='offline-test-dotenv'\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert report_judge.make_client().api_key == "offline-test-dotenv"


def test_judge_schema_requires_relevance_for_exactly_the_cited_publications():
    schema = report_judge.statement_schema(["W1", "W2"])
    with pytest.raises(Exception):
        schema.model_validate({"support": "Full", "justification": "",
                               "citation_relevance": [{"publication_id": "W1", "relevance": "Relevant"}]})
    with pytest.raises(Exception):
        schema.model_validate({"support": "Full", "justification": "", "citation_relevance": [
            {"publication_id": "W9", "relevance": "Relevant"}, {"publication_id": "W1", "relevance": "Relevant"}]})


def test_judge_all_mode_never_puts_the_system_in_the_prompt(tmp_path):
    units, _ = _items(tmp_path)
    items = report_judge.items_from_experiment(units)
    assert len(items) == 4 * 7 + 4
    for item in items:
        messages, _ = report_judge.request_for(item)
        assert "adaptive" not in messages[1]["content"] and "run1" not in messages[1]["content"]
    estimate = report_judge.estimate(items)
    assert estimate["calls"] == len(items) and estimate["upper_bound_tokens"] > 0


# --- run_experiment ----------------------------------------------------------------

def _frozen(**changes):
    return lambda: {"clean": True, "head": "abc", "tag": "experiment-v1", "tag_commit": "abc", "frozen": True,
                    **changes}


@pytest.mark.parametrize("check,reason", [
    (_frozen(clean=False, frozen=False), "the working tree is not clean"),
    (_frozen(tag_commit=None, frozen=False), "does not exist"),
    (_frozen(head="def", frozen=False), "HEAD is not the tag"),
])
def test_experiment_refuses_to_run_unfrozen(tmp_path, check, reason):
    with pytest.raises(SystemExit, match=reason):
        run_experiment.run_experiment(tmp_path / "exp", runner=lambda argv: pytest.fail("must not run"), check=check)
    assert not (tmp_path / "exp").exists()


def _runner(calls, failures=None):
    def runner(argv):
        calls.append(argv)
        directory = argv[argv.index("--output-dir") + 1]
        question = argv[argv.index("--question") + 1]
        paths = write_comparison(directory, question, 1)
        comparison = json.loads((paths["baseline"].parents[1] / "comparison.json").read_text())
        for system, error in (failures or {}).get(len(calls), {}).items():
            comparison["runs"][system].update(status="failed", error_type=error)
        (paths["baseline"].parents[1] / "comparison.json").write_text(json.dumps(comparison))
        assert run_experiment.os.environ[run_experiment.CACHE_DIR_VARIABLE].endswith("crossref-cache")
        return 0
    return runner


def test_experiment_runs_in_order_with_the_frozen_settings_and_a_fresh_cache(tmp_path, monkeypatch):
    monkeypatch.delenv(run_experiment.CACHE_DIR_VARIABLE, raising=False)
    questions = tmp_path / "questions.json"
    questions.write_text(json.dumps({"format": 1, "questions": QUESTIONS}))
    calls = []
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runner=_runner(calls), check=_frozen())
    assert len(calls) == 2 * 3
    assert [c[c.index("--question") + 1] for c in calls] == [q["question"] for q in QUESTIONS] * 3
    first = calls[0]
    for flag, value in (("--max-iterations", "3"), ("--max-api-calls", "40"), ("--max-tokens", "100000"),
                        ("--max-results-per-query", "3"), ("--max-output-tokens", "6000"), ("--max-queries", "1"),
                        ("--baseline-max-results-per-query", "9"), ("--max-selected", "9"), ("--systems", "both")):
        assert first[first.index(flag) + 1] == value
    assert "--query" not in first
    assert manifest["run_order"][:4] == ["Q1/run1/adaptive", "Q1/run1/baseline", "Q2/run1/adaptive", "Q2/run1/baseline"]
    assert manifest["frozen"] is True and manifest["dry_run"] is False
    assert manifest["questions_file"]["sha256"] == run_experiment.hashlib.sha256(questions.read_bytes()).hexdigest()
    assert (tmp_path / "exp" / "crossref-cache").is_dir() and manifest["crossref_cache"] == "crossref-cache"
    assert run_experiment.CACHE_DIR_VARIABLE not in run_experiment.os.environ
    assert not (tmp_path / "exp" / run_experiment.DRY_RUN_NOTICE).exists()
    assert len(manifest["units"]) == 12 and all(u["outcome"] == "completed" for u in manifest["units"])


def test_dry_run_is_marked_in_every_output(tmp_path):
    questions = tmp_path / "questions.json"
    questions.write_text(json.dumps({"format": 1, "questions": QUESTIONS[:1]}))
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, dry_run_unfrozen=True, runs=1,
                                             runner=_runner([]), check=_frozen(clean=False, frozen=False))
    assert manifest["dry_run"] is True and manifest["frozen"] is False
    assert (tmp_path / "exp" / run_experiment.DRY_RUN_NOTICE).exists()
    _, units = runs.load_experiment(tmp_path / "exp")
    result = make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=1,
                                                 dry_run=json.loads((tmp_path / "exp" / "experiment.json").read_text())["dry_run"])
    assert json.loads(result["key"].read_text())["dry_run"] is True


def test_infrastructure_failure_is_rerun_once_and_other_failures_count_as_they_are(tmp_path):
    questions = tmp_path / "questions.json"
    questions.write_text(json.dumps({"format": 1, "questions": QUESTIONS}))
    calls = []
    failures = {1: {"baseline": "APIConnectionError"}, 3: {"adaptive": "ValueError"}}
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, runner=_runner(calls, failures),
                                             check=_frozen())
    reruns = [c for c in calls if c[c.index("--systems") + 1] != "both"]
    assert len(reruns) == 1 and reruns[0][reruns[0].index("--systems") + 1] == "baseline"
    units = {u["unit"]: u for u in manifest["units"]}
    rerun = units["Q1/run1/baseline"]
    assert len(rerun["attempts"]) == 2 and rerun["counted_attempt"] == 1
    assert rerun["attempts"][1]["rerun_reason"] == "infrastructure_failure"
    assert rerun["outcome"] == "completed"
    assert units["Q2/run1/adaptive"]["outcome"] == "failed" and len(units["Q2/run1/adaptive"]["attempts"]) == 1


# --- Resuming after an interruption ---------------------------------------------------

class _Killed(BaseException):
    """The process dying mid-way (power cut, kill): nothing gets to run a handler."""


def _questions_file(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"format": 1, "questions": QUESTIONS}))
    return path


def _interrupting_runner(calls, stop_at, how):
    """Like _runner, but the comparison of call `stop_at` stops during or after its adaptive run."""
    normal = _runner(calls)

    def runner(argv):
        if len(calls) + 1 != stop_at:
            return normal(argv)
        calls.append(argv)
        directory = Path(argv[argv.index("--output-dir") + 1])
        write_comparison(directory, argv[argv.index("--question") + 1], 1)
        comparison = json.loads((directory / "comparison.json").read_text())
        if how == "ctrl-c":
            # run_comparison catches Ctrl-C itself, records it and returns 130.
            comparison["runs"]["adaptive"] = {"status": "interrupted", "exit_code": 130}
            comparison["runs"]["baseline"] = {"status": "skipped", "reason": "Comparison interrupted during adaptive run"}
            (directory / "comparison.json").write_text(json.dumps(comparison))
            return 130
        # Killed while the baseline was running: the adaptive result is saved.
        comparison["runs"]["baseline"] = {"status": "running"}
        (directory / "comparison.json").write_text(json.dumps(comparison))
        raise _Killed()
    return runner


def _systems(argv):
    return argv[argv.index("--systems") + 1]


def _question_of(argv):
    return next(q["id"] for q in QUESTIONS if q["question"] == argv[argv.index("--question") + 1])


def _final(directory):
    """What the experiment leaves for the analysis: the counted unit of every run, in run order."""
    manifest, units = runs.load_experiment(directory)
    return ({k: manifest[k] for k in ("settings", "run_order", "questions_file", "implementation_version")},
            [(u["unit"], u["outcome"], u["status"], u["statements"]) for u in units])


def test_interrupted_experiment_resumes_to_the_same_result_without_repeating_a_run(tmp_path):
    questions = _questions_file(tmp_path)
    run_experiment.run_experiment(tmp_path / "plain", questions, runs=1, runner=_runner([]), check=_frozen())
    calls = []
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, check=_frozen(),
                                             runner=_interrupting_runner(calls, 2, "ctrl-c"))
    assert manifest["status"] == "interrupted" and len(calls) == 2
    assert manifest["stops"][-1]["units"] == ["Q2/run1/adaptive"]
    with pytest.raises(ValueError, match="not complete"):
        runs.load_experiment(tmp_path / "exp")
    resumed_calls = []
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(),
                                             runner=_runner(resumed_calls))
    assert manifest["status"] == "complete"
    # Q1 is never run again; Q2 is run once more, one system at a time, in run order.
    assert [(_question_of(c), _systems(c)) for c in resumed_calls] == [("Q2", "adaptive"), ("Q2", "baseline")]
    resume = manifest["resumes"][0]
    assert resume["from_unit"] == "Q2/run1/adaptive" and resume["reason"].startswith("interrupted")
    unit = {u["unit"]: u for u in manifest["units"]}["Q2/run1/adaptive"]
    assert [a["status"] for a in unit["attempts"]] == ["interrupted", "coverage_met"] and unit["counted_attempt"] == 1
    assert unit["attempts"][1]["rerun_reason"] == "interrupted"
    assert unit["attempts"][1]["comparison_dir"] == "Q2/run1-resume-adaptive"
    assert _final(tmp_path / "exp") == _final(tmp_path / "plain")


def test_a_run_cut_off_mid_comparison_keeps_its_finished_part_and_redoes_the_rest(tmp_path):
    questions = _questions_file(tmp_path)
    run_experiment.run_experiment(tmp_path / "plain", questions, runs=1, runner=_runner([]), check=_frozen())
    with pytest.raises(_Killed):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, check=_frozen(),
                                      runner=_interrupting_runner([], 1, "killed"))
    saved = json.loads((tmp_path / "exp" / "experiment.json").read_text())
    assert saved["status"] == "running" and saved["in_progress"]["comparison_dir"] == "Q1/run1"
    resumed_calls = []
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(),
                                             runner=_runner(resumed_calls))
    # The adaptive run had finished, so only the baseline is run again, into a new folder.
    assert [(_question_of(c), _systems(c)) for c in resumed_calls] == [("Q1", "baseline"), ("Q2", "both")]
    units = {u["unit"]: u for u in manifest["units"]}
    assert [a["status"] for a in units["Q1/run1/adaptive"]["attempts"]] == ["coverage_met"]
    baseline = units["Q1/run1/baseline"]["attempts"]
    assert baseline[0]["status"] == "interrupted" and baseline[0]["recorded_status"] == "running"
    assert baseline[1]["comparison_dir"] == "Q1/run1-resume-baseline"
    resume = manifest["resumes"][0]
    assert resume["recovered_in_progress"]["comparison_dir"] == "Q1/run1"
    assert resume["reason"] == "the previous process ended without recording a stop"
    assert _final(tmp_path / "exp") == _final(tmp_path / "plain")


def test_a_second_interruption_of_the_same_run_stops_for_a_decision(tmp_path):
    questions = _questions_file(tmp_path)
    run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, check=_frozen(),
                                  runner=_interrupting_runner([], 1, "ctrl-c"))
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(),
                                             runner=_interrupting_runner([], 1, "ctrl-c"))
    unit = {u["unit"]: u for u in manifest["units"]}["Q1/run1/adaptive"]
    assert unit["outcome"] == "needs_decision" and len(unit["attempts"]) == 2
    calls = []
    manifest = run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(),
                                             runner=_runner(calls))
    assert manifest["status"] == "needs_decision" and calls == []
    assert run_experiment.EXIT_CODES[manifest["status"]] != 0


def test_resume_refuses_anything_that_differs_from_the_run_it_continues(tmp_path, monkeypatch):
    questions = _questions_file(tmp_path)
    with pytest.raises(SystemExit, match="does not exist"):
        run_experiment.run_experiment(tmp_path / "none", questions, runs=1, resume=True, check=_frozen())
    run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, check=_frozen(),
                                  runner=_interrupting_runner([], 1, "ctrl-c"))
    with pytest.raises(SystemExit, match="already exists"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, check=_frozen(), runner=_runner([]))
    with pytest.raises(SystemExit, match="number of runs"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=2, resume=True, check=_frozen(), runner=_runner([]))
    with pytest.raises(SystemExit, match="run mode"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, dry_run_unfrozen=True,
                                      check=_frozen(clean=False, frozen=False), runner=_runner([]))
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps({"format": 1, "questions": QUESTIONS[:1]}))
    with pytest.raises(SystemExit, match="questions file"):
        run_experiment.run_experiment(tmp_path / "exp", changed, runs=1, resume=True, check=_frozen(),
                                      runner=_runner([]))
    monkeypatch.setitem(run_experiment.SETTINGS, "max_iterations", 4)
    with pytest.raises(SystemExit, match="settings"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(), runner=_runner([]))
    monkeypatch.undo()
    monkeypatch.setattr(run_experiment, "implementation_version", lambda: {"git_head": "other"})
    with pytest.raises(SystemExit, match="code version"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(), runner=_runner([]))
    monkeypatch.undo()
    run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(), runner=_runner([]))
    with pytest.raises(SystemExit, match="already complete"):
        run_experiment.run_experiment(tmp_path / "exp", questions, runs=1, resume=True, check=_frozen(), runner=_runner([]))


class _Interrupting(FakeResponses):
    """A judge client that stops during call `stop_at`, before any response arrives."""

    def __init__(self, stop_at, error):
        super().__init__(_answer)
        self.stop_at, self.error, self.started = stop_at, error, 0

    def parse(self, **kwargs):
        self.started += 1
        if self.started == self.stop_at:
            raise self.error()
        return super().parse(**kwargs)


def _judge_main(tmp_path, monkeypatch, client, output, *extra):
    _, result = _items(tmp_path) if not (tmp_path / "exp").exists() else (None, {"items": tmp_path / "sheet" / "review_items.json"})
    monkeypatch.setattr(report_judge, "make_client", lambda: SimpleNamespace(responses=client))
    return report_judge.main(["sample", "--items", str(result["items"]), "--output", str(output), *extra])


def _comparable(output):
    data = json.loads(output.read_text())
    return data["results"], {k: data[k] for k in ("mode", "model", "settings", "limits", "prompt_sha256",
                                                  "rubric_sha256", "items_sha256", "item_count")}


def test_interrupted_judge_resumes_to_the_same_output_without_duplicate_calls(tmp_path, monkeypatch):
    assert _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "plain.json") == 0
    n = json.loads((tmp_path / "plain.json").read_text())["item_count"]
    client = _Interrupting(5, KeyboardInterrupt)
    assert _judge_main(tmp_path, monkeypatch, client, tmp_path / "judge.json") == 130
    saved = json.loads((tmp_path / "judge.json").read_text())
    assert saved["status"] == "interrupted" and len(saved["results"]) == 4
    assert saved["sessions"][-1]["stopped"] == "interrupted"
    resumed = FakeResponses(_answer)
    assert _judge_main(tmp_path, monkeypatch, resumed, tmp_path / "judge.json", "--resume") == 0
    # Every item has exactly one answered call: the 4 saved ones are not called again.
    assert len(client.calls) + len(resumed.calls) == n and len(resumed.calls) == n - 4
    assert _comparable(tmp_path / "judge.json") == _comparable(tmp_path / "plain.json")
    data = json.loads((tmp_path / "judge.json").read_text())
    assert data["status"] == "complete" and data["usage_summary"]["run_total"]["calls"] == n
    assert [s["kind"] for s in data["sessions"]] == ["start", "resume"]
    assert data["sessions"][1]["reason"] == "interrupted"
    assert data["sessions"][1]["from_item"] == data["results"][4]["item_id"]


def test_judge_cut_off_midway_keeps_every_saved_item(tmp_path, monkeypatch):
    assert _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "plain.json") == 0
    with pytest.raises(_Killed):
        _judge_main(tmp_path, monkeypatch, _Interrupting(3, _Killed), tmp_path / "judge.json")
    saved = json.loads((tmp_path / "judge.json").read_text())
    assert saved["status"] == "running" and len(saved["results"]) == 2
    assert not list(tmp_path.glob("*.tmp"))
    resumed = FakeResponses(_answer)
    assert _judge_main(tmp_path, monkeypatch, resumed, tmp_path / "judge.json", "--resume") == 0
    assert len(resumed.calls) == saved["item_count"] - 2
    assert _comparable(tmp_path / "judge.json") == _comparable(tmp_path / "plain.json")
    reason = json.loads((tmp_path / "judge.json").read_text())["sessions"][1]["reason"]
    assert reason == "the previous process ended without recording a stop"


def test_judge_resume_refuses_a_different_run(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "none.json", "--resume")
    assert _judge_main(tmp_path, monkeypatch, _Interrupting(2, KeyboardInterrupt), tmp_path / "judge.json") == 130
    for extra, field in ((["--max-api-calls", "10"], "limits"), (["--limit", "3"], "items_sha256")):
        with pytest.raises(SystemExit):
            _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "judge.json", "--resume", *extra)
        assert field in capsys.readouterr().err
    with pytest.raises(SystemExit):
        _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "judge.json")
    assert "--resume" in capsys.readouterr().err
    assert _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "judge.json", "--resume") == 0
    with pytest.raises(SystemExit):
        _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "judge.json", "--resume")
    assert "already complete" in capsys.readouterr().err


def test_judge_limits_have_defaults_are_settable_and_are_recorded(tmp_path, monkeypatch, capsys):
    assert (report_judge.DEFAULT_MAX_API_CALLS, report_judge.DEFAULT_MAX_TOKENS) == (600, 3_000_000)
    assert _judge_main(tmp_path, monkeypatch, FakeResponses(_answer), tmp_path / "default.json") == 0
    assert json.loads((tmp_path / "default.json").read_text())["limits"] == {"max_api_calls": 600,
                                                                            "max_tokens": 3_000_000}
    client = FakeResponses(_answer)
    assert _judge_main(tmp_path, monkeypatch, client, tmp_path / "judge.json", "--max-api-calls", "2") == 3
    data = json.loads((tmp_path / "judge.json").read_text())
    assert data["status"] == "stopped_at_limit" and len(client.calls) == 2 and len(data["results"]) == 2
    assert data["limits"]["max_api_calls"] == 2 and data["sessions"][0]["stopped"] == "limit"
    assert "Stopped at a limit" in capsys.readouterr().out


# --- Statistics --------------------------------------------------------------------

def test_wilson_interval_matches_its_closed_form():
    assert analyse.wilson(0, 10) == pytest.approx([0.0, Z2 / (10 + Z2)])
    assert analyse.wilson(10, 10) == pytest.approx([10 / (10 + Z2), 1.0])
    low, high = analyse.wilson(5, 10)
    assert low + high == pytest.approx(1.0)
    assert analyse.wilson(0, 0) is None


def test_newcombe_interval_properties():
    u = Z2 / (10 + Z2)
    assert analyse.newcombe(0, 10, 0, 10) == pytest.approx([-u, u])
    forward, backward = analyse.newcombe(15, 20, 9, 24), analyse.newcombe(9, 24, 15, 20)
    assert forward == pytest.approx([-backward[1], -backward[0]])
    low, high = forward
    assert low < 15 / 20 - 9 / 24 < high


def test_cohen_kappa_matches_scikit_learn():
    human = ["Full", "Full", "Partial", "None", "Full", "Partial", "None", "None"]
    judge = ["Full", "Partial", "Partial", "None", "Full", "Full", "None", "Partial"]
    assert analyse.cohen_kappa(list(zip(human, judge)), analyse.SUPPORT) == pytest.approx(
        cohen_kappa_score(human, judge))
    assert analyse.cohen_kappa([("Full", "Full")] * 3, analyse.SUPPORT) is None


# --- Decision rule on synthetic data ----------------------------------------------------

KIND_ORDER = runs.KINDS


def scenario(adaptive_full, baseline_full, *, reviewed=6, precision=(9, 8), integrity_failure=False,
             judge_all=True, missing_kinds=()):
    """Run-1 human labels: per question, how many of the `reviewed` statements are Full."""
    key, human = {"statements": {}, "sufficiency": {}, "missing": []}, {"statements": {}, "sufficiency": {},
                                                                       "problems": []}
    number = 0
    for system, by_question in (("adaptive", adaptive_full), ("baseline", baseline_full)):
        for question, full in by_question.items():
            kinds = [k for k in KIND_ORDER if k not in missing_kinds][:reviewed]
            for position, kind in enumerate(kinds):
                number += 1
                item = f"S{number:03d}"
                key["statements"][item] = {"unit": f"{question}/run1/{system}", "system": system,
                                           "question_id": question, "run": 1, "kind": kind, "index": 0,
                                           "citation_ids": ["W1"]}
                human["statements"][item] = {"support": "Full" if position < full else "Partial",
                                             "justification": "" if position < full else "Overstated."}
            key["missing"].extend({"unit": f"{question}/run1/{system}", "system": system, "question_id": question,
                                   "kind": kind, "reason": "no_statement_of_this_type"} for kind in missing_kinds)
    units = [{"unit": f"{q}/run{r}/{s}", "question_id": q, "run": r, "system": s, "report_written": True,
              "integrity_passed": not (integrity_failure and s == "adaptive" and q == "Q1" and r == 2),
              "statements": [], "evidence": {}, "sufficiency": {"level": "partial", "source": "model"},
              "usage_summary": {}} for q in adaptive_full for r in (1, 2, 3) for s in ("adaptive", "baseline")]
    judge = None
    if judge_all:
        results = []
        for system, relevant in zip(("adaptive", "baseline"), precision):
            unit = f"Q1/run1/{system}"
            for i in range(10):
                results.append({"item_id": f"{unit}/claims/{i}", "kind": "statement", "unit": unit, "status": "ok",
                                "support": "Full", "citation_relevance": {"W1": "Relevant" if i < relevant
                                                                          else "Irrelevant"}})
        judge = {"results": results}
    return analyse.compute(units, key, human, judge_all=judge)


QUESTION_IDS = ("Q1", "Q2", "Q3", "Q4")


def by_q(*values):
    return dict(zip(QUESTION_IDS, values))


def test_indicative_benefit_when_all_four_conditions_hold():
    results = scenario(by_q(5, 4, 4, 3), by_q(3, 3, 3, 5))
    decision = results["decision"]
    assert results["primary_citation_recall"]["systems"]["adaptive"]["full"] == 16
    assert results["primary_citation_recall"]["difference_pp"] == pytest.approx(100 * (16 - 14) / 24)
    assert decision["conditions"]["per_question"]["adaptive_higher_on"] == 3
    assert decision["outcome"] == "indicative benefit" and not decision["confirmed"]


def test_confirmed_benefit_when_the_newcombe_interval_excludes_zero():
    results = scenario(by_q(6, 6, 6, 6), by_q(2, 2, 1, 1))
    assert results["primary_citation_recall"]["newcombe_95_pp"][0] > 0
    assert results["decision"]["outcome"] == "confirmed benefit"


def test_margin_below_five_points_is_no_demonstrated_benefit():
    results = scenario(by_q(5, 4, 4, 2), by_q(3, 3, 3, 5))
    assert results["primary_citation_recall"]["difference_pp"] == pytest.approx(100 / 24)
    assert results["decision"]["conditions"]["recall_margin"]["met"] is False
    assert results["decision"]["outcome"] == "no demonstrated benefit"


def test_exactly_five_points_meets_the_margin():
    # 5 reviewed per report (contradictions missing): 11/20 against 10/20.
    results = scenario(by_q(4, 3, 2, 2), by_q(2, 2, 1, 5), reviewed=5, missing_kinds=("contradictions",))
    assert results["primary_citation_recall"]["difference_exact"] == "5/1"
    assert results["decision"]["conditions"]["recall_margin"]["met"] is True


def test_lower_precision_is_no_demonstrated_benefit():
    results = scenario(by_q(5, 4, 4, 3), by_q(3, 3, 3, 5), precision=(7, 8))
    assert results["decision"]["conditions"]["precision_not_lower"]["met"] is False
    assert results["decision"]["outcome"] == "no demonstrated benefit"


def test_an_integrity_failure_in_any_run_is_no_demonstrated_benefit():
    results = scenario(by_q(5, 4, 4, 3), by_q(3, 3, 3, 5), integrity_failure=True)
    assert results["decision"]["conditions"]["no_integrity_failures"]["failures"] == ["Q1/run2/adaptive"]
    assert results["decision"]["outcome"] == "no demonstrated benefit"


def test_ties_count_as_not_higher():
    results = scenario(by_q(6, 4, 3, 3), by_q(3, 3, 3, 4))
    per_question = results["primary_citation_recall"]["per_question"]
    assert per_question["Q3"]["adaptive_higher"] is False
    assert results["decision"]["conditions"]["per_question"]["adaptive_higher_on"] == 2
    assert results["decision"]["outcome"] == "no demonstrated benefit"


def test_without_the_llm_judge_the_decision_is_not_determined():
    results = scenario(by_q(5, 4, 4, 3), by_q(3, 3, 3, 5), judge_all=False)
    assert results["decision"]["outcome"] == "not determined"
    assert results["decision"]["not_determined_because"] == ["precision_not_lower"]


def test_an_empty_contradiction_type_is_recorded_missing_not_substituted():
    results = scenario(by_q(4, 4, 4, 4), by_q(3, 3, 3, 3), reviewed=5, missing_kinds=("contradictions",))
    assert results["missing_statement_types"]["by_type"]["contradictions"] == 8
    assert results["primary_citation_recall"]["systems"]["adaptive"]["reviewed"] == 20


# --- End to end on files ---------------------------------------------------------------

def _fill(sheet_path, support, agree):
    book = load_workbook(sheet_path)
    for tab, values in (("Statements", support), ("Sufficiency", agree)):
        sheet = book[tab]
        for row, (value, why) in zip(sheet.iter_rows(min_row=2), values):
            row[-2].value, row[-1].value = value, why
    book.save(sheet_path)


def test_analysis_end_to_end_on_files(tmp_path):
    experiment = write_experiment(tmp_path / "exp", runs=3)
    _, units = runs.load_experiment(experiment)
    result = make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=11)
    key = json.loads(result["key"].read_text())
    support = [("Full", "") if key["statements"][f"S{i:02d}"]["system"] == "adaptive" or i % 2 else
               ("Partial", "Overstated.") for i in range(1, len(key["statements"]) + 1)]
    _fill(result["sheet"], support, [("Agree", "")] * 4)
    fake = FakeResponses(_answer)
    sample, _, _ = report_judge.judge(report_judge.items_from_file(result["items"]), client=SimpleNamespace(responses=fake))
    everything, _, _ = report_judge.judge(report_judge.items_from_experiment(units), client=SimpleNamespace(responses=fake))
    for name, results in (("sample", sample), ("all", everything)):
        (tmp_path / f"judge_{name}.json").write_text(json.dumps({"results": results}))
    assert analyse.main(["--experiment", str(experiment), "--sheet", str(result["sheet"]), "--key", str(result["key"]),
                         "--judge-sample", str(tmp_path / "judge_sample.json"),
                         "--judge-all", str(tmp_path / "judge_all.json"), "--output-dir", str(tmp_path / "out")]) == 0
    results = json.loads((tmp_path / "out" / "results.json").read_text())
    assert results["primary_citation_recall"]["systems"]["adaptive"]["recall"] == 1.0
    assert results["llm_judge_validation"]["claim_support"]["n"] == 24
    relevance = results["llm_judge_validation"]["citation_relevance"]
    assert relevance["multi_citation_statements_unvalidated"] > 0
    assert results["secondary"]["variation_across_runs"]["Q1/adaptive"]["runs"] == 3
    assert results["secondary"]["cost_ratio_adaptive_to_baseline"] == pytest.approx(4.0)
    assert "Outcome:" in (tmp_path / "out" / "summary.md").read_text()
    # A judge run that did not finish is refused, not analysed as complete.
    (tmp_path / "judge_all.json").write_text(json.dumps({"status": "interrupted", "results": everything[:3]}))
    with pytest.raises(SystemExit):
        analyse.main(["--experiment", str(experiment), "--sheet", str(result["sheet"]), "--key", str(result["key"]),
                      "--judge-all", str(tmp_path / "judge_all.json"), "--output-dir", str(tmp_path / "out2")])


def test_sheet_reading_reports_unscored_values_and_missing_justifications(tmp_path):
    _, units = runs.load_experiment(write_experiment(tmp_path / "exp", runs=1))
    result = make_review_sheet.make_review_sheet(units, tmp_path / "sheet", seed=2)
    _fill(result["sheet"], [("Partial", ""), ("Maybe", "")], [("Disagree", "")])
    labels = analyse.read_sheet(result["sheet"])
    problems = {(p["item_id"], p["problem"]) for p in labels["problems"]}
    assert ("S01", "justification_missing") in problems and ("S02", "invalid_value") in problems
    assert ("S03", "not_scored") in problems and ("D01", "justification_missing") in problems
    with pytest.raises(SystemExit):
        analyse.main(["--experiment", str(tmp_path / "exp"), "--sheet", str(result["sheet"]), "--key",
                      str(result["key"]), "--output-dir", str(tmp_path / "out")])


def test_dry_run_reads_comparison_directories(tmp_path):
    write_comparison(tmp_path / "trial", QUESTIONS[0]["question"], 1)
    units = runs.load_comparisons([tmp_path / "trial"])
    assert [u["unit"] for u in units] == ["Q1/run1/adaptive", "Q1/run1/baseline"]
    assert math.isclose(len(make_review_sheet.sample(units, 5)[0]), 12)
