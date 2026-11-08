"""Retrieve publication metadata and abstracts from OpenAlex."""

import csv
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

OPENALEX_URL = "https://api.openalex.org/works"
ALLOWED_WORK_TYPES = [
    "article", "book-chapter", "conference-paper", "dissertation",
    "peer-review", "preprint", "report", "review", "software-paper",
]
MAX_ABSTRACT_WORDS = 300
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def reconstruct_abstract(inverted_index):
    """Convert OpenAlex's abstract inverted index to readable text."""
    if not inverted_index:
        return ""
    positions = [
        (position, word)
        for word, indexes in inverted_index.items()
        for position in indexes
    ]
    return " ".join(word for position, word in sorted(positions))


def truncate_abstract(abstract, max_words=MAX_ABSTRACT_WORDS):
    words = abstract.split()
    return abstract if len(words) <= max_words else " ".join(words[:max_words]) + " [Truncated]"


def retrieve_publications(
    query,
    max_results=50,
    min_citations=0,
    year_from=None,
    year_to=None,
    *,
    tracker=None,
    max_retries=2,
    retry_delay=1.0,
):
    """Retrieve publications; each HTTP attempt is budget-checked and counted if tracker is supplied.

    The Controller should pass its APIUsageTracker and must NOT separately count
    the retrieval request. When called standalone, tracker may be omitted.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if type(max_results) is not int or not 1 <= max_results <= 100:
        raise ValueError("max_results must be an integer between 1 and 100")
    if type(min_citations) is not int or min_citations < 0:
        raise ValueError("min_citations must be a non-negative integer")
    if year_from is not None and type(year_from) is not int:
        raise ValueError("year_from must be an integer or None")
    if year_to is not None and type(year_to) is not int:
        raise ValueError("year_to must be an integer or None")
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ValueError("year_from cannot exceed year_to")
    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("max_retries must be a non-negative integer")
    if retry_delay < 0:
        raise ValueError("retry_delay must be non-negative")

    filters = ["has_abstract:true", f"type:{'|'.join(ALLOWED_WORK_TYPES)}"]
    if min_citations > 0:
        filters.append(f"cited_by_count:>{min_citations - 1}")
    if year_from is not None:
        filters.append(f"from_publication_date:{year_from}-01-01")
    if year_to is not None:
        filters.append(f"to_publication_date:{year_to}-12-31")
    params = {"search": query, "filter": ",".join(filters), "per_page": max_results, "page": 1}
    api_key = os.getenv("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key

    for attempt in range(max_retries + 1):
        if tracker is not None:
            tracker.check_budget()
            tracker.record_openalex_call()  # Count attempted requests, including failures.
        try:
            response = requests.get(OPENALEX_URL, params=params, timeout=30)
        except (requests.Timeout, requests.ConnectionError):
            if attempt >= max_retries:
                raise
        else:
            if response.status_code not in RETRYABLE_STATUS_CODES:
                response.raise_for_status()
                break
            if attempt >= max_retries:
                response.raise_for_status()
        if retry_delay:
            time.sleep(retry_delay * (2 ** attempt))

    publications = []
    for work in response.json().get("results", []):
        abstract = truncate_abstract(reconstruct_abstract(work.get("abstract_inverted_index")))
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
        })
    return publications


def save_to_csv(publications, filename):
    """Export retrieval metadata; human annotation belongs in a separate workflow."""
    if not publications:
        return
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=publications[0].keys())
        writer.writeheader()
        writer.writerows(publications)


if __name__ == "__main__":
    publications = retrieve_publications("LLM agents literature review automation", max_results=4)
    save_to_csv(publications, Path(__file__).resolve().parents[1] / "evaluation" / "data" / "openalex_publications.csv")
    for publication in publications[:5]:
        print("-", publication["title"])
