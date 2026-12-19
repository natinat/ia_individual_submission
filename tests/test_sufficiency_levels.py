"""Three-level evidence sufficiency in both systems (ADR-006)."""
import pytest
from openai.lib._pydantic import to_strict_json_schema
from pydantic import ValidationError

from agent import baseline as baseline_module
from agent import sufficiency
from agent.assessment_judge import (ADAPTIVE_ASSESSMENT_INSTRUCTIONS, ASSESSMENT_FORMAT_VERSION,
                                    EvidenceAssessment, assessment_messages)
from agent.baseline_report import SYNTHESIS_INSTRUCTIONS, render_report, synthesis_response_format
from agent.report_html import adaptive_view, baseline_view, render_html
from agent.report_write import write_report
from agent.verifier import adaptive_inputs, baseline_inputs, verify
from tests.test_assessment_postloop import PAPERS, PLAN
from tests.test_verifier import adaptive_state, baseline_state

LEVELS = ("sufficient", "partial", "insufficient")
CLAIM = {"text": "Finding.", "citation_ids": ["W1"]}


def payload(**changes):
    value = {"claims": [CLAIM], "evidence_gaps": [], "limitations": [], "contradictions": [],
             "recommendations": [], "assessment": CLAIM, "evidence_sufficiency": "partial"}
    value.update(changes)
    return value


def flat(text):
    return " ".join(text.split())


def line(level, source="model assessment"):
    return f"Evidence sufficiency ({source}): {level.capitalize()} ({sufficiency.PLAIN_WORDS[level]})."


def html_line(level, source="model assessment"):
    return f"<strong>Evidence sufficiency ({source}):</strong> {level.capitalize()} ({sufficiency.PLAIN_WORDS[level]})."


def check(result, field):
    return next(c for c in result["consistency"]["rendered_values"] if c["field"] == field)


# --- Schema -----------------------------------------------------------------

def test_shared_schema_offers_exactly_the_three_levels():
    schema = to_strict_json_schema(synthesis_response_format([{"publication_id": "W1"}]))
    assert schema["properties"]["evidence_sufficiency"]["enum"] == list(LEVELS)
    assert "evidence_sufficiency" in schema["required"]
    assert "evidence_sufficient" not in schema["properties"]
    assert ASSESSMENT_FORMAT_VERSION == sufficiency.SUFFICIENCY_FORMAT_VERSION == 3


@pytest.mark.parametrize("level", LEVELS)
def test_each_level_is_accepted(level):
    assert EvidenceAssessment.model_validate(payload(evidence_sufficiency=level)).evidence_sufficiency == level


@pytest.mark.parametrize("value", [True, False, "Sufficient", "yes", "mostly", None, 1])
def test_anything_but_a_level_is_rejected(value):
    with pytest.raises(ValidationError):
        EvidenceAssessment.model_validate(payload(evidence_sufficiency=value))


def test_the_old_boolean_field_is_rejected():
    old = payload()
    del old["evidence_sufficiency"]
    with pytest.raises(ValidationError):
        EvidenceAssessment.model_validate({**old, "evidence_sufficient": True})


# --- Instructions: the same definitions for both systems ----------------------

APPROVED = (
    "the supplied abstracts support a qualified answer to the research question as a whole: each essential "
    "aspect of the research question is addressed by at least one cited publication.",
    "they do not lower the level by themselves.",
    "the supplied abstracts support an answer to some aspects of the research question, but at least one "
    "important aspect has no supporting evidence in this sample. The assessment must name the aspects without "
    "evidence.",
    "the supplied abstracts do not support an answer to the research question or any important part of it: the "
    "evidence is absent, off-topic, or does not address the outcome the question asks about.",
    "Conflicting findings on an aspect count as addressing it; state the conflict as a limitation.",
    "Partial coverage of the population or age range is a limitation, unless no publication covers an "
    "essential part of it; only then is that part an aspect without evidence.",
    "Use 'supports a qualified answer to the research question' only when the level is sufficient. For "
    "partial, state which aspects the evidence answers and which have no evidence.",
)
ADAPTIVE_ONLY = ("the subquestions state the essential aspects of the research question, but the reference "
                 "is the research question itself.")


