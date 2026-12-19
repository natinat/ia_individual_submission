"""Deterministic report verifier shared by both systems (ADR-004).

Runs after the draft report is rendered, outside the search loop. Every issue
is recorded before anything is corrected, so the metrics describe the draft.
Three checks: citation integrity (in-run), bibliographic accuracy (Crossref)
and report consistency (the rendered report against the state).
"""
import copy
import os
import hashlib
import re
from collections import Counter

from markdown_it import MarkdownIt

from agent.crossref import (CrossrefClient, compare_authors, compare_titles, compare_venue,
                            compare_year, normalise_text, well_formed_doi)
from agent.fixed_search import normal_doi

VERIFIER_VERSION = 2
# The fields of a record that a citation must still resolve to (ADR-004).
RECORD_FIELDS = ("publication_id", "title", "authors", "publication_year", "doi")
NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
COUNT_PATTERN = re.compile(
    r"\b(\d+|" + "|".join(NUMBER_WORDS) + r")\s+(?:[\w-]+\s+){0,2}?(studies|study|publications|papers|articles)\b",
    re.IGNORECASE)
# Sufficiency wording: only statements about the answer, or the evidence as a
# whole, count. Wording about causation, a specific claim, generalisation or
# a subgroup ("do not support causal conclusions", "insufficient for children
# aged 1") says nothing about sufficiency and must not trigger a flag (R-020).
# A wording heuristic, so its findings are candidates for human review only,
# bounded by the golden examples in tests/test_sufficiency_wording.py (ADR-004).
_QUALIFIERS = r"(?:(?:qualified|preliminary|tentative|reliable|definitive|clear|confident|firm|meaningful|overall)[\s,]+(?:and\s+)?)*"
_ANSWER = r"(?:an?\s+|the\s+|any\s+)?" + _QUALIFIERS + r"answers?(?:\s+to\s+the\s+(?:research\s+)?question)?\b"
_QUESTION_CONCLUSION = (r"(?:an?\s+|the\s+|any\s+)?" + _QUALIFIERS
                        + r"conclusions?\s+(?:about|on|regarding|for|to)\s+the\s+(?:research\s+)?question\b")
_TARGET = rf"(?:{_ANSWER}|{_QUESTION_CONCLUSION}|the\s+(?:research\s+)?question\b)"
_WHOLE = r"(?:the\s+|this\s+|these\s+)?(?:supplied\s+|available\s+|retrieved\s+)?(?:evidence(?:\s+base)?|sample|abstracts|studies|literature)"
_PURPOSE = r"(?:\s+evidence)?\s+(?:(?:to|for)\s+(?:answer(?:ing)?|address(?:ing)?|support(?:ing)?)\s+|for\s+)"
INSUFFICIENT = re.compile("|".join((
    # "insufficient to answer the question", "not sufficient for a qualified answer"
    rf"\b(?:insufficient|not\s+sufficient|inadequate|not\s+enough(?:\s+evidence)?){_PURPOSE}{_TARGET}",
    # "does not allow a conclusion about the research question", "do not support a qualified answer"
    rf"\b(?:does|do|did)\s+not\s+(?:support|allow|permit|provide|yield|justify)\s+{_TARGET}",
    # "cannot answer the question", "the research question cannot be answered"
    r"\b(?:cannot|can\s+not|unable\s+to)\s+answer\s+the\s+(?:research\s+)?question\b",
    r"\bquestion\s+(?:cannot|can\s+not|could\s+not)\s+be\s+answered\b",
    # "the evidence is insufficient." but not "... insufficient to establish causation"
    rf"\b{_WHOLE}\s+(?:is|are|was|were|remains?)\s+(?:\w+\s+)?(?:insufficient|not\s+sufficient|inadequate)\b"
    r"(?!\s*(?:,\s*)?(?:to|for|on|about|regarding|in|among)\b)",
)), re.IGNORECASE)
SUFFICIENT = re.compile("|".join((
    # "sufficient for a qualified preliminary answer"
    rf"(?<!not\s)(?<![-\w])sufficient{_PURPOSE}{_TARGET}",
    # "supports a qualified, preliminary answer"
    rf"(?<!not\s)\bsupports?\s+{_TARGET}",
    # "the evidence is sufficient", "sufficient, though limited"
    rf"\b{_WHOLE}\s+(?:is|are|was|were|remains?)\s+(?:(?!not\b)\w+\s+)?sufficient\b(?!\s+(?:to|for)\b)",
    r"(?<![-\w])sufficient\s*,\s*(?:though|but|albeit|if)\b",
)), re.IGNORECASE)

