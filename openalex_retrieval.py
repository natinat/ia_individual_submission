#Simple retrieval of publications with abstracts from OpenAlex API, saving to CSV.


import csv
import os
import requests
from dotenv import load_dotenv

load_dotenv()

OPENALEX_URL = "https://api.openalex.org/works"

ALLOWED_WORK_TYPES = [
    "article",
    "book-chapter",
    "conference-paper",
    "dissertation",
    "peer-review",
    "preprint",
    "report",
    "review",
    "software-paper",
]

MAX_ABSTRACT_WORDS = 300

def reconstruct_abstract(inverted_index):
    """Convert OpenAlex's abstract index into readable text."""
    if not inverted_index:
        return ""

    positions = [
        (position, word)
        for word, indexes in inverted_index.items()
        for position in indexes
    ]

    return " ".join(
        word for position, word in sorted(positions)
    )
def truncate_abstract(abstract, max_words=MAX_ABSTRACT_WORDS):
    """Limit abstract length while preserving word boundaries."""
    words = abstract.split()

    if len(words) <= max_words:
        return abstract

    return " ".join(words[:max_words]) + " [Truncated]"



def retrieve_publications(
    query,
    max_results=50,
    min_citations=0,
    year_from=None,
    year_to=None,
):
    """Retrieve publications with abstracts and optional filters from OpenAlex."""

    if not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100")

    if type(min_citations) is not int or min_citations < 0:
        raise ValueError("min_citations must be a non-negative integer")

    if year_from is not None and type(year_from) is not int:
        raise ValueError("year_from must be an integer or None")

    if year_to is not None and type(year_to) is not int:
        raise ValueError("year_to must be an integer or None")

    if (
        year_from is not None
        and year_to is not None
        and year_from > year_to
    ):
        raise ValueError("year_from cannot exceed year_to")

    # Build OpenAlex filters
    filters = [
        "has_abstract:true",
        f"type:{'|'.join(ALLOWED_WORK_TYPES)}",
    ]

    if min_citations > 0:
        filters.append(f"cited_by_count:>{min_citations - 1}")

    if year_from is not None:
        filters.append(f"from_publication_date:{year_from}-01-01")

    if year_to is not None:
        filters.append(f"to_publication_date:{year_to}-12-31")

    params = {
        "search": query,
        "filter": ",".join(filters),
        "per_page": max_results,
        "page": 1,
    }

    # Free OpenAlex API key, separate from OpenAI.
    api_key = os.getenv("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key

    response = requests.get(
        OPENALEX_URL,
        params=params,
        timeout=30,
    )
    if not response.ok:
        print("OpenAlex error:", response.text)
        response.raise_for_status()

    publications = []

    for work in response.json().get("results", []):
        abstract = truncate_abstract(
            reconstruct_abstract(
                work.get("abstract_inverted_index")
            )
        )

        if not abstract.strip():
            continue

        publications.append({
            "publication_id": work.get("id", ""),
            "title": work.get("title", ""),
            "abstract": abstract,
            "authors": "; ".join(
                item.get("author", {}).get("display_name", "")
                for item in work.get("authorships", [])
            ),
            "publication_year": work.get("publication_year"),
            "doi": work.get("doi") or "",
            "work_type": work.get("type", ""),
            "cited_by_count": work.get("cited_by_count", 0),
            "research_question": query,
            "human_relevance_score": "",
            "human_relevant": "",
        })

    return publications



def save_to_csv(publications, filename):
    if not publications:
        print("No publications found.")
        return

    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=publications[0].keys()
        )
        writer.writeheader()
        writer.writerows(publications)

    print(f"Saved {len(publications)} publications to {filename}")


if __name__ == "__main__":
    #query = "intelligent agents academic literature retrieval"
    #query = "large language models information retrieval"
    query = "LLM agents literature review automation"

    publications = retrieve_publications(
        query=query,
        max_results=4
    )

    save_to_csv(
        publications,
        "openalex_publications.csv"
    )

    for publication in publications[:5]:
        print("-", publication["title"])

#Code to test the retrieval function with specific parameters.
#if __name__ == "__main__":
#    publications = retrieve_publications(
#        query="remote work employee productivity",
#        max_results=5,
#        min_citations=10,
#        year_from=2020,
#        year_to=2024,
#    )
#    for publication in publications:
#        print(
#            publication["publication_year"],
#            publication["cited_by_count"],
#            publication["work_type"],
#            publication["title"],
#        )
