"""Planner for preliminary academic literature exploration.

Initial mode creates a fixed set of subquestions, generates search queries,
and maps each query to its target subquestion(s).

Requery mode preserves the original subquestions and generates new,
targeted search queries for undercovered subquestions, maintaining
explicit query-to-subquestion mappings.

These mappings guide retrieval and support subsequent evidence coverage
assessment.
"""
import json
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, create_model

from agent.api_usage import APIUsageTracker

load_dotenv()
client = OpenAI()


class Subquestion(BaseModel):
    id: str
    question: str


class SearchQuery(BaseModel):
    query: str
    subquestion_ids: list[str]


class ResearchPlan(BaseModel):
    research_question: str
    subquestions: list[Subquestion]
    search_queries: list[SearchQuery]
    reasoning: str


class PlannerRequest(BaseModel):
    original_rq: str
    mode: Literal["initial", "requery"]
    targets: list[str] = Field(default_factory=list)
    existing_subquestions: list[Subquestion] = Field(default_factory=list)
    queries_already_run: list[SearchQuery] = Field(default_factory=list)


PLANNER_SYSTEM_PROMPT = """You plan searches for PRELIMINARY academic literature
exploration, not a systematic review. The original research question (RQ) is fixed.

INITIAL mode:
- Create 3–4 focused, complementary subquestions relevant to the original RQ.
- Produce exactly one search query mapping per subquestion (a query may also map to
  several subquestions). Use concise, scholarly OpenAlex search terminology.

REQUERY mode:
- Copy all existing subquestions EXACTLY, preserving IDs and wording.
- Generate exactly one new search query per targeted subquestion ID.
  Shared queries are allowed.
- Map each new query ONLY to relevant IDs in targets.
- Use queries_already_run to avoid duplicate searches.
  Try meaningful alternate terminology, synonyms, or related scholarly concepts.
- Do not invent or revise subquestions.

In both modes, return the same ResearchPlan schema, including the original
RQ and existing subquestions exactly.

QUERY-TO-SUBQUESTION MAPPING:
- Every search query MUST include a non-empty subquestion_ids array.
- Each ID must match an existing subquestion ID exactly.
- Include only subquestions that the query is intended to address.
- Every targeted subquestion must be covered by at least one query.
- Do not create duplicate query entries when one query targets multiple subquestions.

"""


def _query_key(value: str) -> str:
    return " ".join(value.casefold().split())


class RequeryTargetQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    subquestion_id: str
    query: str


def _requery_response_format(request: PlannerRequest) -> type[ResearchPlan]:
    """Require one query slot per target at the API response boundary."""
    slots = {}
    for index, target in enumerate(request.targets, 1):
        target_format = create_model(
            f'RequeryTarget{index}', __base__=RequeryTargetQuery,
            subquestion_id=(Literal[target], ...),
        )
        slots[f'target_{index}'] = (target_format, ...)
    queries_format = create_model('RequeryQueries', __config__=ConfigDict(extra='forbid'), **slots)
    return create_model(
        'ResearchPlan', __base__=ResearchPlan,
        search_queries=(queries_format, ...),
    )


def _decode_requery_response(plan: ResearchPlan) -> ResearchPlan:
    if not isinstance(plan.search_queries, BaseModel):
        return plan
    # Identical text chosen for different targets represents one shared search.
    # Each target still appears exactly once; no excess queries are discarded.
    by_query = {}
    for name in type(plan.search_queries).model_fields:
        item = getattr(plan.search_queries, name)
        key = _query_key(item.query)
        if key not in by_query:
            by_query[key] = SearchQuery(query=item.query.strip(), subquestion_ids=[])
        by_query[key].subquestion_ids.append(item.subquestion_id)
    return ResearchPlan(
        research_question=plan.research_question, subquestions=plan.subquestions,
        search_queries=list(by_query.values()), reasoning=plan.reasoning,
    )


def _canonicalise_query_ids(plan: ResearchPlan) -> ResearchPlan:
    """Resolve unambiguous case/whitespace variants to declared IDs."""
    declared = {sq.id for sq in plan.subquestions}
    matches: dict[str, list[str]] = {}
    for sqid in declared:
        matches.setdefault(sqid.strip().casefold(), []).append(sqid)
    queries = []
    for query in plan.search_queries:
        ids = []
        for sqid in query.subquestion_ids:
            candidates = matches.get(sqid.strip().casefold(), [])
            ids.append(candidates[0] if sqid not in declared and len(candidates) == 1 else sqid)
        queries.append(query.model_copy(update={"subquestion_ids": ids}))
    return plan.model_copy(update={"search_queries": queries})