ADAPTIVE_HEADINGS = ("Research Question", "Research Plan", "Evidence Coverage and Execution",
                     "Cross-Publication Evidence Assessment", "Supporting Publications")
BASELINE_HEADINGS = ("Research Question", "Research Plan", "Research Findings and Evidence Gaps",
                     "Evidence Coverage", "Research Assessment", "Supporting Publications")
STATEMENT_KINDS = ("claims", "evidence_gaps", "limitations", "contradictions", "recommendations")


# --- Markdown parsing -------------------------------------------------------

def _plain(inline):
    parts = []
    for child in inline.children or []:
        if child.type in ("text", "code_inline"):
            parts.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts).strip()


def parse_sections(markdown):
    """Map each heading (h2, and h3 as "h2 / h3") to its list items and paragraphs."""
    tokens = MarkdownIt("commonmark").parse(markdown)
    sections, h2, current = {}, "", ""
    in_item, heading_level = 0, None
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            heading_level = token.tag
        elif token.type == "inline" and heading_level:
            title = re.sub(r"^\d+\.\s*", "", _plain(token))
            if heading_level == "h2":
                h2, current = title, title
            else:
                current = f"{h2} / {title}"
            sections.setdefault(current, {"items": [], "paragraphs": []})
            heading_level = None
        elif token.type == "list_item_open":
            in_item += 1
        elif token.type == "list_item_close":
            in_item -= 1
        elif token.type == "inline":
            section = sections.setdefault(current, {"items": [], "paragraphs": []})
            text = _plain(token)
            if in_item:
                if tokens[index - 1].type == "paragraph_open" and tokens[index - 2].type == "list_item_open":
                    section["items"].append(text)
            else:
                section["paragraphs"].append(text)
    return sections


def reference_entries(sections):
    """Both lists under Supporting Publications: (References items, Bibliography items)."""
    return tuple(sections.get(f"Supporting Publications / {name}", {"items": []})["items"]
                 for name in ("References", "Bibliography"))


def _find(lines, pattern):
    for line in lines:
        match = re.match(pattern, line)
        if match:
            return match
    return None


# --- System adapters --------------------------------------------------------

def _statements(source):
    items = [(kind, i, item) for kind in STATEMENT_KINDS for i, item in enumerate(source.get(kind) or [])]
    if isinstance(source.get("assessment"), dict):
        items.append(("assessment", 0, source["assessment"]))
    return items


def evidence_snapshot(publications):
    """The records as supplied to the final synthesis call, copied so later changes show."""
    return [{field: copy.deepcopy(p.get(field)) for field in RECORD_FIELDS} for p in publications]


def adaptive_inputs(state):
    assessment = state.get("assessment_results") or {}
    ids = state.get("assessment_evidence_ids") or []
    by_id = {p["publication_id"]: p for p in state.get("publications", [])}
    completed = assessment.get("assessment_status") == "completed"
    return {
        "system": "adaptive",
        "evidence": [by_id[i] for i in ids if i in by_id],
        # What the report's bibliography is rendered from, duplicates included.
        "saved_records": [p for p in state.get("publications", []) if (p.get("relevance_score") or 0) >= 3],
        "supplied": state.get("synthesis_evidence"),
        "statements": _statements(assessment) if completed else [],
        "evidence_sufficient": assessment.get("evidence_sufficient") if completed else None,
        "headings": ADAPTIVE_HEADINGS,
        "expected": {
            "execution_status": (state.get("execution") or {}).get("status"),
            "coverage_counts": assessment.get("coverage_counts"),
            "assessment_status": assessment.get("assessment_status"),
            "evidence_sufficient": assessment.get("evidence_sufficient") if completed else None,
            "bibliography_entries": len(ids),
        },
    }


