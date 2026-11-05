
# Zero-shot Research Plan Generator and Revision Assistant using OpenAI's API.
1. # Imports and client initialization
from typing import Literal
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import json
from api_usage import APIUsageTracker

load_dotenv()
client = OpenAI()


# 2. STRUCTURED OUTPUT

class Subquestion(BaseModel):
    id: str
    question: str
    search_queries: list[str]


class ResearchPlan(BaseModel):
    research_question: str
    subquestions: list[Subquestion]
    reasoning: str


class PlanRevision(BaseModel):
    action: Literal["add", "replace", "split", "no_change"]
    justification: str
    target_subquestion_ids: list[str]
    proposed_subquestions: list[Subquestion]


# 3. SYSTEM PROMPTS

PLANNER_SYSTEM_PROMPT = """
You are an academic research planning assistant.

Your purpose is to support preliminary academic
literature exploration, not a comprehensive
systematic literature review.

INITIAL PLANNING

Given an overall research question:

- Break it into 3–5 focused, complementary subquestions.
- Ensure each subquestion contributes to answering
  the overall research question.
- Avoid unnecessary overlap between subquestions.
- Generate 1–3 concise academic literature search
  queries for each subquestion.
- Use terminology suitable for scholarly search
  engines such as OpenAlex.
- Include alternative terminology where useful.
- Do not assume that publications have already
  been retrieved.
- Do not invent findings or references.

PLAN REVISION

When asked to revise an existing research plan:

- Base the recommendation on the supplied retrieved
  evidence and the existing research plan.
- Consider findings identified by the evidence
  sufficiency judge.
- Preserve existing subquestions unless the evidence
  justifies changing them.
- Add a subquestion when evidence reveals an important
  research direction not covered by the plan.
- Replace a subquestion when retrieved findings justify
  a more meaningful research direction.
- Split a subquestion when the evidence reveals
  distinct research directions requiring separate
  investigation.
- Avoid introducing duplicate subquestions.
- Keep changes aligned with the overall research question.
- If the evidence does not justify a change,
  return no_change.
- Provide search queries for any proposed subquestions.

Do not treat insufficient evidence alone as a reason
to revise the research plan.
"""

