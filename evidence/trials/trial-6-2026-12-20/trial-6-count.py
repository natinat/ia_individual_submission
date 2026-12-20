"""Trial 6: count OpenAlex results for the sleep question, with and without language:en.

Counts only: per_page=1 and select=id, so no titles or abstracts are fetched.
No LLM calls. 8 OpenAlex requests. Run from the repository root:
    .venv/bin/python reports/trial-6-count.py
"""
import datetime, json, os, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import requests
from agent.openalex_retrieval import OPENALEX_URL, openalex_filter  # also loads .env

# The baseline's query is the question text (trial 5, Q1); the other three are
# the adaptive agent's queries in trial 5 (evidence/trials/trial-5-2026-12-19/adaptive/run_log.txt).
QUERIES = [
    ("baseline", "What factors impact the sleeping habits of children aged 1-5 years?"),
    ("adaptive subq1", "preschool children sleep habits child development health behavior factors ages 1 5"),
    ("adaptive subq2", "children aged 1-5 sleep habits family caregiving home environment determinants"),
    ("adaptive requery subq2", "parental bedtime routines caregiver practices household context sleep patterns preschool children ages 1-5"),
]
OUT = ROOT / "reports" / "trial-6-2026-12-20"


def count(query, language):
    params = {"search": query, "filter": openalex_filter(language=language),
              "per_page": 1, "select": "id"}
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    try:
        response = requests.get(OPENALEX_URL, params=params, timeout=30)
    except requests.RequestException as error:
        return {"count": None, "error": type(error).__name__}
    if response.status_code != 200:
        return {"count": None, "error": f"HTTP {response.status_code}"}
    return {"count": response.json()["meta"]["count"], "error": None}


rows = []
for source, query in QUERIES:
    for language in (True, False):
        result = count(query, language)
        rows.append({"source": source, "query": query, "language_filter": language,
                     "filter": openalex_filter(language=language), **result})
        print(f"{source:24} language:en={'yes' if language else 'no ':3} "
              f"count={result['count']} {result['error'] or ''}")

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "counts.json").write_text(json.dumps(
    {"run_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
     "endpoint": OPENALEX_URL, "rows": rows}, indent=2) + "\n", encoding="utf-8")
print(f"Saved reports/trial-6-2026-12-20/counts.json")
