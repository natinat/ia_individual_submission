
# This script evaluates the sufficiency of a set of publications in addressing a research question and subquestion.
from evaluation.sufficiency_judge import evaluate_sufficiency

research_question = (
    "How can intelligent agents improve "
    "academic literature exploration?"
)

subquestion = (
    "How can LLM-based agents improve "
    "academic literature retrieval?"
)

publications = [
    {
        "publication_id": "P001",
        "title": "Agentic Information Retrieval",
        "abstract": (
            "This paper examines agentic information retrieval, "
            "including autonomous query planning, iterative "
            "search and relevance evaluation."
        ),
        "publication_year": 2025,
        "cited_by_count": 12,
        "work_type": "article",
        "relevance_score": 4,
    },
    {
        "publication_id": "P002",
        "title": "Large Language Models for Information Retrieval",
        "abstract": (
            "This survey examines how large language models "
            "support query rewriting, retrieval and reranking."
        ),
        "publication_year": 2023,
        "cited_by_count": 85,
        "work_type": "article",
        "relevance_score": 3,
    },
]

result = evaluate_sufficiency(
    research_question=research_question,
    subquestion=subquestion,
    coverage_percentage=100,
    publications=publications,
    retrieval_history="Initial retrieval only.",
)

print(result.model_dump_json(indent=2))