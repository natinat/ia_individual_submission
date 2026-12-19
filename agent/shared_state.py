
# Shared state models for the research process, including search records, publications, execution state, and overall research state.
from typing import Any, Literal
from pydantic import BaseModel, Field


class SearchRecord(BaseModel):
    query: str
    subquestion_id: str  # Legacy primary ID; retained for current Controller compatibility.
    subquestion_ids: list[str] = Field(default_factory=list)
    iteration: int
    results_count: int = 0


class Publication(BaseModel):
    publication_id: str
    title: str
    abstract: str = ""
    authors: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    doi: str | None = None
    # Kept for the verifier's venue comparison with Crossref, as in the baseline (ADR-004, R-017).
    venue: str | None = None
    work_type: str | None = None
    cited_by_count: int | None = None
    relevance_score: int | None = None
    relevance_justification: str | None = None
    key_findings: list[str] = Field(default_factory=list)
    gaps_by_subquestion: dict[str, list[str]] = Field(default_factory=dict)
    retrieved_for_subquestion_ids: list[str] = Field(default_factory=list)


class UsageRecord(BaseModel):
    """One API attempt (R-012). Token fields are None when the SDK did not report them."""
    component: str
    iteration: int | None = None
    model: str | None = None
    attempt: int = 1
    status: str = "ok"
    reason: str | None = None
    latency_seconds: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    cached_input_tokens: int | None = None
    reasoning_tokens: int | None = None
    request_bytes: int | None = None
    estimated_tokens: int | None = None
    budgeted: bool = True
    usage_estimated: bool = False


class ExecutionState(BaseModel):
    iteration: int = 0
    # Recorded so the report can say "after 2 of 3 iterations" from the state alone.
    max_iterations: int | None = None
    # api_calls, tokens_used and api_latency_seconds are derived from usage_ledger
    # by APIUsageTracker; the names are kept so saved states stay compatible.
    api_calls: int = 0
    tokens_used: int = 0
    runtime_seconds: float = 0.0
    api_latency_seconds: float = 0.0
    usage_ledger: list[UsageRecord] = Field(default_factory=list)
    usage_summary: dict[str, Any] = Field(default_factory=dict)
    unresolved_subquestion_ids: list[str] = Field(default_factory=list)

    status: Literal[
        "not_started",
        "running",
        "evidence_sufficient",
        "coverage_met",
        "operational_limit_reached",
        # The reserve stopped searching so the final assessment stays affordable (ADR-002).
        "stopped_for_assessment_reserve",
        "no_new_queries",
        "failed",
    ] = "not_started"


class BudgetReserve(BaseModel):
    """What the assessment reserve decided and why (ADR-002, R-001)."""
    reserve_enabled: bool | None = None
    startup_estimate_tokens: int | None = None
    startup_estimate_calls: int | None = None
    warnings: list[str] = Field(default_factory=list)
    # One entry per reserve check: the step, what it needed, what remained, the decision.
    checks: list[dict[str, Any]] = Field(default_factory=list)
    stopped_retrieval: bool = False
    final_max_output_tokens: int | None = None
    assessment_estimate_tokens: int | None = None
    assessment_actual_tokens: int | None = None
    assessment_usage_estimated: bool | None = None


class ResearchState(BaseModel):
    research_question: str = ""

    # Planner output
    plan: dict[str, Any] = Field(default_factory=dict)
    plan_history: list[dict[str, Any]] = Field(
        default_factory=list
    )

    # Retrieval: each pending query may target multiple subquestion IDs.
    pending_search_queries: list[dict[str, Any]] = Field(
        default_factory=list
    )
    search_history: list[SearchRecord] = Field(
        default_factory=list
    )
    publications: list[Publication] = Field(
        default_factory=list
    )

    # Evaluation
    publication_mappings: dict[str, list[str]] = Field(
        default_factory=dict
    )
    assessment_results: dict[str, Any] = Field(
        default_factory=dict
    )
    retrieval_diagnostics: dict[str, dict[str, Any]] = Field(default_factory=dict)
    budget_reserve: BudgetReserve = Field(default_factory=BudgetReserve)

    # Reporting and verification (ADR-004). The evidence set is the publications
    # given to the final assessment, stored so the verifier never re-derives it.
    assessment_evidence_ids: list[str] = Field(default_factory=list)
    # How they were chosen: at most the cap, by relevance score (ADR-003).
    # None in states saved before the cap.
    assessment_selection: dict[str, Any] | None = None
    # The records as supplied to that call; citation integrity compares the
    # saved records with them. None until the call is prepared.
    synthesis_evidence: list[dict[str, Any]] | None = None
    draft_report: str | None = None
    verification_results: dict[str, Any] | None = None
    final_report: str | None = None
    report_files: dict[str, str] = Field(default_factory=dict)
    human_review_path: str | None = None

    # Execution tracking
    execution: ExecutionState = Field(
        default_factory=ExecutionState
    )

    mapping_assessed_ids: list[str] = Field(default_factory=list)
