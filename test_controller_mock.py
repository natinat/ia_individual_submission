"""Offline controller integration tests. Run: python -m unittest -v test_controller_mock.py

Requires your project's controller.py, assessment_judge.py and planner.py.
All OpenAI/OpenAlex calls are mocked. Uses mock_assessment_responses.json.
"""
import copy
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from assessment_judge import AssessmentResult
from controller import ResearchController

CASES = {
    item["name"]: item
    for item in json.loads(
        Path(__file__).with_name("mock_assessment_responses.json").read_text(encoding="utf-8")
    )["cases"]
}


def assessment(name):
    return AssessmentResult.model_validate(CASES[name]["expected_assessment_result"])


def state_for(name):
    mappings = copy.deepcopy(CASES[name]["publication_mappings"])
    ids = set(pid for values in mappings.values() for pid in values)
    for proposal in CASES[name]["mock_llm_response"]["proposed_subquestions"]:
        ids.update(proposal["supporting_publication_ids"])
    return {
        "research_question": "How does remote working affect employee productivity and wellbeing?",
        "plan": {
            "research_question": "How does remote working affect employee productivity and wellbeing?",
            "reasoning": "Explore productivity and wellbeing effects.",
            "subquestions": [
                {"id": "SQ1", "question": "What impact does remote working have on employee productivity?",
                 "search_queries": ["remote work employee productivity"]},
                {"id": "SQ2", "question": "How does remote working affect employee mental health and wellbeing?",
                 "search_queries": ["remote work employee wellbeing"]},
            ],
        },
        "plan_history": [],
        "publication_mappings": mappings,
        "publications": [
            {"publication_id": pid, "title": f"Publication {pid}",
             "relevance_score": 3, "key_findings": ["Synthetic finding"],
             "limitations": []}
            for pid in sorted(ids)
        ],
        "mapping_assessed_ids": sorted(ids),
        "search_history": [],
        "pending_search_queries": [],
        "assessment_results": {},
        "coverage_percentage": 0.0,
        "execution": {"iteration": 0, "status": "running"},
    }


class ControllerMockTests(unittest.TestCase):
    def setUp(self):
        self.controller = ResearchController()

    def test_refine_only_queues_undercovered_question(self):
        state = state_for("refine_search")
        result = assessment("refine_search")
        self.controller.handle_search_refinement(state, result)
        self.assertTrue(state["pending_search_queries"])
        self.assertEqual(
            {q["subquestion_id"] for q in state["pending_search_queries"]},
            {"SQ2"},
        )
        self.assertEqual(state["publication_mappings"], CASES["refine_search"]["publication_mappings"])

    def test_stop_has_no_pending_work(self):
        state = state_for("stop")
        result = assessment("stop")
        self.assertEqual(result.decision, "stop")
        self.assertFalse(result.subquestions_needing_search)
        self.assertFalse(result.proposed_subquestions)
        self.assertEqual(state["pending_search_queries"], [])

    def _fake_revision(self):
        # Simulates planner output: a new SQ3 with one initial search query.
        return SimpleNamespace(
            action="add",
            target_subquestion_ids=[],
            proposed_subquestions=[
                SimpleNamespace(model_dump=lambda: {
                    "id": "SQ3",
                    "question": "How does remote working affect career progression and promotion equity?",
                    "search_queries": ["remote working promotion equity"],
                })
            ],
        )

    def _fake_screening(self, **kwargs):
        # Existing papers are checked for mapping to SQ3 only.
        self.assertEqual([sq["id"] for sq in kwargs["subquestions"]], ["SQ3"])
        return SimpleNamespace(results=[
            SimpleNamespace(
                publication_id=p["publication_id"],
                relevance_score=3,
                mapped_subquestion_ids=["SQ3"] if p["publication_id"] == "P5" else [],
            )
            for p in kwargs["publications"]
        ])

    def _check_revision(self, name):
        state = state_for(name)
        old_mappings = copy.deepcopy(state["publication_mappings"])
        old_pubs = copy.deepcopy(state["publications"])
        old_scores = {p["publication_id"]: p["relevance_score"] for p in old_pubs}
        result = assessment(name)

        with patch("controller.revise_research_plan", return_value=self._fake_revision()) as planner, \
             patch("controller.evaluate_screening_batch", side_effect=self._fake_screening) as screening:
            self.controller.handle_plan_revision(state, result)

        planner.assert_called_once()
        screening.assert_called()
        self.assertEqual(len(state["plan"]["subquestions"]), 3)
        for sqid, mapped in old_mappings.items():
            self.assertEqual(state["publication_mappings"][sqid], mapped)
        self.assertEqual(state["publication_mappings"]["SQ3"], ["P5"])
        self.assertEqual(state["publications"], old_pubs)
        self.assertEqual(
            {p["publication_id"]: p["relevance_score"] for p in state["publications"]},
            old_scores,
        )
        self.assertIn("SQ3", {q["subquestion_id"] for q in state["pending_search_queries"]})
        return state, result

    def test_revise_preserves_existing_evidence(self):
        self._check_revision("revise_plan")

    def test_combined_revision_and_refinement(self):
        state, result = self._check_revision("combined_revision_and_refinement")
        self.controller.handle_search_refinement(state, result)
        queued = {q["subquestion_id"] for q in state["pending_search_queries"]}
        self.assertIn("SQ2", queued)
        self.assertIn("SQ3", queued)  # New question must not lose its initial search.
        self.assertNotIn("SQ1", queued)


if __name__ == "__main__":
    unittest.main(verbosity=2)