def baseline_inputs(state):
    synthesis = state.get("synthesis") or {}
    return {
        "system": "baseline",
        "evidence": list(state.get("selected_publications") or []),
        "saved_records": list(state.get("selected_publications") or []),
        "supplied": state.get("synthesis_evidence"),
        "statements": _statements(synthesis),
        "evidence_sufficient": synthesis.get("evidence_sufficient") if synthesis.get("assessment") else None,
        "headings": BASELINE_HEADINGS,
        "expected": {
            "execution_status": (state.get("execution") or {}).get("status"),
            "selected_publications": len(state.get("selected_publications") or []),
            "evidence_sufficient": synthesis.get("evidence_sufficient") if synthesis.get("assessment") else None,
            "bibliography_entries": len(state.get("selected_publications") or []),
        },
    }


# --- C. Report consistency --------------------------------------------------

def report_structure(markdown, headings):
    found = [line[3:] for line in markdown.splitlines() if line.startswith("## ")]
    expected = [f"{i}. {h}" for i, h in enumerate(headings, 1)]
    return "pass" if found == expected else "fail"


def rendered_values(system, markdown):
    sections = parse_sections(markdown)
    values = {}
    values["bibliography_entries"] = sum(map(len, reference_entries(sections)))
    if system == "adaptive":
        coverage = sections.get("Evidence Coverage and Execution", {"items": []})["items"]
        match = _find(coverage, r"Execution status:\s*(\S+)$")
        values["execution_status"] = match.group(1) if match else None
        counts = {}
        for line in coverage:
            m = re.match(r"(\S+):\s*(\d+) publication\(s\)", line)
            if m:
                counts[m.group(1)] = int(m.group(2))
        values["coverage_counts"] = counts
        assessment = sections.get("Cross-Publication Evidence Assessment", {"paragraphs": []})["paragraphs"]
        match = _find(assessment, r"Assessment status:\s*(\S+)")
        values["assessment_status"] = match.group(1) if match else None
        verdict = sections.get("Cross-Publication Evidence Assessment / Evidence sufficiency",
                               {"paragraphs": []})["paragraphs"]
        values["evidence_sufficient"] = (True if any(p.startswith("Sufficient") for p in verdict) else
                                         False if any(p.startswith("Insufficient") for p in verdict) else None)
    else:
        coverage = sections.get("Evidence Coverage", {"items": []})["items"]
        match = _find(coverage, r"Status:\s*(\S+)$")
        values["execution_status"] = match.group(1) if match else None
        match = _find(coverage, r"Selected publications:\s*(\d+)$")
        values["selected_publications"] = int(match.group(1)) if match else None
        assessment = sections.get("Research Assessment", {"items": []})["items"]
        values["evidence_sufficient"] = (
            True if _find(assessment, r"Assessment: Sufficient") else
            False if _find(assessment, r"Assessment: Insufficient") else None)
    return values


TRAILING_CITATIONS = re.compile(r"\[([^\[\]]*)\]\s*$")
BASELINE_PREFIXES = (("Justification: ", "assessment"), ("Contradictions: ", "contradictions"),
                     ("Recommendations: ", "recommendations"))
ADAPTIVE_SUBSECTIONS = (("Research findings", "claims"), ("Evidence gaps", "evidence_gaps"),
                        ("Evidence limitations", "limitations"), ("Contradictions", "contradictions"),
                        ("Future research recommendations", "recommendations"),
                        ("Evidence sufficiency", "assessment"))


def _cited(item):
    match = TRAILING_CITATIONS.search(item)
    if match is None:
        return None
    return [part.strip() for part in match.group(1).split(",") if part.strip()]


def rendered_citations(system, markdown):
    """The citation IDs the report shows for each statement, by kind and in order."""
    sections = parse_sections(markdown)
    shown = {}
    if system == "adaptive":
        for heading, kind in ADAPTIVE_SUBSECTIONS:
            items = sections.get(f"Cross-Publication Evidence Assessment / {heading}", {"items": []})["items"]
            shown[kind] = [ids for ids in map(_cited, items) if ids is not None]
        return shown
    for item in sections.get("Research Findings and Evidence Gaps", {"items": []})["items"]:
        ids = _cited(item)
        if ids is not None:
            shown.setdefault("evidence_gaps" if item.startswith("Evidence gap: ") else "claims", []).append(ids)
    for item in sections.get("Research Assessment", {"items": []})["items"]:
        ids = _cited(item)
        if ids is None:
            continue
        kind = next((k for prefix, k in BASELINE_PREFIXES if item.startswith(prefix)), "limitations")
        shown.setdefault(kind, []).append(ids)
    return shown


