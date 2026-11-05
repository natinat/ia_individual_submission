#Simple retrieval of publications with abstracts from OpenAlex API, saving to CSV.


import csv
import os
import requests
from dotenv import load_dotenv

load_dotenv()

OPENALEX_URL = "https://api.openalex.org/works"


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


def retrieve_publications(query, max_results=50):
    """Retrieve publications with abstracts from OpenAlex."""

    if not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100")

    params = {
        "search": query,
        "filter": "has_abstract:true",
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
        timeout=30
    )
    response.raise_for_status()

    publications = []

    for work in response.json().get("results", []):
        abstract = reconstruct_abstract(
            work.get("abstract_inverted_index")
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