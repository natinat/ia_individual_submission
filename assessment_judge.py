"""Research-level assessment: deterministic coverage + LLM planning/search suggestions.

The controller will later own loop routing and persistent evidence state.
"""
import json
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

from api_usage import APIUsageTracker
from planner import ResearchPlan

load_dotenv()
client = OpenAI()
MIN_MAPPED_PUBLICATIONS = 2


class ProposedSubquestion(BaseModel):
    question: str
    justification: str
    supporting_publication_ids: list[str]


class SearchRefinement(BaseModel):
    subquestion_id: str
    suggested_search_queries: list[str]


class LLMAssessment(BaseModel):
    """Only semantic work delegated to the LLM."""
    plan_justification: str
    synthesised_findings_gaps: str
    proposed_subquestions: list[ProposedSubquestion]
    search_refinements: list[SearchRefinement]


class AssessmentResult(BaseModel):
    decision: Literal["refine_search", "revise_plan", "stop"]
    justification: str
    synthesised_findings_gaps: str
    revise_search: bool
    review_plan: bool
    coverage_counts: dict[str, int]
    subquestions_needing_search: list[str]
    suggested_search_queries: list[SearchRefinement]
    proposed_subquestions: list[ProposedSubquestion]
    # A single decision is a routing label; both types of work may coexist.


ASSESSMENT_INSTRUCTIONS = """You support PRELIMINARY academic literature exploration.
The controller has already determined which subquestions need more mapped publications.
Do NOT recalculate coverage, score sufficiency, or decide when to stop.

First synthesise the main findings and limitations across the supplied
publications, distinguishing evidence gaps within existing subquestions
from genuinely new research directions. Ground the synthesis in the
provided evidence; do not claim that missing retrieved evidence proves
a gap in the wider literature. Return this concise synthesis in
synthesised_findings_gaps.

Task A: Inspect the supplied screened publications' key findings, including
unmapped papers. Identify important, evidence-supported research directions
that cannot reasonably be addressed by ANY existing subquestion. A finding
that fits an existing subquestion is NOT a reason to add another question.
Propose only additions, not replacements or paraphrases. Each proposal must
cite supplied publication IDs. If no genuinely new direction exists, return
an empty proposed_subquestions list. Explain the plan conclusion briefly.

When synthesising findings for each existing subquestion, distinguish
direct evidence from indirect or contextual evidence.

Check whether each publication actually investigates the comparison,
population, intervention, or outcome specified in the subquestion.

Where a publication addresses only part of a subquestion, explicitly
identify that limitation in synthesised_findings_gaps.

Do not generalise findings beyond the comparisons or outcomes
actually investigated.

These limitations should inform the synthesis but must not
independently trigger additional retrieval when the deterministic
coverage threshold has been met.

Task B: For EACH subquestion listed in subquestions_needing_search, suggest
1-3 targeted, nonduplicative search queries. Consider the subquestion text,
existing findings, and previous queries to avoid simply repeating searches.
Do NOT generate refinements for subquestions not on that list. If the list is
empty, return an empty search_refinements list.

Do not invent publication IDs or findings. Do not use evidence scarcity as
justification for expanding the plan; that is a retrieval problem.

EXAMPLE — INDIRECT EVIDENCE AND QUALIFIED SYNTHESIS

Research question:
How do digital learning tools affect student achievement and engagement?

Existing subquestion:
SQ2: How does adaptive learning compare with traditional classroom
instruction in terms of achievement and engagement?

Mapped publications:
P01: Compares adaptive learning with traditional classroom instruction.
Finds improved engagement but mixed achievement outcomes.

P02: Compares adaptive learning with self-paced online learning.
Finds improved achievement and engagement.

Coverage:
SQ2 = 2 mapped publications (minimum threshold met).

Expected assessment:
- Do not request additional searches solely because the evidence is
  mixed or one study uses a different comparator.
- Explicitly distinguish direct comparative evidence (P01) from
  indirect evidence (P02).
- Synthesise the results cautiously: adaptive learning may improve
  engagement, but its comparative effect on achievement remains
  uncertain.
- Do not claim that both publications directly compare adaptive
  learning with traditional classroom instruction.
- Do not propose a new subquestion merely because of this limitation.
- If no genuinely new direction exists, return no plan additions.
"""