def _squash(value):
    # Spaces are dropped as well, because Markdown emphasis can remove the
    # characters that normalisation would have turned into spaces.
    return normalise_text(value).replace(" ", "")


def _mentions(entry, pid):
    return re.search(re.escape(pid) + r"(?!\w)", entry) is not None


def bibliography_records(inputs, markdown):
    """Each entry shows the record its ID stands for, in the list it belongs to (ADR-004, C).

    A cited record belongs under References, any other under Bibliography.
    """
    references, others = reference_entries(parse_sections(markdown))
    items = references + others
    records = list({p.get("publication_id"): p for p in inputs["saved_records"]}.values())
    cited = {str(pid) for _, _, item in inputs["statements"] for pid in item.get("citation_ids") or []}

    def shown(entries):
        return [str(r.get("publication_id")) for entry in entries for r in records
                if r.get("publication_id") and _mentions(entry, str(r["publication_id"]))]

    expected = [str(r.get("publication_id")) for r in records]
    checks = [{"field": "reference_lists",
               "state": {"references": [i for i in expected if i in cited],
                         "bibliography": [i for i in expected if i not in cited]},
               "rendered": {"references": shown(references), "bibliography": shown(others)}}]
    checks[0]["result"] = "pass" if checks[0]["state"] == checks[0]["rendered"] else "mismatch"
    for record in records:
        pid = str(record.get("publication_id") or "")
        entries = [item for item in items if pid and _mentions(item, pid)]
        check = {"field": "bibliography_record", "publication_id": pid, "entries": len(entries)}
        if len(entries) != 1:
            checks.append({**check, "result": "mismatch"})
            continue
        entry, squashed = entries[0], _squash(entries[0])
        missing = []
        if record.get("title") and _squash(record["title"]) not in squashed:
            missing.append("title")
        authors = record.get("authors") or []
        authors = [a for a in (authors.split(";") if isinstance(authors, str) else authors) if str(a).strip()]
        if any(_squash(a) not in squashed for a in authors):
            missing.append("authors")
        if record.get("publication_year") and str(record["publication_year"]) not in entry:
            missing.append("publication_year")
        if record.get("doi") and normal_doi(record["doi"]) not in entry.lower():
            missing.append("doi")
        checks.append({**check, "result": "mismatch" if missing else "pass",
                       **({"not_shown": missing} if missing else {})})
    return checks


def consistency_checks(inputs, draft, rerendered):
    """The rendered report against the state; a mismatch is a bug in our code."""
    checks = []
    rendered = rendered_values(inputs["system"], draft)
    for field, expected in inputs["expected"].items():
        if expected is None and field in ("coverage_counts",):
            checks.append({"field": field, "result": "not_available"})
            continue
        actual = rendered.get(field)
        checks.append({"field": field, "state": expected, "rendered": actual,
                       "result": "pass" if actual == expected else "mismatch"})
    shown = rendered_citations(inputs["system"], draft)
    for kind in (*STATEMENT_KINDS, "assessment"):
        expected = [list(item.get("citation_ids") or []) for k, _, item in inputs["statements"] if k == kind]
        actual = shown.get(kind, [])
        checks.append({"field": f"citations.{kind}", "state": expected, "rendered": actual,
                       "result": "pass" if actual == expected else "mismatch"})
    checks.extend(bibliography_records(inputs, draft))
    checks.append({"field": "deterministic_rerender", "result": "pass" if rerendered == draft else "mismatch"})
    return checks


