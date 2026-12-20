"""Crossref lookups by DOI and field comparison for the report verifier (ADR-004)."""
import difflib
import hashlib
import html
import json
import re
import subprocess
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests

from agent.fixed_search import normal_doi

WORKS_URL = "https://api.crossref.org/works/"
# Named settings (ADR-004). Lookups are sequential, which keeps within the
# concurrency limit of both Crossref pools (Crossref, 2025a).
TIMEOUT_SECONDS = 5
RETRIES = 1
TIME_BUDGET_SECONDS = 60
# The documentation says only to "wait a short while" after a 429 and does not
# mention Retry-After, so this is used when the response gives none.
RATE_LIMIT_FALLBACK_WAIT_SECONDS = 2
TITLE_SIMILARITY_THRESHOLD = 0.9
# A year this far from every Crossref date is ambiguous, not a conflict: it is
# typically the online-first year against the issue year (ADR-004).
AMBIGUOUS_YEAR_GAP = 1
CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "crossref"
DATE_FIELDS = ("published-print", "published-online", "issued")
DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")

# Words whose insertion or deletion changes a title's meaning, and words that
# may be added or dropped without changing it. Without these limits a long
# title gains "not" and still scores above the threshold.
NEGATIONS = {"not", "no", "non", "without", "never", "nor", "cannot", "lack", "absence"}
MINOR_WORDS = {"a", "an", "the", "of", "in", "on", "and", "for", "to", "with", "at", "by", "from"}
WORD_SIMILARITY_FOR_REPLACEMENT = 0.75


def well_formed_doi(value):
    doi = normal_doi(value)
    return doi if DOI_PATTERN.match(doi) else None


def code_version():
    root = Path(__file__).resolve().parents[1]
    try:
        result = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                                capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else "unknown"


def _http_get(url, *, params, headers, timeout):
    """The only network call; tests replace it (conftest.py)."""
    response = requests.get(url, params=params, headers=headers, timeout=timeout)
    try:
        body = response.json()
    except ValueError:
        body = None
    return response.status_code, dict(response.headers), body


def _cache_name(doi):
    return hashlib.sha256(doi.encode()).hexdigest()[:24] + ".json"