def evaluate_assessment(
    plan: ResearchPlan,
    publications: list[dict],
    publication_mappings: dict[str, list[str]],
    search_history: list[dict],
    tracker: APIUsageTracker | None = None,
) -> AssessmentResult:
    """Assess the whole research question in one LLM call; route deterministically.

    Assumes publications have already passed screening (relevance >= 3).
    Preserves the earlier call signature; controller integration is separate.
    """
    ids = [sq.id for sq in plan.subquestions]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate subquestion IDs")
    unknown = set(publication_mappings) - set(ids)
    if unknown:
        raise ValueError(f"Unknown mapped subquestion IDs: {sorted(unknown)}")

    by_id = {p["publication_id"]: p for p in publications}
    if len(by_id) != len(publications):
        raise ValueError("Duplicate publication IDs")
    for p in publications:
        score = p.get("relevance_score")
        if score is not None and score < 3:
            raise ValueError(f"Unfiltered publication: {p['publication_id']}")

    coverage = {}
    for sqid in ids:
        mapped = publication_mappings.get(sqid, [])
        missing = set(mapped) - set(by_id)
        if missing:
            raise ValueError(f"Unknown publication IDs for {sqid}: {sorted(missing)}")
        coverage[sqid] = len(set(mapped))
    needs_search = [sqid for sqid in ids if coverage[sqid] < MIN_MAPPED_PUBLICATIONS]

    context = {
        "research_question": plan.research_question,
        "plan_reasoning": plan.reasoning,
        "existing_subquestions": [{"id": sq.id, "question": sq.question} for sq in plan.subquestions],
        "coverage_counts": coverage,
        "subquestions_needing_search": needs_search,
        "search_history": [r for r in search_history if r.get("subquestion_id") in needs_search],
        "publication_mappings": publication_mappings,
        "publications": [
            {"publication_id": p["publication_id"], "title": p.get("title"),
             "key_findings": p.get("key_findings", []), "limitations": p.get("limitations", [])}
            for p in publications
        ],
    }

    if tracker is not None:
        tracker.check_budget()
    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {"role": "system", "content": ASSESSMENT_INSTRUCTIONS},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ],
        text_format=LLMAssessment,
        temperature=0,
    )
    if tracker is not None:
        tracker.record_openai_response(response)
    llm = response.output_parsed
    if llm is None:
        raise ValueError("Assessment judge returned no parsed result")

    actual_refinements = [r.subquestion_id for r in llm.search_refinements]
    if len(actual_refinements) != len(set(actual_refinements)) or set(actual_refinements) != set(needs_search):
        raise ValueError(f"Search refinement IDs mismatch: expected {needs_search}, got {actual_refinements}")
    for item in llm.search_refinements:
        if not 1 <= len(item.suggested_search_queries) <= 3 or not all(q.strip() for q in item.suggested_search_queries):
            raise ValueError(f"Expected 1-3 nonempty queries for {item.subquestion_id}")
    for item in llm.proposed_subquestions:
        if not item.question.strip() or not item.supporting_publication_ids:
            raise ValueError("New subquestion needs a question and supporting publication IDs")
        if set(item.supporting_publication_ids) - set(by_id):
            raise ValueError(f"Unknown supporting publication ID in proposal: {item.question}")

    # Priority for a single routing decision: plan expansion, then retrieval, then stop.
    # Pending refinements are returned even when revise_plan takes priority.
    if llm.proposed_subquestions:
        decision = "revise_plan"
    elif needs_search:
        decision = "refine_search"
    else:
        decision = "stop"

    return AssessmentResult(
        decision=decision,
        justification=llm.plan_justification,
        synthesised_findings_gaps=llm.synthesised_findings_gaps,
        revise_search=bool(needs_search),
        review_plan=bool(llm.proposed_subquestions),
        coverage_counts=coverage,
        subquestions_needing_search=needs_search,
        suggested_search_queries=llm.search_refinements,
        proposed_subquestions=llm.proposed_subquestions,
    )