def text_flags(inputs, run_id=None):
    """LLM-written text against the state: candidate flags for human review, never edits.

    Each flag has a stable ID built from the run, the check, the statement and
    its index, so a person can confirm or reject it by ID (ADR-004; how is
    defined in the experiment plan, ADR-003).
    """
    flags = []
    evidence_size = len(inputs["evidence"])
    sufficient = inputs["evidence_sufficient"]
    for kind, index, item in inputs["statements"]:
        text = str(item.get("text") or "")
        cited = len(set(item.get("citation_ids") or []))
        for match in COUNT_PATTERN.finditer(text):
            raw = match.group(1).lower()
            number = int(raw) if raw.isdigit() else NUMBER_WORDS[raw]
            base = {"item": kind, "index": index, "excerpt": match.group(0), "stated": number}
            if number > evidence_size:
                flags.append({**base, "kind": "count_exceeds_evidence_set", "authoritative": evidence_size})
            elif number > cited:
                flags.append({**base, "kind": "count_exceeds_citations", "authoritative": cited})
        if kind == "assessment" and sufficient is not None:
            says_insufficient = bool(INSUFFICIENT.search(text))
            says_sufficient = bool(SUFFICIENT.search(text)) and not says_insufficient
            if (sufficient and says_insufficient) or (not sufficient and says_sufficient):
                match = (INSUFFICIENT if sufficient else SUFFICIENT).search(text)
                flags.append({"item": kind, "index": index, "kind": "sufficiency_wording",
                              "excerpt": match.group(0), "authoritative": sufficient})
    seen = Counter()
    for flag in flags:
        key = (flag["kind"], flag["item"], flag["index"])
        seen[key] += 1
        flag.update(id=f"{run_id or inputs['system']}:{flag['kind']}:{flag['item']}:{flag['index']}:{seen[key]}",
                    status="candidate")
    return flags


# --- A. Citation integrity ------------------------------------------------

def citation_integrity(inputs, bibliography):
    """Each cited ID resolves to the record that was supplied to the synthesis call.

    ID membership is also enforced by the output schema, so that part is
    defence in depth against a schema or model change. The external question
    is answered by bibliographic accuracy: its outcome is referenced here, not
    looked up or counted again (ADR-004).
    """
    if not inputs["statements"]:
        return {"status": "not_applicable", "citations": []}
    if inputs.get("supplied") is None:
        return {"status": "not_checked", "reason": "no_supplied_snapshot", "citations": []}
    supplied = {r.get("publication_id"): r for r in inputs["supplied"]}
    outcomes = {r.get("publication_id"): r.get("outcome") for r in bibliography}
    citations = []
    for kind, index, item in inputs["statements"]:
        for cited in item.get("citation_ids") or []:
            saved = [p for p in inputs["saved_records"] if p.get("publication_id") == cited]
            entry = {"item": kind, "index": index, "publication_id": cited,
                     "bibliographic_accuracy": outcomes.get(cited)}
            if cited not in supplied:
                entry["result"] = "not_supplied"
            elif not saved:
                entry["result"] = "not_in_saved_evidence"
            elif len(saved) > 1:
                entry["result"] = "duplicate_saved_record"
            else:
                changed = [f for f in RECORD_FIELDS if saved[0].get(f) != supplied[cited].get(f)]
                entry["result"] = "record_changed" if changed else "pass"
                if changed:
                    entry["changed_fields"] = changed
            citations.append(entry)
    failed = any(c["result"] != "pass" for c in citations)
    return {"status": "fail" if failed else "pass", "schema_enforces_membership": True,
            "citations": citations}


# --- B. Bibliographic accuracy ----------------------------------------------