class CrossrefClient:
    """One lookup per DOI, cached; every network attempt goes in the usage ledger."""

    def __init__(self, *, mailto=None, tracker=None, cache_dir=None,
                 time_budget_seconds=TIME_BUDGET_SECONDS, clock=time.monotonic, sleep=time.sleep,
                 version=None):
        self.mailto = (mailto or "").strip() or None
        self.tracker = tracker
        self.cache_dir = Path(cache_dir) if cache_dir is not None else CACHE_DIR
        self.time_budget_seconds = time_budget_seconds
        self.clock, self.sleep = clock, sleep
        self.version = version or code_version()
        self.started = None
        self.requests = 0
        self.cache_hits = 0
        self.used = {}

    @property
    def pool(self):
        # Without contact details Crossref serves the public pool; that is not a failure.
        return "polite" if self.mailto else "public"

    def _remaining(self):
        if self.started is None:
            self.started = self.clock()
        return self.time_budget_seconds - (self.clock() - self.started)

    def _record(self, attempt, status, latency, reason=None):
        if self.tracker is not None:
            self.tracker.record("crossref", attempt=attempt, status=status,
                                latency_seconds=latency, budgeted=False, reason=reason)

    def _read_cache(self, doi):
        path = self.cache_dir / _cache_name(doi)
        if not path.is_file():
            return None
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return cached if cached.get("doi") == doi else None

    def _write_cache(self, entry):
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            (self.cache_dir / _cache_name(entry["doi"])).write_text(
                json.dumps(entry, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass  # A cache that cannot be written only costs a repeat lookup.

    def lookup(self, doi):
        """Return {"doi", "result", "message", "source", "pool", ...} for one DOI.

        result is "found", "not_found", "service_error", "timeout",
        "rate_limited" or "time_budget_exhausted".
        """
        if doi in self.used:
            return self.used[doi]
        cached = self._read_cache(doi)
        if cached is not None:
            self.cache_hits += 1
            entry = {**cached, "source": "cache"}
            self.used[doi] = entry
            return entry
        entry = self._fetch(doi)
        if entry["result"] in ("found", "not_found"):
            self._write_cache({k: entry[k] for k in ("doi", "result", "http_status", "message", "retrieved_at")})
        self.used[doi] = entry
        return entry

    def _fetch(self, doi):
        params = {"mailto": self.mailto} if self.mailto else {}
        agent = f"ia-research-agent/{self.version}" + (f" (mailto:{self.mailto})" if self.mailto else "")
        headers = {"User-Agent": agent}
        base = {"doi": doi, "message": None, "http_status": None, "source": "crossref",
                "pool": self.pool, "attempts": 0, "retrieved_at": None}
        retries_left, waited_for_rate_limit = RETRIES, False
        attempt = 0
        while True:
            remaining = self._remaining()
            if remaining <= 0:
                return {**base, "result": "time_budget_exhausted", "attempts": attempt}
            attempt += 1
            self.requests += 1
            started = time.perf_counter()
            try:
                status, response_headers, body = _http_get(
                    WORKS_URL + requests.utils.quote(doi, safe="/:;()._-"),
                    params=params, headers=headers, timeout=min(TIMEOUT_SECONDS, max(remaining, 0.1)))
            except requests.Timeout:
                self._record(attempt, "timeout", time.perf_counter() - started)
                if retries_left:
                    retries_left -= 1
                    continue
                return {**base, "result": "timeout", "attempts": attempt}
            except requests.RequestException as error:
                self._record(attempt, type(error).__name__, time.perf_counter() - started)
                if retries_left:
                    retries_left -= 1
                    continue
                return {**base, "result": "service_error", "attempts": attempt,
                        "detail": type(error).__name__}
            latency = time.perf_counter() - started
            now = datetime.now(timezone.utc).isoformat()
            if status == 200 and isinstance(body, dict) and isinstance(body.get("message"), dict):
                self._record(attempt, "ok", latency)
                return {**base, "result": "found", "message": body["message"], "http_status": 200,
                        "attempts": attempt, "retrieved_at": now}
            if status == 404:
                self._record(attempt, "not_found", latency)
                return {**base, "result": "not_found", "http_status": 404, "attempts": attempt,
                        "retrieved_at": now}
            if status == 429:
                self._record(attempt, "rate_limited", latency)
                wait = _retry_after(response_headers)
                if not waited_for_rate_limit and wait < self._remaining():
                    waited_for_rate_limit = True
                    self.sleep(wait)
                    continue
                return {**base, "result": "rate_limited", "http_status": 429, "attempts": attempt}
            self._record(attempt, f"http_{status}", latency)
            if status >= 500 and retries_left:
                retries_left -= 1
                continue
            return {**base, "result": "service_error", "http_status": status, "attempts": attempt}


def _retry_after(headers):
    value = {k.lower(): v for k, v in (headers or {}).items()}.get("retry-after")
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return float(RATE_LIMIT_FALLBACK_WAIT_SECONDS)


# --- Field comparison -------------------------------------------------------

_TAG = re.compile(r"<[^>]*>")
_EXTRA_DASHES = "−⁃﹘﹣－"


def normalise_text(value):
    """Layer 1 normalisation, applied identically to both sides (ADR-004)."""
    text = _TAG.sub(" ", str(value or ""))
    text = html.unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))
    text = text.casefold().replace("&", " and ")
    out = []
    for ch in text:
        category = unicodedata.category(ch)
        if category == "Pd" or ch in _EXTRA_DASHES or category.startswith("P"):
            out.append(" ")
        else:
            out.append(ch)
    return " ".join("".join(out).split())


def _split_subtitle(title):
    main, sep, rest = str(title or "").partition(":")
    return (main, rest) if sep and rest.strip() else (title, None)


def compare_titles(openalex_title, crossref_title, crossref_subtitle=None,
                   threshold=TITLE_SIMILARITY_THRESHOLD):
    """Return {"result": "match" | "match_minor_difference" | "conflict", "rule", ...}."""
    ours_main, ours_sub = _split_subtitle(openalex_title)
    theirs_title = crossref_title or ""
    if crossref_subtitle:
        theirs_full, theirs_main, theirs_sub = f"{theirs_title}: {crossref_subtitle}", theirs_title, crossref_subtitle
    else:
        theirs_full = theirs_title
        theirs_main, theirs_sub = _split_subtitle(theirs_title)
    a, b = normalise_text(openalex_title), normalise_text(theirs_full)
    if a and a == b:
        return {"result": "match", "rule": "equal_after_normalisation"}
    if a and a.replace(" ", "") == b.replace(" ", ""):
        return {"result": "match", "rule": "equal_without_spaces"}
    # A subtitle may be added or removed only when one side has none: two titles
    # with different subtitles are different works.
    if ours_sub is None and theirs_sub is not None and a == normalise_text(theirs_main):
        return {"result": "match", "rule": "subtitle_removed"}
    if theirs_sub is None and ours_sub is not None and b == normalise_text(ours_main):
        return {"result": "match", "rule": "subtitle_removed"}
    ratio = round(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 4)
    blocker = _meaning_change(a.split(), b.split())
    if ratio >= threshold and blocker is None:
        return {"result": "match_minor_difference", "rule": "similarity", "ratio": ratio,
                "openalex": openalex_title, "crossref": theirs_full}
    result = {"result": "conflict", "rule": "similarity", "ratio": ratio,
              "openalex": openalex_title, "crossref": theirs_full}
    if blocker:
        result["reason"] = blocker
    return result