def _validate_query_mapping(
    subquestions: list[Subquestion],
    queries: list[SearchQuery],
    targets: list[str] | None = None,
    previous_queries: list[SearchQuery] | None = None,
) -> None:
    ids = [sq.id for sq in subquestions]
    if len(ids) != len(set(ids)) or any(not sq.id.strip() or not sq.question.strip() for sq in subquestions):
        raise ValueError("Subquestions must have unique, nonempty IDs and questions.")
    allowed = set(ids)
    required = set(ids) if targets is None else set(targets)
    if not required.issubset(allowed):
        raise ValueError("Target contains an unknown subquestion ID.")
    if targets is not None and len(targets) != len(required):
        raise ValueError("Duplicate target subquestion IDs.")
    counts = {sqid: 0 for sqid in required}
    seen = set()
    previous = {_query_key(q.query) for q in (previous_queries or [])}
    for entry in queries:
        key = _query_key(entry.query)
        if not key or key in seen or key in previous:
            raise ValueError("Empty, duplicate, or previously executed search query.")
        seen.add(key)
        if not entry.subquestion_ids or len(entry.subquestion_ids) != len(set(entry.subquestion_ids)):
            raise ValueError("Each query needs unique, nonempty subquestion IDs.")
        for sqid in entry.subquestion_ids:
            if sqid not in required:
                raise ValueError(f"Query targets non-requested or unknown subquestion: {sqid}")
            counts[sqid] += 1
    if any(count != 1 for count in counts.values()):
        raise ValueError(f"Exactly one query mapping required per target: {counts}")


def plan_research(request: PlannerRequest, tracker: APIUsageTracker | None = None) -> ResearchPlan:
    """Use one LLM interface and one output schema for initial and requery."""
    if not request.original_rq.strip():
        raise ValueError("Research question cannot be empty.")
    if request.mode == "initial":
        if request.targets or request.existing_subquestions or request.queries_already_run:
            raise ValueError("Initial planning requires empty targets, subquestions and history.")
    else:
        if not request.existing_subquestions or not request.targets:
            raise ValueError("Requery requires existing subquestions and target IDs.")
        _validate_query_mapping(request.existing_subquestions, [], targets=[])  # validate IDs
        valid_ids = {sq.id for sq in request.existing_subquestions}
        if len(request.targets) != len(set(request.targets)) or not set(request.targets) <= valid_ids:
            raise ValueError("Requery targets must be unique existing subquestion IDs.")
    if tracker is not None:
        tracker.check_budget()
    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(request.model_dump(), ensure_ascii=False)},
        ],
        text_format=ResearchPlan if request.mode == 'initial' else _requery_response_format(request),
        temperature=0,
    )
    if tracker is not None:
        tracker.record_openai_response(response)
    plan = response.output_parsed
    if plan is None:
        raise ValueError("Planner returned no structured research plan.")
    if request.mode == 'requery':
        plan = _decode_requery_response(plan)
    if plan.research_question != request.original_rq:
        raise ValueError("Planner changed the original research question.")
    plan = _canonicalise_query_ids(plan)
    if request.mode == "initial":
        if not 3 <= len(plan.subquestions) <= 4:
            raise ValueError("Initial plan must contain 3–4 subquestions.")
        _validate_query_mapping(plan.subquestions, plan.search_queries)
    else:
        if plan.subquestions != request.existing_subquestions:
            raise ValueError("Requery must preserve all existing subquestions exactly.")
        _validate_query_mapping(
            plan.subquestions, plan.search_queries,
            targets=request.targets, previous_queries=request.queries_already_run,
        )
    return plan


def create_research_plan(
    research_question: str, tracker: APIUsageTracker | None = None
) -> ResearchPlan:
    """Backwards-compatible entry point for the current Controller's initial call."""
    return plan_research(
        PlannerRequest(original_rq=research_question, mode="initial"), tracker=tracker
    )