def check_reference(publication, client):
    """verified, conflict_found or unresolved; not_checked when no lookup was run."""
    pid = publication.get("publication_id")
    raw = publication.get("doi")
    record = {"publication_id": pid, "doi": normal_doi(raw) or None, "source": "crossref",
              "fields_compared": [], "fields_not_compared": {}, "conflicts": [], "ambiguous": [],
              "notes": []}
    if not raw:
        return {**record, "outcome": "unresolved", "reason": "no_doi"}
    doi = well_formed_doi(raw)
    if doi is None:
        return {**record, "outcome": "unresolved", "reason": "no_doi", "detail": "malformed"}
    if client is None:
        return {**record, "outcome": "not_checked", "reason": "lookups_not_run"}
    response = client.lookup(doi)
    record.update(pool=response.get("pool"), cache=response.get("source") == "cache",
                  source_url=f"https://api.crossref.org/works/{doi}")
    if response["result"] != "found":
        return {**record, "outcome": "unresolved", "reason": response["result"]}
    message = response["message"]

    def compared(field, result, ours, theirs, **extra):
        if result["result"] == "not_checked":
            record["fields_not_compared"][field] = result["reason"]
            return
        record["fields_compared"].append(field)
        if result["result"] == "conflict":
            record["conflicts"].append({"field": field, "openalex": ours, "crossref": theirs, **extra})
        elif result["result"] == "ambiguous":
            record["ambiguous"].append({"field": field, "reason": result["reason"],
                                        "openalex": ours, "crossref": theirs})
        elif result.get("note"):
            # Informational only: shown next to the reference, never a change of outcome (ADR-004).
            record["notes"].append({"field": field, "reason": result["note"], "openalex": ours,
                                    "crossref": theirs, **extra})

    same_doi = normal_doi(message.get("DOI")) == doi
    compared("doi", {"result": "match" if same_doi else "conflict"}, doi, message.get("DOI"))
    titles = message.get("title") or []
    subtitles = message.get("subtitle") or []
    if titles:
        title = compare_titles(publication.get("title"), titles[0], subtitles[0] if subtitles else None)
        record["title_match"] = title
        compared("title", title, publication.get("title"), title.get("crossref", titles[0]),
                 ratio=title.get("ratio"), **({"reason": title["reason"]} if title.get("reason") else {}))
    else:
        record["fields_not_compared"]["title"] = "no_crossref_title"
    authors = compare_authors(publication.get("authors"), message.get("author"))
    compared("authors", authors, authors.get("openalex", publication.get("authors")),
             authors.get("crossref", [a.get("family") or a.get("name") for a in message.get("author") or []
                                      if isinstance(a, dict)]),
             **{k: authors[k] for k in ("openalex_count", "crossref_count", "differing_positions") if k in authors})
    year = compare_year(publication.get("publication_year"), message)
    if year["result"] != "not_checked":
        record["year_match"] = year
    compared("year", year, publication.get("publication_year"), year.get("crossref"))
    container = message.get("container-title") or []
    venue = compare_venue(publication.get("venue"), container)
    compared("venue", venue, publication.get("venue"), container[0] if container else None)
    if record["conflicts"]:
        return {**record, "outcome": "conflict_found"}
    if record["ambiguous"]:
        return {**record, "outcome": "unresolved", "reason": "ambiguous_field",
                "ambiguous_fields": [a["field"] for a in record["ambiguous"]]}
    return {**record, "outcome": "verified"}


# --- Outcomes and metrics ---------------------------------------------------

def metrics(bibliography, flags, failures, integrity=None):
    outcomes = Counter(r["outcome"] for r in bibliography)
    reasons = Counter(r["reason"] for r in bibliography if r["outcome"] == "unresolved")
    citations = (integrity or {}).get("citations", [])
    return {
        "citation_integrity": {"citations": len(citations),
                               "failures": sum(c["result"] != "pass" for c in citations),
                               "failures_by_kind": dict(sorted(Counter(
                                   c["result"] for c in citations if c["result"] != "pass").items()))},
        "bibliography": {"references": len(bibliography), **{k: outcomes.get(k, 0) for k in
                         ("verified", "conflict_found", "unresolved", "not_checked")},
                         "unresolved_by_reason": dict(sorted(reasons.items()))},
        "conflicts_by_field": dict(sorted(Counter(c["field"] for r in bibliography
                                                  for c in r["conflicts"]).items())),
        "ambiguous_by_field": dict(sorted(Counter(a["field"] for r in bibliography
                                                  for a in r.get("ambiguous", [])).items())),
        "notes_by_reason": dict(sorted(Counter(n["reason"] for r in bibliography
                                               for n in r.get("notes", [])).items())),
        # Candidates for human review; only confirmed flags count in results (ADR-004).
        "candidate_flags": len(flags),
        "candidate_flags_by_kind": dict(sorted(Counter(f["kind"] for f in flags).items())),
        "rendering_failures": len(failures),
    }