@pytest.mark.parametrize("instructions", [SYNTHESIS_INSTRUCTIONS, ADAPTIVE_ASSESSMENT_INSTRUCTIONS])
def test_both_systems_are_given_the_approved_definitions(instructions):
    assert sufficiency.INSTRUCTIONS in instructions
    for sentence in APPROVED:
        assert sentence in flat(instructions)
    assert "evidence_sufficient" not in instructions


def test_only_the_adaptive_agent_is_told_how_its_subquestions_relate_to_the_question():
    assert ADAPTIVE_ONLY in flat(ADAPTIVE_ASSESSMENT_INSTRUCTIONS)
    assert ADAPTIVE_ONLY not in flat(SYNTHESIS_INSTRUCTIONS)


def test_the_requests_sent_carry_the_definitions():
    messages, _ = assessment_messages(PLAN, PAPERS, {"subq1": 1}, "coverage_met")
    assert sufficiency.INSTRUCTIONS in messages[0]["content"]
    # The baseline sends SYNTHESIS_INSTRUCTIONS itself as its system message.
    assert baseline_module.SYNTHESIS_INSTRUCTIONS is SYNTHESIS_INSTRUCTIONS


# --- Rendering and verification, each level, both systems ---------------------

@pytest.mark.parametrize("level", LEVELS)
def test_adaptive_report_shows_the_level_in_plain_words(level):
    state = adaptive_state(evidence_sufficiency=level)
    report = write_report(state)
    assert line(level) in report
    inputs = adaptive_inputs(state)
    result = verify(inputs, report, report)
    assert result["integrity_passed"] is True
    assert check(result, "evidence_sufficiency") == {"field": "evidence_sufficiency", "state": level,
                                                     "rendered": level, "result": "pass"}
    assert result["evidence_sufficiency"] == {"format": 3, "level": level, "source": "model"}
    assert html_line(level) in render_html(adaptive_view(state, result, inputs, {}))


@pytest.mark.parametrize("level", LEVELS)
def test_baseline_report_shows_the_level_in_plain_words(level):
    state = baseline_state()
    state["synthesis"]["evidence_sufficiency"] = level
    report = render_report(state)
    assert f"- {line(level)}" in report
    inputs = baseline_inputs(state)
    result = verify(inputs, report, report)
    assert result["integrity_passed"] is True
    assert check(result, "evidence_sufficiency")["result"] == "pass"
    assert result["evidence_sufficiency"] == {"format": 3, "level": level, "source": "model"}
    assert html_line(level) in render_html(baseline_view(state, result, inputs, {}))


def test_a_report_showing_another_level_fails_integrity():
    state = adaptive_state(evidence_sufficiency="partial")
    rendered = write_report(state)
    draft = rendered.replace(line("partial"), line("sufficient"))
    result = verify(adaptive_inputs(state), draft, rendered)
    assert check(result, "evidence_sufficiency") == {"field": "evidence_sufficiency", "state": "partial",
                                                     "rendered": "sufficient", "result": "mismatch"}
    assert result["integrity_passed"] is False

    state = baseline_state()
    rendered = render_report(state)
    draft = rendered.replace(line("sufficient"), line("insufficient"))
    result = verify(baseline_inputs(state), draft, rendered)
    assert check(result, "evidence_sufficiency")["result"] == "mismatch"
    assert result["integrity_passed"] is False


