"""Self-contained HTML report for a human reader, shared by both systems (ADR-004).

Titles, abstracts and all generated text are untrusted: every value is escaped
with html.escape, and links are built only from validated identifiers, never
from a URL found in the data. No JavaScript, external fonts or assets.
"""
from html import escape
from urllib.parse import quote

from agent.crossref import well_formed_doi
from agent.fixed_search import work_id
from agent.report_status import (adaptive_assessment_sentence, adaptive_status_sentence,
                                 baseline_assessment_sentence, baseline_assessment_status,
                                 baseline_status_sentence)
from agent.report_write import (MIN_MAPPED_PUBLICATIONS, NOT_PASSED_HEADING, assessment_split, coverage_counts,
                                 not_passed_note)
from agent.sufficiency import LEGACY_VERDICT, MODEL, NO_EVIDENCE_RULE, PLAIN_WORDS, SUFFICIENCY_FORMAT_VERSION

SECTIONS = (("claims", "Findings"), ("evidence_gaps", "Evidence gaps"), ("limitations", "Limitations"),
            ("contradictions", "Contradictions"), ("assessment", "Assessment"),
            ("recommendations", "Recommendations"))

CSS = """
body{font-family:Georgia,'Times New Roman',serif;max-width:52rem;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1b1b1b}
h1{font-size:1.6rem}h2{font-size:1.25rem;border-bottom:1px solid #ccc;padding-bottom:.2rem;margin-top:2rem}
.summary{border:1px solid #bbb;padding:.75rem 1rem;background:#f6f6f2}
.summary dt{font-weight:bold;float:left;clear:left;width:11rem}.summary dd{margin-left:11.5rem}
.note{font-style:italic}.flag{color:#7a3b00;background:#fff4e0;padding:.1rem .4rem;font-size:.9rem}
.outcome{font-size:.9rem;padding:.05rem .35rem;border:1px solid #999}
.verified{background:#e8f4e8}.conflict_found{background:#fdeaea}.unresolved,.not_checked{background:#f0f0f0}
table{border-collapse:collapse;font-size:.9rem}td,th{border:1px solid #ccc;padding:.2rem .4rem;text-align:left}
.raw{display:block;font-size:.75rem;color:#555;font-family:monospace}
footer{margin-top:3rem;font-size:.85rem;color:#444;border-top:1px solid #ccc;padding-top:.5rem}
@media print{body{max-width:none;margin:0}a{color:inherit}.summary{background:none}}
"""


def _e(value):
    return escape("" if value is None else str(value), quote=True)


def doi_link(value):
    doi = well_formed_doi(value)
    return None if doi is None else "https://doi.org/" + quote(doi, safe="/:;()._-")


def openalex_link(value):
    pid = work_id(value)
    return None if pid is None else f"https://openalex.org/{pid}"


def _citations(ids, anchors):
    parts = []
    for raw in ids or []:
        pid = work_id(raw)
        if pid and pid in anchors:
            parts.append(f'<a href="#ref-{pid}">{_e(pid)}</a>')
        else:
            parts.append(f'<span class="unlinked">{_e(raw)}</span>')
    return " [" + ", ".join(parts) + "]" if parts else ""


def _sufficiency(view):
    """The level and its plain-words definition; an old state keeps its yes/no wording, marked (ADR-006)."""
    view = view or {}
    if view.get("format") == SUFFICIENCY_FORMAT_VERSION and view.get("level"):
        source = NO_EVIDENCE_RULE if view.get("source") == "rule" else MODEL
        return (f"<p><strong>Evidence sufficiency ({_e(source)}):</strong> {_e(view['level'].capitalize())} "
                f"({_e(PLAIN_WORDS[view['level']])}).</p>")
    if view.get("format") == "yes_no" and isinstance(view.get("value"), bool):
        return (f"<p><strong>Evidence sufficiency ({MODEL}, old yes/no format):</strong> "
                f"{_e(LEGACY_VERDICT[view['value']])}</p>")
    return ""