def verify(inputs, draft, rerendered, *, client=None, extra_failures=()):
    """Run checks A, B and C. client=None skips the Crossref lookups (a checkpoint)."""
    structure = report_structure(draft, inputs["headings"])
    checks = consistency_checks(inputs, draft, rerendered)
    # The draft identifies the run: the same run re-verified gets the same flag IDs.
    flags = text_flags(inputs, f"{inputs['system']}-{hashlib.sha256(draft.encode()).hexdigest()[:12]}")
    bibliography = [check_reference(p, client) for p in inputs["evidence"]]
    integrity_check = citation_integrity(inputs, bibliography)
    failures = [{"check": "consistency", **c} for c in checks if c["result"] == "mismatch"]
    if structure != "pass":
        failures.append({"check": "report_structure", "result": "fail"})
    failures.extend(extra_failures)
    exhausted = any(r.get("reason") == "time_budget_exhausted" for r in bibliography)
    status = "partial" if client is None or exhausted else "completed"
    # A citation that no longer resolves to its supplied record is, like a
    # rendering failure, a bug in our own code (ADR-004).
    integrity = not failures and integrity_check["status"] != "fail"
    result = {
        "verifier_version": VERIFIER_VERSION,
        "system": inputs["system"],
        "verification_status": status,
        "integrity_passed": integrity,
        # Kept for compatibility; it now means integrity_passed (ADR-004).
        "mechanical_checks_passed": integrity,
        "rendering_failures": failures,
        "report_structure": structure,
        "consistency": {"rendered_values": checks, "text_flags": flags},
        "bibliography": bibliography,
        "evidence_set": [p.get("publication_id") for p in inputs["evidence"]],
        "claim_support": "not_checked",
        "citation_integrity": integrity_check,
        # Replaces the baseline's earlier "not_performed" once lookups run.
        "online_reference_lookup": "not_performed" if client is None else "crossref",
        "crossref": ({"lookups": "not_run"} if client is None else
                     {"pool": client.pool, "requests": client.requests, "cache_hits": client.cache_hits,
                      "time_budget_seconds": client.time_budget_seconds}),
    }
    result["metrics"] = metrics(bibliography, flags, failures, integrity_check)
    return result


def failed_verification(system, error):
    """The verifier itself raised: the run still writes its report (ADR-004)."""
    return {"verifier_version": VERIFIER_VERSION, "system": system, "verification_status": "failed",
            "integrity_passed": None, "mechanical_checks_passed": False,
            "error": {"type": type(error).__name__}, "rendering_failures": [], "bibliography": [],
            "consistency": {"rendered_values": [], "text_flags": []}, "claim_support": "not_checked",
            "citation_integrity": {"status": "not_checked", "reason": "verifier_failed", "citations": []},
            "metrics": metrics([], [], [])}


def crossref_client(tracker=None, **kwargs):
    return CrossrefClient(mailto=os.environ.get("CROSSREF_MAILTO"), tracker=tracker, **kwargs)


def flag_sentence(flag):
    """A candidate flag in words: a possible inconsistency, not a stated contradiction."""
    quoted = f" (\"{flag['excerpt']}\")" if flag.get("excerpt") else ""
    if flag.get("kind") == "sufficiency_wording":
        said = "insufficient" if flag.get("authoritative") else "sufficient"
        return (f"Possible inconsistency, for review: the text may say the evidence is {said}{quoted}, "
                f"while the state records evidence_sufficient = {flag.get('authoritative')}")
    return (f"Possible inconsistency, for review: the text states {flag.get('stated')}{quoted}, "
            f"while the state records {flag.get('authoritative')}")


def verification_section(verification):
    """Markdown summary appended to the final report.md (the draft is kept as is)."""
    m = verification.get("metrics", {})
    bib = m.get("bibliography", {})
    lines = ["", "## Verification", "",
             f"- **Verification status:** `{verification.get('verification_status')}`",
             f"- **Integrity passed:** {verification.get('integrity_passed')}",
             f"- **Rendering failures:** {m.get('rendering_failures', 0)}",
             f"- **Citation integrity:** {(verification.get('citation_integrity') or {}).get('status')}",
             f"- **References:** {bib.get('references', 0)} (verified {bib.get('verified', 0)}, "
             f"conflict found {bib.get('conflict_found', 0)}, unresolved {bib.get('unresolved', 0)})",
             f"- **Possible inconsistencies in the generated text, for review:** {m.get('candidate_flags', 0)}",
             "- Claim support is not checked automatically."]
    for flag in (verification.get("consistency") or {}).get("text_flags", []):
        lines.append(f"- {flag_sentence(flag)} (`{flag.get('id')}`)")
    for ref in verification.get("bibliography", []):
        detail = ref["outcome"] + (f" ({ref['reason']})" if ref.get("reason") else "")
        detail += "".join(f"; note: {n['reason']}" for n in ref.get("notes", []))
        lines.append(f"- {ref.get('publication_id')}: {detail}")
    if verification.get("error"):
        lines.append(f"- Verifier error: {verification['error']['type']}")
    return "\n".join(lines) + "\n"