def test_no_evidence_is_insufficient_by_rule_not_by_the_model():
    state = adaptive_state()
    state["publications"] = [p for p in state["publications"] if p["relevance_score"] < 3]
    state.update(assessment_evidence_ids=[], synthesis_evidence=[])
    state["assessment_results"] = {"assessment_format_version": 3, "assessment_status": "no_evidence",
                                   "coverage_counts": {"subq1": 0, "subq2": 0},
                                   "evidence_sufficiency": "insufficient", "evidence_sufficiency_source": "rule",
                                   "justification": "No screened-relevant publications were available for synthesis."}
    report = write_report(state)
    assert line("insufficient", sufficiency.NO_EVIDENCE_RULE) in report
    assert "Evidence sufficiency (model assessment)" not in report
    inputs = adaptive_inputs(state)
    result = verify(inputs, report, report)
    assert result["integrity_passed"] is True
    assert result["evidence_sufficiency"] == {"format": 3, "level": "insufficient", "source": "rule"}
    page = render_html(adaptive_view(state, result, inputs, {}))
    assert html_line("insufficient", sufficiency.NO_EVIDENCE_RULE) in page
    assert "(model assessment)" not in page


@pytest.mark.parametrize("status", ["skipped_budget", "failed"])
def test_no_level_is_shown_when_the_assessment_did_not_run(status):
    state = adaptive_state()
    state["assessment_results"] = {"assessment_format_version": 3, "assessment_status": status,
                                   "coverage_counts": {"subq1": 2, "subq2": 1}, "justification": "Not run."}
    report = write_report(state)
    assert "Evidence sufficiency: not assessed." in report and sufficiency.parse_sufficiency(report) is None
    result = verify(adaptive_inputs(state), report, report)
    assert result["evidence_sufficiency"] == {"format": 3, "level": None, "source": None}
    assert check(result, "evidence_sufficiency")["result"] == "pass"


# --- Old saved data: original wording, marked, never mapped -------------------

def format_two_adaptive(value):
    state = adaptive_state(assessment_format_version=2, evidence_sufficient=value)
    for key in ("evidence_sufficiency", "evidence_sufficiency_source"):
        del state["assessment_results"][key]
    return state


@pytest.mark.parametrize("value,wording", [(True, "Sufficient for a qualified preliminary answer"),
                                           (False, "Insufficient evidence for a qualified answer")])
def test_format_two_adaptive_state_keeps_its_wording(value, wording):
    state = format_two_adaptive(value)
    report = write_report(state)
    assert f"### Evidence sufficiency\n\n{wording}\n- The evidence answers subq1 only. [W1]" in report
    assert sufficiency.parse_sufficiency(report) is None
    inputs = adaptive_inputs(state)
    result = verify(inputs, report, report)
    assert result["integrity_passed"] is True
    assert check(result, "evidence_sufficient")["result"] == "pass"
    assert not any(c["field"] == "evidence_sufficiency" for c in result["consistency"]["rendered_values"])
    # Kept as the boolean it was: no level is derived from it (ADR-006).
    assert result["evidence_sufficiency"] == {"format": "yes_no", "value": value}
    page = render_html(adaptive_view(state, result, inputs, {}))
    assert f"<strong>Evidence sufficiency (model assessment, old yes/no format):</strong> {wording}" in page
    assert not any(f"</strong> {level.capitalize()} (" in page for level in LEVELS)


def test_old_baseline_state_keeps_its_wording():
    state = baseline_state()
    del state["synthesis_format_version"]
    del state["synthesis"]["evidence_sufficiency"]
    state["synthesis"]["evidence_sufficient"] = True
    report = render_report(state)
    assert "- Assessment: Sufficient for a qualified preliminary answer." in report
    assert sufficiency.parse_sufficiency(report) is None
    inputs = baseline_inputs(state)
    result = verify(inputs, report, report)
    assert result["integrity_passed"] is True
    assert result["evidence_sufficiency"] == {"format": "yes_no", "value": True}
    page = render_html(baseline_view(state, result, inputs, {}))
    assert ("<strong>Evidence sufficiency (model assessment, old yes/no format):</strong> "
            "Sufficient for a qualified preliminary answer") in page


def test_format_two_state_holding_a_level_is_not_read_as_format_three():
    # Only the format marker decides how the value is read.
    state = format_two_adaptive(False)
    state["assessment_results"]["evidence_sufficiency"] = "sufficient"
    report = write_report(state)
    assert "Insufficient evidence for a qualified answer" in report and line("sufficient") not in report