def _reference_item(publication, outcomes):
    out = []
    pid = work_id(publication.get("publication_id"))
    authors = publication.get("authors") or []
    authors = "; ".join(authors) if isinstance(authors, list) else str(authors)
    links = []
    if doi_link(publication.get("doi")):
        links.append(f'<a href="{_e(doi_link(publication.get("doi")))}">DOI: {_e(well_formed_doi(publication.get("doi")))}</a>')
    if openalex_link(pid):
        links.append(f'<a href="{_e(openalex_link(pid))}">OpenAlex: {_e(pid)}</a>')
    outcome = outcomes.get(publication.get("publication_id"), {})
    status = outcome.get("outcome", "not_checked")
    reason = ", ".join(str(outcome[k]) for k in ("reason", "detail") if outcome.get(k))
    detail = f" ({_e(reason)})" if reason else ""
    anchor = f' id="ref-{pid}"' if pid else ""
    out.append(f"<li{anchor}><strong>{_e(publication.get('title') or 'Untitled')}</strong>. "
               f"{_e(authors or 'Authors unavailable')} ({_e(publication.get('publication_year') or 'n.d.')}). "
               f"{' · '.join(links)} <span class=\"outcome {_e(status)}\">Crossref: {_e(status)}{detail}</span>")
    if outcome.get("conflicts"):
        out.append("<table><tr><th>Field</th><th>OpenAlex</th><th>Crossref</th></tr>")
        for c in outcome["conflicts"]:
            out.append(f"<tr><td>{_e(c['field'])}</td><td>{_e(c['openalex'])}</td><td>{_e(c['crossref'])}</td></tr>")
        out.append("</table>")
    if outcome.get("ambiguous"):
        out.append("<table><caption>Unresolved, for manual review</caption>"
                   "<tr><th>Field</th><th>OpenAlex</th><th>Crossref</th></tr>")
        for a in outcome["ambiguous"]:
            out.append(f"<tr><td>{_e(a['field'])}</td><td>{_e(a['openalex'])}</td><td>{_e(a['crossref'])}</td></tr>")
        out.append("</table>")
    if outcome.get("reason") == "no_doi":
        # Nothing was compared, so there is no table; say why instead.
        why = ("the DOI in OpenAlex is not well formed" if outcome.get("detail") == "malformed"
               else "no DOI in OpenAlex")
        out.append(f'<br><span class="note">Not checked against Crossref: {why}.</span>')
    for note in outcome.get("notes") or []:
        if note.get("reason") == "venue_contains_other":
            out.append(f'<br><span class="note">Note (venue): one venue name contains the other. '
                       f'OpenAlex: {_e(note.get("openalex"))}. Crossref: {_e(note.get("crossref"))}.</span>')
            continue
        out.append(f'<br><span class="note">Note ({_e(note["field"])}): the lists differ after the first author. '
                   f'OpenAlex: {_e("; ".join(map(str, note.get("openalex") or [])))}. '
                   f'Crossref: {_e("; ".join(map(str, note.get("crossref") or [])))}.</span>')
    title = outcome.get("title_match") or {}
    if title.get("result") == "match_minor_difference":
        out.append(f'<br><span class="flag">Title differs slightly from Crossref: {_e(title.get("crossref"))}</span>')
    out.append("</li>")
    return out


def _status(sentence, raw):
    """A readable sentence, with the raw status beside it for traceability."""
    return f'{_e(sentence)}<small class="raw">status: {_e(raw)}</small>'


def _plan_section(plan):
    out = ['<section id="research-plan"><h2>Research plan</h2>']
    subquestions = plan.get("subquestions") or []
    if subquestions:
        out.append("<h3>Subquestions</h3><ul>")
        out.extend(f"<li><strong>{_e(sqid)}:</strong> {_e(question)}</li>" for sqid, question in subquestions)
        out.append("</ul>")
    if "iterations" in plan:
        out.append("<h3>Searches run, by iteration</h3>")
        if not plan["iterations"]:
            out.append("<p>No search was run.</p>")
        for iteration, searches in plan["iterations"]:
            out.append(f"<p>Iteration {_e(iteration)}</p><table><tr><th>Query</th><th>For subquestions</th>"
                       "<th>Results</th></tr>")
            out.extend(f"<tr><td>{_e(q['query'])}</td><td>{_e(', '.join(q['subquestion_ids']))}</td>"
                       f"<td>{_e(q['results_count'])}</td></tr>" for q in searches)
            out.append("</table>")
    if "fixed_queries" in plan:
        out.append("<p>The baseline has no subquestions: it runs a fixed list of queries, in order.</p>"
                   "<table><tr><th>Fixed query</th><th>Results</th><th>Status</th></tr>")
        out.extend(f"<tr><td>{_e(q['query'])}</td><td>{_e(q['results_count'])}</td><td>{_e(q['status'])}</td></tr>"
                   for q in plan["fixed_queries"])
        out.append("</table>")
    out.append("</section>")
    return out