# 4. FEW-SHOT EXAMPLES
PLANNER_FEW_SHOT_EXAMPLES = """
EXAMPLE 1 — INITIAL PLANNING

Research question:
How can intelligent agents improve academic literature exploration?

Expected output:
{
  "research_question": "How can intelligent agents improve academic literature exploration?",
  "subquestions": [
    {
      "id": "SQ1",
      "question": "How can intelligent agents improve academic literature retrieval?",
      "search_queries": [
        "intelligent agents scholarly information retrieval",
        "LLM agents academic literature search"
      ]
    },
    {
      "id": "SQ2",
      "question": "How can intelligent agents support relevance assessment and literature screening?",
      "search_queries": [
        "LLM agents literature relevance assessment",
        "AI agents academic literature screening"
      ]
    },
    {
      "id": "SQ3",
      "question": "How can intelligent agents support literature synthesis and sensemaking?",
      "search_queries": [
        "intelligent agents literature synthesis",
        "LLM agents scientific literature sensemaking"
      ]
    }
  ],
  "reasoning": "The subquestions cover retrieval, relevance assessment and synthesis as complementary stages of academic literature exploration."
}


EXAMPLE 2 — INITIAL PLANNING

Research question:
How can intelligent agents support personalised learning?

Expected output:
{
  "research_question": "How can intelligent agents support personalised learning?",
  "subquestions": [
    {
      "id": "SQ1",
      "question": "How can intelligent agents adapt learning content to individual learner needs?",
      "search_queries": [
        "intelligent tutoring agents adaptive learning",
        "personalised learning autonomous agents"
      ]
    },
    {
      "id": "SQ2",
      "question": "How can intelligent agents provide personalised feedback?",
      "search_queries": [
        "AI agents personalised educational feedback",
        "intelligent tutoring systems formative feedback"
      ]
    },
    {
      "id": "SQ3",
      "question": "How can the effectiveness of agent-based personalised learning be evaluated?",
      "search_queries": [
        "intelligent tutoring agents learning outcomes evaluation",
        "adaptive learning agents empirical evaluation"
      ]
    }
  ],
  "reasoning": "The subquestions address adaptation, feedback and evaluation as complementary aspects of personalised learning."
}


EXAMPLE 3 — PLAN REVISION: ADD SUBQUESTION

Existing subquestions:
SQ1: How can intelligent agents improve academic literature retrieval?
SQ2: How can intelligent agents evaluate publication relevance?

New evidence:
Retrieved publications describe agent-supported
sensemaking across collections of scientific papers,
including identifying relationships between findings.

Revision reason:
The evidence reveals a potentially important research
direction not represented in the existing plan.

Expected output:
{
  "action": "add",
  "justification": "The evidence introduces literature sensemaking as a distinct contribution beyond retrieval and relevance assessment.",
  "target_subquestion_ids": [],
  "proposed_subquestions": [
    {
      "id": "SQ3",
      "question": "How can intelligent agents support sensemaking across academic publications?",
      "search_queries": [
        "intelligent agents scientific literature sensemaking",
        "LLM agents cross-document research exploration"
      ]
    }
  ]
}


EXAMPLE 4 — PLAN REVISION: NO CHANGE

Existing subquestions:
SQ1: How can intelligent agents improve academic literature retrieval?
SQ2: How can intelligent agents evaluate publication relevance?

New evidence:
Retrieved publications describe query expansion,
iterative retrieval and relevance feedback.

Revision reason:
Additional evidence is needed to evaluate retrieval
effectiveness.

Expected output:
{
  "action": "no_change",
  "justification": "The findings remain within the existing retrieval and relevance assessment subquestions. Additional retrieval may strengthen the evidence without requiring a plan change.",
  "target_subquestion_ids": [],
  "proposed_subquestions": []
}
"""

# 5. INITIAL PLAN FUNCTION

def create_research_plan(
    research_question: str,
    tracker: APIUsageTracker | None = None,
) -> ResearchPlan:
    user_prompt = f"""
Create a research plan for this exact research question:

{research_question}

IMPORTANT:
- The research question above is the ONLY topic to plan for.
- Examples demonstrate output format and reasoning style, not topics to reuse.
- Every subquestion must directly support the research question.
- Do not substitute another research domain.
- Preserve the original research question exactly in your output.
"""

    if tracker is not None:
        tracker.check_budget()

    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {
                "role": "system",
                "content": PLANNER_SYSTEM_PROMPT + "\n\n" + PLANNER_FEW_SHOT_EXAMPLES,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        text_format=ResearchPlan,
        temperature=0,
    )

    if tracker is not None:
        tracker.record_openai_response(response)

    plan = response.output_parsed
    if plan is None:
        raise ValueError("Planner returned no structured research plan.")
    if plan.research_question.strip() != research_question.strip():
        raise ValueError("Planner returned a plan for a different research question.")
    return plan


# 6. PLAN REVISION FUNCTION

def revise_research_plan(
    current_plan: ResearchPlan,
    evidence: list[dict],
    revision_reason: str,
    tracker: APIUsageTracker | None = None,
) -> PlanRevision:
    if tracker is not None:
        tracker.check_budget()

    user_prompt = f"""
Current research plan:
{current_plan.model_dump_json(indent=2)}

Retrieved evidence:
{json.dumps(evidence, indent=2, ensure_ascii=False)}

Reason for considering revision:
{revision_reason}

Determine whether the research plan should change.
Return a structured revision proposal.
"""

    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {
                "role": "system",
                "content": PLANNER_SYSTEM_PROMPT + "\n\n" + PLANNER_FEW_SHOT_EXAMPLES,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        text_format=PlanRevision,
        temperature=0,
    )

    if tracker is not None:
        tracker.record_openai_response(response)

    revision = response.output_parsed
    if revision is None:
        raise ValueError("Planner returned no structured plan revision.")
    return revision
