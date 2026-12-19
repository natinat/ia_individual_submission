"""HTML report: untrusted text stays inert, links come only from validated IDs (ADR-004)."""
import re
from html.parser import HTMLParser

from agent.report_html import doi_link, openalex_link, render_html

HOSTILE = '<script>alert("x")</script> "quoted" \'single\' javascript:alert(1)'


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.hrefs, self.ids = [], [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if 'href' in attrs:
            self.hrefs.append(attrs['href'])
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        assert not any(name.startswith('on') for name in attrs), attrs


def view(**changes):
    evidence = [
        {'publication_id': 'W1', 'title': 'Trusted title', 'authors': ['A. Author'], 'publication_year': 2023,
         'doi': '10.18653/v1/2023.findings-emnlp.467'},
        {'publication_id': 'https://openalex.org/W2', 'title': HOSTILE, 'abstract': HOSTILE,
         'authors': [HOSTILE], 'publication_year': 2020, 'doi': 'javascript:alert(1)',
         'url': 'javascript:alert(1)'},
    ]
    statements = [('claims', 0, {'text': HOSTILE, 'citation_ids': ['W1', 'W2', 'javascript:alert(1)']}),
                  ('assessment', 0, {'text': 'Overall assessment.', 'citation_ids': ['W1']})]
    verification = {
        'verification_status': 'completed', 'integrity_passed': True,
        'consistency': {'rendered_values': []},
        'bibliography': [
            {'publication_id': 'W1', 'outcome': 'conflict_found',
             'conflicts': [{'field': 'title', 'openalex': 'Trusted title', 'crossref': HOSTILE}]},
            {'publication_id': 'https://openalex.org/W2', 'outcome': 'unresolved', 'reason': 'no_doi',
             'conflicts': []}],
        'metrics': {'bibliography': {'references': 2, 'verified': 0}},
    }
    result = {'question': HOSTILE, 'system': 'Adaptive agent', 'status': 'coverage_met',
              'statements': statements, 'evidence': evidence,
              'sufficiency': {'format': 3, 'level': 'partial', 'source': 'model'},
              'verification': verification, 'warnings': [HOSTILE],
              'footer': {'Model': 'gpt-6-luna', 'Limits': HOSTILE, 'Date': '2026-12-19', 'Code version': 'abc1234'}}
    result.update(changes)
    return result


def parsed(page):
    collector = Collector()
    collector.feed(page)
    return collector


def test_untrusted_text_renders_as_inert_text():
    page = render_html(view())
    tags = parsed(page).tags
    assert 'script' not in tags and '<script>' not in page
    assert '&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;' in page
    assert '&#x27;single&#x27;' in page
    assert 'javascript:' not in ' '.join(parsed(page).hrefs)


def test_links_are_built_only_from_validated_identifiers():
    page = render_html(view())
    hrefs = parsed(page).hrefs
    assert sorted(set(hrefs)) == ['#ref-W1', '#ref-W2', 'https://doi.org/10.18653/v1/2023.findings-emnlp.467',
                                  'https://openalex.org/W1', 'https://openalex.org/W2']
    # An ID that is not a work ID is shown, escaped, without a link.
    assert '<span class="unlinked">javascript:alert(1)</span>' in page


def test_link_builders_reject_anything_but_identifiers():
    assert doi_link('javascript:alert(1)') is None
    assert doi_link('https://doi.org/10.1234/x"onmouseover="y') == 'https://doi.org/10.1234/x%22onmouseover%3D%22y'
    assert openalex_link('https://openalex.org/W12') == 'https://openalex.org/W12'
    assert openalex_link('W12"><script>') is None


def test_page_is_self_contained():
    page = render_html(view())
    tags = parsed(page).tags
    assert not {'script', 'link', 'img', 'iframe', 'object', 'embed'} & set(tags)
    assert '<style>' in page and '@media print' in page
    assert not re.search(r'(src|@import|url\()', page.split('</style>')[0].split('<style>')[1])


def test_layout_summary_sections_bibliography_footer():
    page = render_html(view())
    collector = parsed(page)
    assert collector.tags.count('h1') == 1
    assert {'claims', 'assessment', 'bibliography', 'ref-W1', 'ref-W2'} <= set(collector.ids)
    summary = page.split('<main>')[0]
    assert 'Run status' in summary and 'coverage_met' in summary and 'Verification' in summary
    assert 'claim support not checked automatically' in summary
    assert 'Review flag' not in page and 'review flag' not in page
    assert ('<strong>Evidence sufficiency (model assessment):</strong> Partial (the retrieved studies answer '
            'some parts of the question, but important parts have no evidence).') in page
    assert 'Crossref: conflict_found' in page and 'Crossref: unresolved (no_doi)' in page
    malformed = view()
    malformed['verification']['bibliography'][1]['detail'] = 'malformed'
    assert 'Crossref: unresolved (no_doi, malformed)' in render_html(malformed)
    assert '<footer>' in page and 'Code version: abc1234' in page


def test_unresolved_fields_are_shown_for_manual_review_and_escaped():
    page_view = view()
    page_view['verification']['citation_integrity'] = {'status': 'pass'}
    page_view['verification']['bibliography'][0] = {
        'publication_id': 'W1', 'outcome': 'unresolved', 'reason': 'ambiguous_field', 'conflicts': [],
        'ambiguous': [{'field': 'venue', 'reason': 'venue_differs', 'openalex': 'Findings of ACL',
                       'crossref': HOSTILE}]}
    page = render_html(page_view)
    assert 'citation integrity pass' in page.split('<main>')[0]
    assert 'Crossref: unresolved (ambiguous_field)' in page
    assert '<caption>Unresolved, for manual review</caption>' in page
    assert '<td>venue</td><td>Findings of ACL</td>' in page and '<script>' not in page


def test_cited_publications_are_references_and_the_rest_are_in_the_bibliography():
    page_view = view(statements=[('assessment', 0, {'text': 'Overall assessment.', 'citation_ids': ['W1']})])
    page = render_html(page_view)
    references = page.split('<section id="references">')[1].split('</section>')[0]
    bibliography = page.split('<section id="bibliography">')[1].split('</section>')[0]
    assert 'id="ref-W1"' in references and 'id="ref-W2"' not in references
    assert 'id="ref-W2"' in bibliography and 'no statement cites' in bibliography
    assert '<a href="#ref-W1">W1</a>' in page
