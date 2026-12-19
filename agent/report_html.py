"""Self-contained HTML report for a human reader, shared by both systems (ADR-004).

Titles, abstracts and all generated text are untrusted: every value is escaped
with html.escape, and links are built only from validated identifiers, never
from a URL found in the data. No JavaScript, external fonts or assets.
"""
from html import escape
from urllib.parse import quote

from agent.crossref import well_formed_doi
from agent.fixed_search import work_id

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


def _flag_lines(flags):
    return "".join(f'<br><span class="flag">Review flag ({_e(f["kind"])}): stated {_e(f.get("stated"))}; '
                   f'state value {_e(f.get("authoritative"))}</span>' if "stated" in f else
                   f'<br><span class="flag">Review flag ({_e(f["kind"])}): the state records '
                   f'evidence_sufficient = {_e(f.get("authoritative"))}</span>' for f in flags)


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
    title = outcome.get("title_match") or {}
    if title.get("result") == "match_minor_difference":
        out.append(f'<br><span class="flag">Title differs slightly from Crossref: {_e(title.get("crossref"))}</span>')
    out.append("</li>")
    return out


def render_html(view):
    """view: question, system, status, statements, evidence, verification, footer, warnings."""
    verification = view.get("verification") or {}
    evidence = view.get("evidence") or []
    anchors = {work_id(p.get("publication_id")) for p in evidence} - {None}
    flags = (verification.get("consistency") or {}).get("text_flags", [])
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
           f"<dt>Run status</dt><dd>{_e(view.get('status'))}</dd>",
           f"<dt>Verification</dt><dd>{_e(verification.get('verification_status'))}; integrity "
           f"{'passed' if verification.get('integrity_passed') else 'not passed'}; citation integrity "
           f"{_e((verification.get('citation_integrity') or {}).get('status', 'not_checked'))}; "
           f"{_e(metrics.get('consistency_flags', 0))} review flag(s); references verified "
           f"{_e(bib.get('verified', 0))} of {_e(bib.get('references', 0))}</dd>",
           "</dl>"]
    for warning in view.get("warnings") or []:
        out.append(f'<p class="flag">{_e(warning)}</p>')
    out.append('<p class="note">Preliminary; claim support not checked automatically. '
               "Based on titles, metadata and abstracts only.</p></section></header>", )
    out.append("<main>")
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
            own = [f for f in flags if f.get("item") == kind and f.get("index") == index]
            out.append(f"<li>{_e(item.get('text'))}{_citations(item.get('citation_ids'), anchors)}"
                       f"{_flag_lines(own)}</li>")
        out.append("</ul></section>")
    if view.get("evidence_sufficient") is not None:
        verdict = ("Sufficient for a qualified preliminary answer" if view["evidence_sufficient"]
                   else "Insufficient evidence for a qualified answer")
        out.append(f"<p><strong>Evidence sufficiency (model assessment):</strong> {_e(verdict)}</p>")
    cited = {str(pid) for _, _, item in view.get("statements") or [] for pid in item.get("citation_ids") or []}
    # Cited publications under References; every other one in the evidence
    # under Bibliography, so none is left out of the report (ADR-004).
    for section, heading, chosen, empty in (
            ("references", "References", [p for p in evidence if str(p.get("publication_id")) in cited],
             "No publication is cited in this report."),
            ("bibliography", "Bibliography", [p for p in evidence if str(p.get("publication_id")) not in cited],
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
    out.append("</main>")
    footer = view.get("footer") or {}
    out.append("<footer>" + " · ".join(f"{_e(k)}: {_e(v)}" for k, v in footer.items()) + "</footer>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"


def adaptive_view(state, verification, inputs, footer):
    budget = state.get("budget_reserve") or {}
    return {"question": state.get("research_question"), "system": "Adaptive agent",
            "status": (state.get("execution") or {}).get("status"), "statements": inputs["statements"],
            "evidence": inputs["evidence"], "evidence_sufficient": inputs["evidence_sufficient"],
            "verification": verification, "warnings": list(budget.get("warnings") or []), "footer": footer}


def baseline_view(state, verification, inputs, footer):
    return {"question": state.get("research_question"), "system": "Fixed-search baseline",
            "status": (state.get("execution") or {}).get("status"), "statements": inputs["statements"],
            "evidence": inputs["evidence"], "evidence_sufficient": inputs["evidence_sufficient"],
            "verification": verification, "warnings": [], "footer": footer}
