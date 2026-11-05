
# Zero-shot Sufficiency judge for academic publications using OpenAI's API.

# 1. Imports and client initialization
from typing import Literal
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
from api_usage import APIUsageTracker

load_dotenv()
client = OpenAI()

# 2. Structured output definitions
class EvidenceGap(BaseModel):
    gap: str
    explanation: str


class PublicationSummary(BaseModel):
    publication_id: str
    summary: str


class SufficiencyResult(BaseModel):
    sufficiency_score: Literal[0, 1, 2]
    justification: str
    unresolved_gaps: list[EvidenceGap]
    publication_summaries: list[PublicationSummary]
    recommended_action: Literal[
        "refine_search",
        "revise_plan",
        "stop"
    ]
    suggested_search_queries: list[str]
    suggested_subquestion_revision: str | None
    action_reasoning: str



# 3. LLM instructions
EVIDENCE_METADATA_INSTRUCTIONS = """
You are evaluating whether the retrieved publications
provide sufficient evidence to address a research
subquestion within the overall research question.

Base your assessment only on the supplied publication
titles, abstracts, metadata, relevance scores,
coverage information and retrieval history.

The objective is preliminary academic literature
exploration, not a comprehensive systematic review.


1. RECENCY

- Assess whether the evidence is sufficiently recent
  for the specific subquestion.
- Distinguish foundational research from topics
  requiring recent empirical evidence.
- Identify gaps in recent evidence when relevant.
- Do not apply a universal publication-year cutoff.


2. CITATION CONTEXT

- Consider citation counts as contextual information,
  not as direct indicators of evidence quality.
- Account qualitatively for publication age.
- Do not penalise recent publications for having
  few citations.
- Do not infer relative scholarly impact or citation
  percentiles without appropriate comparison data.


3. RELEVANCE AND EVIDENCE SUFFICIENCY

- Consider the relevance scores assigned by the
  relevance judge (1–5 scale):
  3 = moderately relevant
  4 = highly relevant
  5 = directly relevant.
- These scores reflect relevance to the overall
  research question, not necessarily to the
  specific subquestion.
- Assess each publication's contribution to the
  current subquestion using its title and abstract.
- Consider whether the most important aspects of
  the subquestion are supported by relevant evidence.
- Do not treat relevance scores, citation counts
  or publication quantity as direct measures of
  evidence quality or sufficiency.
- Consider the supplied coverage information,
  but do not recalculate numerical coverage.
- Identify specific unresolved evidence gaps,
  including missing perspectives, methods,
  empirical findings or recent developments.
- Distinguish gaps in the retrieved evidence
  from gaps in the wider scientific literature.
- Identify specific unresolved evidence gaps,
  including missing perspectives, methods,
  empirical findings or recent developments.
- Distinguish gaps in the retrieved evidence
  from gaps in the wider scientific literature.
- Identify only evidence gaps that materially affect
  the ability to address the subquestion at the
  intended preliminary exploration level.
- Do not introduce additional research objectives
  solely to justify further retrieval.


4. SUFFICIENCY SCORING

Assign one sufficiency score per subquestion:

0 = Insufficient:
The available publications do not meaningfully
address the subquestion, or substantial gaps
prevent a useful preliminary assessment.

1 = Partially sufficient:
The publications provide meaningful evidence,
but important gaps remain that could materially
improve the preliminary assessment.

2 = Sufficient:
The publications provide adequate, relevant
and appropriately current evidence for a useful
preliminary assessment. Further retrieval is
not essential for the current scope.

A score of 2 does not imply comprehensive
coverage or scientific consensus.


5. RECOMMENDED ACTION

Recommend exactly one action:

refine_search:
Recommend when the subquestion is clear and
appropriately scoped, but important evidence
gaps remain.

When recommending refine_search:
- Identify the gaps to address.
- Suggest 1–3 targeted search queries.
- Consider alternative terminology, narrower
  focus or missing research perspectives.
- Explain how the queries could address the gaps.
- Avoid repeating previously unsuccessful queries
  without meaningful changes.


revise_plan:
Recommend when the subquestion itself requires
reformulation rather than additional retrieval.

Examples:
- The subquestion is too broad or ambiguous.
- It combines distinct research objectives.
- It is poorly aligned with the overall
  research question.
- Repeated retrieval attempts have failed,
  and the retrieval history suggests a
  specific problem with the subquestion's scope
  or formulation.

revise_plan:
Recommend when findings in the retrieved publications
indicate that the research plan should be updated.

Examples:
- The evidence reveals an important research dimension
  not adequately represented by the existing subquestions.
- The findings suggest that an existing subquestion
  should be replaced or reformulated to reflect
  a more meaningful research direction.
- The evidence reveals distinct research directions
  that warrant separate subquestions.

When recommending revise_plan:
- Identify the specific findings that justify
  changing the research plan.
- Explain why refining the search within the
  existing subquestion would not be sufficient.
- Suggest a concrete new, revised or replacement
  subquestion.
- Ensure the proposed change remains aligned
  with the overall research question.

Do not recommend revise_plan solely because
evidence is insufficient or few publications
were retrieved.


stop:
Recommend when the subquestion is appropriately
formulated and sufficient evidence is available
for preliminary academic literature exploration.

A stop recommendation does not imply that
the literature has been comprehensively reviewed.


6. DECISION RULES
- Evaluate the evidence available for the
  current subquestion.
- Determine whether the retrieved findings
  reveal a significant new research direction
  requiring a change to the research plan.
- Recommend revise_plan only when a specific
  finding supports that change.
- Otherwise, if evidence is sufficient for
  preliminary exploration, recommend stop.
- Otherwise, recommend refine_search.
- Do not recommend revise_plan simply because
  the initial subquestion is broad or ambiguous.
- Base recommendations on research needs,
  not operational constraints.

The Python controller makes the final decision
based on the judge's recommendation and
operational limits, including API calls,
iterations and token budgets.


7. OUTPUT REQUIREMENTS

Return:
- Sufficiency score (0–2)
- Brief justification grounded in the evidence
- Specific unresolved evidence gaps
- Brief abstract-based publication summaries
- Recommended action
- Reasoning for the recommendation
- 1–3 suggested search queries when refining search
- Suggested subquestion reformulation when
  revising the plan
- When the action is not refine_search, return an
  empty list for suggested_search_queries.
- When the action is not revise_plan, return null
  for suggested_subquestion_revision.

Do not invent publication findings, missing studies
or unsupported conclusions.
"""

# 4. Function that calls the LLM
def evaluate_sufficiency(
    research_question: str,
    subquestion: str,
    coverage_percentage: float,
    publications: list[dict],
    retrieval_history: str = "No previous retrieval history provided.",
    tracker: APIUsageTracker | None = None,
) -> SufficiencyResult:

    import json

    user_prompt = f"""
Research question:
{research_question}

Subquestion:
{subquestion}

Overall subquestion coverage:
{coverage_percentage}%

Supporting publications:
{json.dumps(publications, indent=2, ensure_ascii=False)}

Retrieval history:
{retrieval_history}

Evaluate the sufficiency of the available evidence
for this subquestion.
"""
    if tracker is not None:
        tracker.check_budget()
    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {
                "role": "system",
                "content": EVIDENCE_METADATA_INSTRUCTIONS,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        text_format=SufficiencyResult,
        temperature=0,
    )
    if tracker is not None:
        tracker.record_openai_response(response)
    return response.output_parsed