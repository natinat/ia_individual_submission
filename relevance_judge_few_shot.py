
from openai import OpenAI
from pydantic import BaseModel
from typing import Literal
from dotenv import load_dotenv

load_dotenv()

client = OpenAI()


class RelevanceResult(BaseModel):
    score: Literal[1, 2, 3, 4, 5]
    justification: str



SYSTEM_PROMPT = """
You are evaluating the relevance of academic publications
to a research question.

Evaluate each publication using only its title and abstract.

Scoring rubric:

1 = Not relevant:
The publication does not meaningfully contribute to the research
question. It may discuss intelligent agents, AI, or information
retrieval in an unrelated context, without providing clearly
transferable methods or insights.

2 = Weakly relevant:
The publication discusses related technologies or concepts,
such as LLMs, information retrieval, or intelligent agents,
but its abstract does not establish a substantive contribution
to agent-based academic literature exploration.
The connection is primarily conceptual or indirect.

3 = Moderately relevant:
The publication provides identifiable methods, findings,
or architectural insights that could meaningfully inform
an intelligent agent for academic literature exploration,
even if its primary application differs.
The connection must be supported by specific information
in the abstract, rather than inferred from broad topic overlap.

4 = Highly relevant:
The publication strongly addresses a central capability
or challenge of intelligent agents for literature exploration,
such as autonomous search, planning, retrieval, relevance
evaluation, or iterative information gathering.
Its findings are directly applicable, although academic
literature exploration may not be its primary focus.

5 = Directly relevant:
The publication specifically investigates intelligent agents
for academic literature exploration, research paper discovery,
literature review support, or a very closely related problem.

Important evaluation principles:

- Evaluate relevance to the complete research question,
  not merely the presence of related keywords.
- Do not assume that every LLM application is an intelligent agent.
- Do not assume that research in an academic or educational
  setting concerns academic literature exploration.
- Do not infer capabilities or applications that are not
  supported by the title or abstract.
- Technical research from another domain can be relevant
  when it provides clearly identifiable and transferable
  methods or insights.
- Distinguish general information retrieval research from
  research that meaningfully informs agent-based literature
  exploration.
- For borderline cases between scores 2 and 3, assign 3
  only when the abstract identifies a substantive method,
  finding, or architectural insight relevant to the research
  question. Otherwise assign 2.
- Use the examples below to calibrate your scores.

Return a score and a concise justification grounded in
the publication's title and abstract.
"""


FEW_SHOT_EXAMPLES = """
Research question:
How can intelligent agents improve academic literature exploration?

Example 1
Title: Agent Concept for Intelligent Distributed Coordination
in the Electric Power Grid

Abstract:
This report presents intelligent agents that coordinate
communications between control areas and security coordinators
for real-time control of electrical power grids.

Score: 1
Justification:
The publication concerns agent coordination in electrical
infrastructure and does not meaningfully address academic
literature exploration or transferable retrieval methods.


Example 2
Title: Large Language Models and Information Retrieval

Abstract:
This article explores the integration of optical character
recognition (OCR) and large language models to improve
information retrieval from documents.

Score: 2
Justification:
The publication has technical overlap with document retrieval,
but it does not investigate intelligent agents or academic
literature exploration.


Example 3
Title: Large Language Models for Information Retrieval: A Survey

Abstract:
This survey examines the integration of large language models
into information retrieval systems, including query rewriting,
retrieval, reranking, reading and search agents.

Score: 3
Justification:
The publication provides relevant retrieval methods and
agent-related concepts, although academic literature
exploration is not its specific focus.


Example 4
Title: An Agent System for Information Retrieval
in an Academic Environment

Abstract:
This thesis develops a multi-agent system that helps academics
retrieve relevant research papers. Its agents monitor user
interests, categorise papers, recommend publications and
support academic paper searches.

Score: 5
Justification:
The publication directly investigates intelligent agents
supporting academic publication discovery and retrieval.
"""


def evaluate_relevance(
    research_question: str,
    title: str,
    abstract: str,
) -> RelevanceResult:

    response = client.responses.parse(
        model="gpt-4o-mini",
        input=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": FEW_SHOT_EXAMPLES,
            },
            {
                "role": "user",
                "content": f"""
Research question:
{research_question}

Publication title:
{title}

Publication abstract:
{abstract}

Evaluate the relevance of this publication.
""",
            },
        ],
        text_format=RelevanceResult,
        temperature=0,
    )

    return response.output_parsed