def _meaning_change(ours, theirs):
    """Name a word-level change that the character ratio would hide, if any."""
    matcher = difflib.SequenceMatcher(None, ours, theirs, autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            continue
        changed = set(ours[i1:i2]) | set(theirs[j1:j2])
        if changed & NEGATIONS:
            return "negation_changed"
        if op in ("insert", "delete"):
            if not changed <= MINOR_WORDS:
                return "word_added_or_removed"
            continue
        if i2 - i1 != j2 - j1:
            return "words_replaced"
        for left, right in zip(ours[i1:i2], theirs[j1:j2]):
            if difflib.SequenceMatcher(None, left, right).ratio() < WORD_SIMILARITY_FOR_REPLACEMENT:
                return "word_replaced"
    return None


def _author_name(author):
    if isinstance(author, dict):
        return author.get("family") or author.get("name")
    return author


def _openalex_authors(value):
    if isinstance(value, str):
        return [a.strip() for a in value.split(";") if a.strip()]
    return [a for a in value or [] if a]


def _same_author(display, crossref_author):
    """Crossref's family name (or organisation name) must end OpenAlex's display name."""
    family = normalise_text(_author_name(crossref_author)).split()
    shown = normalise_text(display).split()
    return bool(family) and shown[-len(family):] == family


def compare_authors(openalex_authors, crossref_authors):
    """Return {"result": "match" | "conflict" | "not_checked", ...}.

    The first author's surname decides. A list that differs beyond it is still
    a match, with a note: OpenAlex and Crossref truncate, order and split
    author lists differently, and with DOI, title and year also compared a
    different co-author list almost never means a different work (ADR-004).
    """
    ours = _openalex_authors(openalex_authors)
    theirs = [a for a in crossref_authors or [] if isinstance(a, dict)]
    if not ours:
        return {"result": "not_checked", "reason": "no_openalex_author"}
    if not theirs:
        return {"result": "not_checked", "reason": "no_crossref_author"}
    first = next((a for a in theirs if a.get("sequence") == "first"), theirs[0])
    if not first.get("family"):
        return {"result": "not_checked", "reason": "no_crossref_family_name"}
    if not _same_author(ours[0], first):
        return {"result": "conflict", "openalex": ours[0], "crossref": first["family"]}
    differing = [i for i, (left, right) in enumerate(zip(ours, theirs)) if not _same_author(left, right)]
    if len(ours) != len(theirs) or differing:
        return {"result": "match", "note": "author_list_differs", "count": len(ours),
                "openalex_count": len(ours), "crossref_count": len(theirs),
                "differing_positions": [i + 1 for i in differing]}
    return {"result": "match", "count": len(ours)}


def crossref_years(message):
    years = {}
    for field in DATE_FIELDS:
        parts = ((message.get(field) or {}).get("date-parts") or [[None]])[0]
        if parts and isinstance(parts[0], int):
            years[field] = parts[0]
    return years


def compare_year(openalex_year, message):
    """Match one Crossref date exactly; one year away is ambiguous; further is a conflict."""
    years = crossref_years(message)
    if openalex_year is None:
        return {"result": "not_checked", "reason": "no_openalex_year"}
    if not years:
        return {"result": "not_checked", "reason": "no_crossref_date"}
    for field, year in years.items():
        if year == openalex_year:
            return {"result": "match", "matched_field": field, "crossref": year, "openalex": openalex_year}
    if any(abs(year - openalex_year) <= AMBIGUOUS_YEAR_GAP for year in years.values()):
        return {"result": "ambiguous", "reason": "year_differs_by_one", "openalex": openalex_year,
                "crossref": years}
    return {"result": "conflict", "openalex": openalex_year, "crossref": years}


def _contains_words(longer, shorter):
    """Whether the words of `shorter` appear, in order and together, in `longer`."""
    size = len(shorter)
    return 0 < size < len(longer) and any(longer[i:i + size] == shorter for i in range(len(longer) - size + 1))


def compare_venue(openalex_venue, crossref_venues):
    """A venue that differs is ambiguous, never a conflict on its own (ADR-004).

    Venue names differ in form (abbreviations, "Proceedings of ...", series
    names), so a difference is left for manual review. One exception: when
    one normalised name contains the other as whole words (a journal name with
    a second name or a series added), it is a match with a note, as
    for a differing author list, since the DOI, title and year also match.
    """
    theirs = [v for v in crossref_venues or [] if v]
    if not openalex_venue:
        return {"result": "not_checked", "reason": "no_openalex_venue"}
    if not theirs:
        return {"result": "not_checked", "reason": "no_crossref_venue"}
    ours = normalise_text(openalex_venue)
    if any(ours == normalise_text(v) or ours.replace(" ", "") == normalise_text(v).replace(" ", "")
           for v in theirs):
        return {"result": "match"}
    for venue in theirs:
        a, b = ours.split(), normalise_text(venue).split()
        if _contains_words(a, b) or _contains_words(b, a):
            return {"result": "match", "note": "venue_contains_other", "crossref": venue}
    return {"result": "ambiguous", "reason": "venue_differs", "openalex": openalex_venue,
            "crossref": theirs[0]}
