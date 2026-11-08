"""Offline tests for assessment_judge.evaluate_assessment.

Place this file beside assessment_judge.py and mock_assessment_responses.json.
Run: python test_assessment_mock.py
No OpenAI calls are made.
"""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from assessment_judge import LLMAssessment, evaluate_assessment
from planner import ResearchPlan, Subquestion

FIXTURES = Path(__file__).with_name("mock_assessment_responses.json")


def make_plan():
    return ResearchPlan(
        research_question="How does remote working affect employee productivity and wellbeing?",
        reasoning="Explore productivity and wellbeing effects of remote working.",
        subquestions=[
            Subquestion(
                id="SQ1",
                question="What impact does remote working have on employee productivity?",
                search_queries=["remote work employee productivity"],
            ),
            Subquestion(
                id="SQ2",
                question="How does remote working affect employee mental health and wellbeing?",
                search_queries=["remote work employee wellbeing"],
            ),
        ],
    )


def make_publications(case):
    """Create screened-in evidence for every publication ID in the fixture."""
    ids = {
        pid
        for mapped_ids in case["publication_mappings"].values()
        for pid in mapped_ids
    }
    for proposal in case["mock_llm_response"]["proposed_subquestions"]:
        ids.update(proposal["supporting_publication_ids"])
    return [
        {
            "publication_id": pid,
            "title": f"Synthetic publication {pid}",
            "relevance_score": 3,
            "key_findings": (
                ["Remote work can affect promotion equity."]
                if pid == "P5"
                else ["Relevant findings about remote working."]
            ),
            "limitations": [],
        }
        for pid in sorted(ids)
    ]


class AssessmentMockTests(unittest.TestCase):
    def test_all_scenarios(self):
        cases = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]

        for case in cases:
            with self.subTest(scenario=case["name"]):
                llm_result = LLMAssessment.model_validate(
                    case["mock_llm_response"]
                )
                fake_response = SimpleNamespace(output_parsed=llm_result)

                # Patch the client used inside assessment_judge, not the SDK globally.
                with patch(
                    "assessment_judge.client.responses.parse",
                    return_value=fake_response,
                ) as mock_parse:
                    result = evaluate_assessment(
                        plan=make_plan(),
                        publications=make_publications(case),
                        publication_mappings=case["publication_mappings"],
                        search_history=[],
                    )

                mock_parse.assert_called_once()
                self.assertEqual(
                    result.model_dump(mode="json"),
                    case["expected_assessment_result"],
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
