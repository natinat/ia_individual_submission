"""Retrieve publication metadata and abstracts from OpenAlex."""

import csv
import os
import re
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
# English only, for both workflows: the judges, the synthesis and the human review
# all read abstracts in English. OpenAlex detects the language from the title and
# the start of the abstract, so a misdetected record can still slip through.
LANGUAGE = "en"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class OpenAlexResponseError(ValueError):
    """An HTTP-success response contained invalid publication data."""


def _validated_results(response, max_results):
    """Validate consumed fields without copying API payloads into errors.

    Reject the entire batch on malformed data, rather than silently treating it
    as no evidence or passing a partial batch to the judges. Optional metadata
    may be absent/null and unknown API fields are ignored.
    """
    try:
        payload = response.json()
    except ValueError:
        raise OpenAlexResponseError('OpenAlex response is not valid JSON.') from None
    if not isinstance(payload, dict) or not isinstance(payload.get('results'), list):
        raise OpenAlexResponseError('OpenAlex response must contain a results array.')
    results = payload['results']
    if len(results) > max_results:
        raise OpenAlexResponseError('OpenAlex returned more results than requested.')
    for index, work in enumerate(results):
        def invalid(field):
            raise OpenAlexResponseError(f'OpenAlex result {index}: invalid {field}.')

        if not isinstance(work, dict):
            invalid('publication record')
        pid = work.get('id')
        if not isinstance(pid, str) or not re.fullmatch(r'(?:https?://openalex\.org/)?W[1-9][0-9]*', pid):
            invalid('id')
        if not isinstance(work.get('title'), str) or not work['title'].strip():
            invalid('title')
        for field in ('doi', 'type'):
            value = work.get(field)
            if value is not None and not isinstance(value, str):
                invalid(field)
        for field, minimum in (('publication_year', 1), ('cited_by_count', 0)):
            value = work.get(field)
            if value is not None and (type(value) is not int or value < minimum):
                invalid(field)
        authorships = work.get('authorships')
        if authorships is not None:
            if not isinstance(authorships, list):
                invalid('authorships')
            for item in authorships:
                if not isinstance(item, dict):
                    invalid('authorships')
                author = item.get('author')
                if author is not None and (
                    not isinstance(author, dict) or
                    (author.get('display_name') is not None and not isinstance(author['display_name'], str))
                ):
                    invalid('author')
        abstract = work.get('abstract_inverted_index')
        if abstract is not None:
            if not isinstance(abstract, dict):
                invalid('abstract_inverted_index')
            seen = set()
            for word, positions in abstract.items():
                if not isinstance(word, str) or not word.strip() or not isinstance(positions, list):
                    invalid('abstract_inverted_index')
                for position in positions:
                    if type(position) is not int or position < 0 or position in seen:
                        invalid('abstract positions')
                    seen.add(position)
    return results


def _venue(work):
    """The primary location's source name, or "" when absent or malformed.

    The verifier never treats a venue difference as a conflict (ADR-004), so a
    malformed value is dropped rather than rejecting the whole response.
    """
    location = work.get("primary_location")
    source = location.get("source") if isinstance(location, dict) else None
    name = source.get("display_name") if isinstance(source, dict) else None
    return name if isinstance(name, str) else ""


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


def openalex_filter(min_citations=0, year_from=None, year_to=None, *, language=True):
    """The OpenAlex filter string shared by both workflows.

    language=False exists only so a trial can count what the English filter
    removes; retrieval always uses it.
    """
    filters = ["has_abstract:true", f"type:{'|'.join(ALLOWED_WORK_TYPES)}"]
    if language:
        filters.append(f"language:{LANGUAGE}")
    if min_citations > 0:
        filters.append(f"cited_by_count:>{min_citations - 1}")
    if year_from is not None:
        filters.append(f"from_publication_date:{year_from}-01-01")
    if year_to is not None:
        filters.append(f"to_publication_date:{year_to}-12-31")
    return ",".join(filters)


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
    retain_missing_abstracts=False,
):
    """Retrieve publications; each HTTP attempt is budget-checked and counted if tracker is supplied.

    The Controller should pass its APIUsageTracker and must NOT separately count
    the retrieval request. When called standalone, tracker may be omitted.
    retain_missing_abstracts keeps returned records with empty abstracts for
    baseline exclusion reporting; the OpenAlex has_abstract filter is unchanged.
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

    params = {"search": query, "filter": openalex_filter(min_citations, year_from, year_to),
              "per_page": max_results, "page": 1}
    api_key = os.getenv("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key

    for attempt in range(max_retries + 1):
        if tracker is not None:
            tracker.check_budget()
        # Every attempt, failed ones included, is one ledger record (R-012).
        started = time.perf_counter()
        try:
            response = requests.get(OPENALEX_URL, params=params, timeout=30)
        except (requests.Timeout, requests.ConnectionError) as error:
            if tracker is not None:
                tracker.record("openalex", attempt=attempt + 1, status=type(error).__name__,
                               latency_seconds=time.perf_counter() - started)
            if attempt >= max_retries:
                raise
        else:
            if tracker is not None:
                tracker.record("openalex", attempt=attempt + 1,
                               status="ok" if response.status_code < 400 else f"http_{response.status_code}",
                               latency_seconds=time.perf_counter() - started)
            if response.status_code not in RETRYABLE_STATUS_CODES:
                response.raise_for_status()
                break
            if attempt >= max_retries:
                response.raise_for_status()
        if retry_delay:
            time.sleep(retry_delay * (2 ** attempt))

    publications = []
    for work in _validated_results(response, max_results):
        abstract = truncate_abstract(reconstruct_abstract(work.get("abstract_inverted_index")))
        if not abstract.strip() and not retain_missing_abstracts:
            continue
        publications.append({
            "publication_id": work.get("id", ""),
            "title": work.get("title", ""),
            "abstract": abstract,
            "authors": "; ".join(
                (item.get("author") or {}).get("display_name") or ""
                for item in (work.get("authorships") or [])
            ),
            "publication_year": work.get("publication_year"),
            "doi": work.get("doi") or "",
            # Kept so the verifier can compare it with Crossref (ADR-004).
            "venue": _venue(work),
            "work_type": work.get("type", ""),
            "cited_by_count": work.get("cited_by_count") or 0,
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