def _coverage_section(coverage):
    out = ['<section id="evidence-coverage"><h2>Evidence coverage</h2>']
    if coverage.get("rows"):
        out.append(f"<p>Target: at least {_e(coverage['target'])} distinct relevant publications retrieved for "
                   "each subquestion. Meeting it is not proof that the evidence is sufficient.</p>"
                   "<table><tr><th>Subquestion</th><th>Relevant publications</th><th>Target</th>"
                   "<th>Status</th></tr>")
        out.extend(f"<tr><td>{_e(r['subquestion_id'])}</td><td>{_e(r['relevant'])}</td><td>{_e(r['target'])}</td>"
                   f"<td>{_e(r['status'])}</td></tr>" for r in coverage["rows"])
        out.append("</table>")
    if coverage.get("note"):
        out.append(f"<p>{_e(coverage['note'])}</p>")
    out.append(f"<p><strong>Stopping reason:</strong> {_status(coverage['stopping_reason'], coverage['status'])}</p>")
    out.append("</section>")
    return out


def render_html(view):
    """view: question, system, status, statements, evidence, verification, footer, warnings,
    plan, coverage, status_sentence, assessment_sentence, assessment_status."""
    verification = view.get("verification") or {}
    evidence = view.get("evidence") or []
    anchors = {work_id(p.get("publication_id")) for p in evidence} - {None}
    outcomes = {r.get("publication_id"): r for r in verification.get("bibliography", [])}
    metrics = verification.get("metrics") or {}
    bib = metrics.get("bibliography") or {}

    out = ["<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>Literature report: {_e(view.get('question'))}</title>", f"<style>{CSS}</style>",
           "</head>", "<body>", "<header>", "<h1>Preliminary literature report</h1>",
           '<section class="summary" aria-label="Summary"><dl>',
           f"<dt>Research question</dt><dd>{_e(view.get('question'))}</dd>",
           f"<dt>System</dt><dd>{_e(view.get('system'))}</dd>",
           f"<dt>Run status</dt><dd>{_status(view.get('status_sentence'), view.get('status'))}</dd>",
           f"<dt>Final assessment</dt><dd>{_status(view.get('assessment_sentence'), view.get('assessment_status'))}</dd>",
           f"<dt>Verification</dt><dd>{_e(verification.get('verification_status'))}; integrity "
           f"{'passed' if verification.get('integrity_passed') else 'not passed'}; citation integrity "
           f"{_e((verification.get('citation_integrity') or {}).get('status', 'not_checked'))}; "
           f"references verified "
           f"{_e(bib.get('verified', 0))} of {_e(bib.get('references', 0))}</dd>",
           "</dl>"]
    for warning in view.get("warnings") or []:
        out.append(f'<p class="flag">{_e(warning)}</p>')
    out.append('<p class="note">Preliminary; claim support not checked automatically. '
               "Based on titles, metadata and abstracts only.</p></section></header>", )
    out.append("<main>")
    if view.get("plan") is not None:
        out.extend(_plan_section(view["plan"]))
    if view.get("coverage") is not None:
        out.extend(_coverage_section(view["coverage"]))
    by_kind = {}
    for kind, index, item in view.get("statements") or []:
        by_kind.setdefault(kind, []).append((index, item))
    for kind, heading in SECTIONS:
        out.append(f'<section id="{kind}"><h2>{_e(heading)}</h2>')
        items = by_kind.get(kind, [])
        if not items:
            out.append("<p>None reported.</p></section>")
            continue
        out.append("<ul>")
        for index, item in items:
            out.append(f"<li>{_e(item.get('text'))}{_citations(item.get('citation_ids'), anchors)}</li>")
        out.append("</ul></section>")
    sufficiency = _sufficiency(view.get("sufficiency"))
    if sufficiency:
        out.append(sufficiency)
    cited = {str(pid) for _, _, item in view.get("statements") or [] for pid in item.get("citation_ids") or []}
    # Cited publications under References; every other one in the evidence
    # under "Retrieved but not cited" (report.md calls it Bibliography), so none
    # is left out of the report (ADR-004).
    for section, heading, chosen, empty in (
            ("references", "References", [p for p in evidence if str(p.get("publication_id")) in cited],
             "No publication is cited in this report."),
            ("bibliography", "Retrieved but not cited", [p for p in evidence if str(p.get("publication_id")) not in cited],
             "None: every one is cited above.")):
        out.append(f'<section id="{section}"><h2>{heading}</h2>')
        if section == "bibliography":
            out.append("<p>Publications in the evidence that no statement cites.</p>")
        if not chosen:
            out.append(f"<p>{empty}</p></section>")
            continue
        out.append("<ol>")
        for publication in chosen:
            out.extend(_reference_item(publication, outcomes))
        out.append("</ol></section>")
    if view.get("not_passed"):
        # Publications the cap kept from the assessment, so none is hidden (ADR-003).
        out.append(f'<section id="not-passed"><h2>{_e(NOT_PASSED_HEADING)}</h2>')
        out.append(f"<p>{_e(view.get('not_passed_note'))}</p><ol>")
        for publication in view["not_passed"]:
            out.extend(_reference_item(publication, outcomes))
        out.append("</ol></section>")
    out.append("</main>")
    footer = view.get("footer") or {}
    out.append("<footer>" + " · ".join(f"{_e(k)}: {_e(v)}" for k, v in footer.items()) + "</footer>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"


def adaptive_plan(state):
    """Subquestions and the searches run in each iteration, from the saved state."""
    plan = state.get("plan") or {}
    iterations = {}
    for record in state.get("search_history") or []:
        iterations.setdefault(record.get("iteration"), []).append({
            "query": record.get("query"),
            "subquestion_ids": list(record.get("subquestion_ids") or [record.get("subquestion_id")]),
            "results_count": record.get("results_count", 0)})
    return {"subquestions": [(sq.get("id"), sq.get("question")) for sq in plan.get("subquestions", [])
                             if isinstance(sq, dict)],
            "iterations": sorted(iterations.items(), key=lambda item: (item[0] is None, item[0] or 0))}


def adaptive_coverage(state):
    status = (state.get("execution") or {}).get("status")
    rows = [{"subquestion_id": sqid, "relevant": count, "target": MIN_MAPPED_PUBLICATIONS,
             "status": "Meets target" if count >= MIN_MAPPED_PUBLICATIONS else "Below target"}
            for sqid, count in coverage_counts(state).items()]
    return {"rows": rows, "target": MIN_MAPPED_PUBLICATIONS, "status": status,
            "stopping_reason": adaptive_status_sentence(state)}


def baseline_plan(state):
    history = {record.get("query"): record for record in state.get("search_history") or []}
    return {"subquestions": [],
            "fixed_queries": [{"query": query, "results_count": history.get(query, {}).get("results_count", 0),
                               "status": history.get(query, {}).get("status", "not_run")}
                              for query in state.get("queries") or []]}


def baseline_coverage(state):
    limit = (state.get("configuration") or {}).get("max_selected")
    note = (f"The baseline has no subquestions or coverage target. {len(state.get('publications') or [])} "
            f"publication(s) were retrieved after removing duplicates, and "
            f"{len(state.get('selected_publications') or [])} selected"
            + (f" (at most {limit})." if limit else "."))
    return {"rows": [], "note": note, "status": (state.get("execution") or {}).get("status"),
            "stopping_reason": baseline_status_sentence(state)}


def adaptive_view(state, verification, inputs, footer):
    budget = state.get("budget_reserve") or {}
    return {"question": state.get("research_question"), "system": "Adaptive agent",
            "status": (state.get("execution") or {}).get("status"),
            "status_sentence": adaptive_status_sentence(state),
            "assessment_status": (state.get("assessment_results") or {}).get("assessment_status", "not_run"),
            "assessment_sentence": adaptive_assessment_sentence(state),
            "plan": adaptive_plan(state), "coverage": adaptive_coverage(state),
            "statements": inputs["statements"],
            "evidence": inputs["evidence"], "sufficiency": inputs["sufficiency"],
            "not_passed": assessment_split(state)[1], "not_passed_note": not_passed_note(state),
            "verification": verification, "warnings": list(budget.get("warnings") or []), "footer": footer}


def baseline_view(state, verification, inputs, footer):
    return {"question": state.get("research_question"), "system": "Fixed-search baseline",
            "status": (state.get("execution") or {}).get("status"),
            "status_sentence": baseline_status_sentence(state),
            "assessment_status": baseline_assessment_status(state),
            "assessment_sentence": baseline_assessment_sentence(state),
            "plan": baseline_plan(state), "coverage": baseline_coverage(state),
            "statements": inputs["statements"],
            "evidence": inputs["evidence"], "sufficiency": inputs["sufficiency"],
            "verification": verification, "warnings": [], "footer": footer}
