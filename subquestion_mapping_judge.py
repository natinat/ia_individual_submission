
# Few-shot subquestion mapping judge for academic publications

from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import json
from api_usage import APIUsageTracker

load_dotenv()
client = OpenAI()


# 1. STRUCTURED OUTPUT

class SubquestionMappingResult(BaseModel):
    publication_id: str
    mapped_subquestion_ids: list[str]
    justification: str


# 2. SYSTEM PROMPT

MAPPING_SYSTEM_PROMPT = """
You are an academic literature mapping assistant.

Your task is to determine which research subquestions
are supported by a retrieved academic publication.

The purpose is preliminary academic literature
exploration, not a comprehensive systematic review.

MAPPING RULES

- Evaluate the publication against every supplied
  subquestion.
- Base your assessment only on the publication's
  title and abstract.
- Map a publication only when its content provides
  identifiable support for a subquestion.
- Do not map based solely on shared terminology.
- A publication may support multiple subquestions.
- A publication may support none of the subquestions.
- Do not force a mapping.
- Consider the actual research focus, methods
  and findings described in the abstract.
- Do not invent findings or information not
  present in the supplied text.
  - Distinguish between a publication's general relevance
  to the research topic and its direct contribution
  to a specific subquestion.
- Map a publication only when the title or abstract
  provides explicit evidence addressing the subquestion.
- Do not infer support for relevance assessment merely
  because a publication discusses information retrieval.
- When uncertain whether a publication supports a
  subquestion, leave that subquestion unmapped.

RELEVANCE

- The publication has already been assessed as
  relevant to the overall research question.
- Overall relevance does not guarantee relevance
  to an individual subquestion.
- Your task is subquestion mapping, not overall
  relevance scoring.

OUTPUT

Return:
- The original publication ID.
- A list of supported subquestion IDs.
- A brief justification explaining the mappings.
- If no subquestions are supported, return
  an empty list and explain why.

Use only subquestion IDs supplied in the input.
"""


# 3. FEW-SHOT EXAMPLES

MAPPING_FEW_SHOT_EXAMPLES = """
EXAMPLE 1 — ONE SUBQUESTION

Subquestions:
SQ1: How can intelligent agents improve academic
literature retrieval?
SQ2: How can intelligent agents evaluate publication
relevance?
SQ3: How can intelligent agents support literature
synthesis?

Publication:
ID: EX001
Title: Autonomous Query Planning for Scholarly Search
Abstract: This paper describes an intelligent agent
that decomposes research questions into search queries
and retrieves academic publications iteratively.

Expected output:
{
  "publication_id": "EX001",
  "mapped_subquestion_ids": ["SQ1"],
  "justification": "The abstract describes autonomous
  query planning and iterative academic retrieval,
  directly supporting SQ1."
}


EXAMPLE 2 — MULTIPLE SUBQUESTIONS

Subquestions:
SQ1: How can intelligent agents improve academic
literature retrieval?
SQ2: How can intelligent agents evaluate publication
relevance?
SQ3: How can intelligent agents support literature
synthesis?

Publication:
ID: EX002
Title: Agent-Based Scholarly Search and Screening
Abstract: This study presents an agent that searches
academic databases, ranks retrieved publications by
relevance and filters papers for further review.

Expected output:
{
  "publication_id": "EX002",
  "mapped_subquestion_ids": ["SQ1", "SQ2"],
  "justification": "The abstract describes both
  academic retrieval and publication relevance
  assessment, supporting SQ1 and SQ2."
}


EXAMPLE 3 — NO MAPPING

Subquestions:
SQ1: How can intelligent agents improve academic
literature retrieval?
SQ2: How can intelligent agents evaluate publication
relevance?
SQ3: How can intelligent agents support literature
synthesis?

Publication:
ID: EX003
Title: Autonomous Agents for Scientific Laboratory
Automation
Abstract: This paper examines intelligent agents
that coordinate laboratory experiments and automate
scientific equipment.

Expected output:
{
  "publication_id": "EX003",
  "mapped_subquestion_ids": [],
  "justification": "The publication concerns laboratory
  automation rather than academic literature retrieval,
  relevance assessment or synthesis."
}
"""


# 4. MAPPING FUNCTION
def map_publication_to_subquestions(
    research_question: str,
    subquestions: list[dict],
    publication: dict,
    tracker: APIUsageTracker | None = None,
) -> SubquestionMappingResult:

    user_prompt = f"""
Overall research question:
{research_question}

Research subquestions:
{json.dumps(subquestions, indent=2, ensure_ascii=False)}

Publication:
{json.dumps(publication, indent=2, ensure_ascii=False)}

Determine which subquestions this publication supports.
"""
    if tracker is not None:
        tracker.check_budget()
    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {
                "role": "system",
                "content": (
                    MAPPING_SYSTEM_PROMPT
                    + "\n\n"
                    + MAPPING_FEW_SHOT_EXAMPLES
                ),
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        text_format=SubquestionMappingResult,
        temperature=0,
    )
    if tracker is not None:
        tracker.record_openai_response(response)

    result = response.output_parsed

    # Validate that the LLM returned the correct publication ID
    if result.publication_id != publication["publication_id"]:
        raise ValueError(
            "Mapping judge returned an incorrect publication ID."
        )

    # Validate that all mapped subquestion IDs exist
    valid_ids = {
        sq["id"] for sq in subquestions
    }

    invalid_ids = (
        set(result.mapped_subquestion_ids) - valid_ids
    )

    if invalid_ids:
        raise ValueError(
            f"Unknown subquestion IDs: {invalid_ids}"
        )

    # Remove duplicate IDs while preserving order
    result.mapped_subquestion_ids = list(
        dict.fromkeys(result.mapped_subquestion_ids)
    )

    return result