"""Findings of live trial 1, offline: OpenAlex, OpenAI and Crossref are mocked.

R-017 (venue in the adaptive check), R-018 (run time and latency over the same
span), R-019 (plan and coverage in the HTML report), the status sentences and
the Crossref smoke script's pool.
"""
import json
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agent import baseline, controller, crossref, main as adaptive_main, openalex_retrieval
from agent.api_usage import APIUsageTracker, UsageLimits
from agent.planner import ResearchPlan, SearchQuery, Subquestion
from agent.report_finalise import run_time_text, verification_time_text
from agent.report_status import adaptive_status_sentence, baseline_status_sentence
from agent.shared_state import ExecutionState

QUESTION = 'What factors impact the sleeping habits of children aged 1-5 years?'
VENUE = 'Journal of Sleep Research'
WORKS = {
    1: ('Bedtime routines and toddler sleep', 'Alex Rivera', '10.1234/one'),
    2: ('Screen time and preschool sleep', 'Sam Okafor', '10.1234/two'),
    3: ('Noise at night and child sleep', 'Jo Lindqvist', '10.1234/three'),
}


def openalex_work(number):
    title, author, doi = WORKS[number]
    return {'id': f'https://openalex.org/W{number}', 'title': title,
            'abstract_inverted_index': {'Sleep': [0], 'evidence': [1]},
            'authorships': [{'author': {'display_name': author}}], 'publication_year': 2024,
            'doi': f'https://doi.org/{doi}', 'type': 'article', 'cited_by_count': 3,
            'primary_location': {'source': {'display_name': VENUE}}}


def crossref_message(number):
    title, author, doi = WORKS[number]
    return {'DOI': doi, 'title': [title], 'author': [{'family': author.split()[-1], 'sequence': 'first'}],
            'issued': {'date-parts': [[2024]]}, 'container-title': [VENUE]}


def install_services(monkeypatch):
    """OpenAlex returns works 1-3 for every query; Crossref knows all three DOIs."""
    reply = Mock(status_code=200)
    reply.json.return_value = {'results': [openalex_work(n) for n in WORKS]}
    monkeypatch.setattr(openalex_retrieval.requests, 'get', Mock(return_value=reply))
    by_doi = {WORKS[n][2]: crossref_message(n) for n in WORKS}

    def lookup(url, *, params, headers, timeout):
        doi = url.split('/works/', 1)[1]
        return (200, {}, {'message': by_doi[doi]}) if doi in by_doi else (404, {}, None)

    monkeypatch.setattr(crossref, '_http_get', lookup)


def install_adaptive_llm(monkeypatch):
    subquestions = [Subquestion(id='subq1', question='Which child-level factors matter?'),
                    Subquestion(id='subq2', question='Which family and environmental factors matter?')]
    plan = ResearchPlan(research_question=QUESTION, subquestions=subquestions,
                        search_queries=[SearchQuery(query='child factors sleep', subquestion_ids=['subq1']),
                                        SearchQuery(query='family environment sleep', subquestion_ids=['subq2'])],
                        reasoning='Two complementary aspects')

    def plan_research(request, tracker=None, **kwargs):
        return plan

    def screening(*, publications, **kwargs):
        return SimpleNamespace(results=[SimpleNamespace(
            publication_id=p['publication_id'], relevance_score=4, relevance_justification='Relevant',
            key_findings=['Finding'], gaps_by_subquestion={}) for p in publications])

    def assessment(*, publications, **kwargs):
        first = publications[0]['publication_id']
        return SimpleNamespace(model_dump=lambda: {
            'claims': [{'text': 'Routines were associated with sleep.', 'citation_ids': [first]}],
            'evidence_gaps': [], 'limitations': [], 'contradictions': [], 'recommendations': [],
            'evidence_sufficiency': 'sufficient',
            'assessment': {'text': 'A qualified preliminary answer is possible.', 'citation_ids': [first]}})

    monkeypatch.setattr(controller, 'plan_research', plan_research)
    monkeypatch.setattr(controller, 'search_openalex', openalex_retrieval.retrieve_publications)
    monkeypatch.setattr(controller, 'evaluate_screening_batch', screening)
    monkeypatch.setattr(controller, 'evaluate_assessment', assessment)


def install_baseline_llm(monkeypatch):
    def parse(**kwargs):
        claim = {'text': 'Routines were associated with sleep.', 'citation_ids': ['W1']}
        parsed = kwargs['text_format'].model_validate({
            'claims': [claim], 'evidence_gaps': [], 'limitations': [], 'contradictions': [],
            'recommendations': [], 'evidence_sufficiency': 'sufficient', 'assessment': claim})
        return SimpleNamespace(output_parsed=parsed, status='completed', usage=SimpleNamespace(
            input_tokens=100, output_tokens=50, total_tokens=150))

    client = Mock()
    client.__enter__ = Mock(return_value=client)
    client.__exit__ = Mock(return_value=False)
    client.responses.parse.side_effect = parse
    monkeypatch.setattr(baseline, 'OpenAI', Mock(return_value=client))


def run_adaptive(monkeypatch, reports_dir, max_iterations=3):
    install_services(monkeypatch)
    install_adaptive_llm(monkeypatch)
    code = adaptive_main.main(['--structured-input', '--question', QUESTION, '--reports-dir', str(reports_dir),
                               '--max-iterations', str(max_iterations)])
    run_dir = next(reports_dir.glob('run_*'))
    return code, run_dir, json.loads((run_dir / 'research_state.json').read_text())


def run_fixed(monkeypatch, destination):
    install_services(monkeypatch)
    install_baseline_llm(monkeypatch)
    return baseline.run_baseline(QUESTION, destination, queries=['bedtime routines sleep', 'screen time sleep'],
                                 config=baseline.BaselineConfig(max_results_per_query=3))


class Sections(HTMLParser):
    """Rows of each table and the text of each section, keyed by section id."""

    def __init__(self):
        super().__init__()
        self.section, self.tables, self.text, self.row, self.cell = None, {}, {}, None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'section':
            self.section = dict(attrs).get('id')
        elif tag == 'tr':
            self.row = []
        elif tag in ('td', 'th'):
            self.cell = ''

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.row is not None:
            self.row.append(self.cell.strip())
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            if self.row and self.row[0] not in ('Query', 'Fixed query', 'Subquestion'):
                self.tables.setdefault(self.section, []).append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data
        self.text[self.section] = self.text.get(self.section, '') + data


def sections(path):
    parser = Sections()
    parser.feed(path.read_text())
    return parser


# --- R-017: the venue reaches the adaptive check ----------------------------

def test_venue_reaches_the_adaptive_verification_and_saved_state(monkeypatch, tmp_path):
    code, run_dir, state = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    assert code == 0
    assert {p['venue'] for p in state['publications']} == {VENUE}
    verification = json.loads((run_dir / 'verification.json').read_text())
    for record in verification['bibliography']:
        assert 'venue' in record['fields_compared'], record
        assert 'venue' not in record['fields_not_compared']
        assert record['outcome'] == 'verified'


def test_both_workflows_compare_the_same_fields_for_the_same_publication(monkeypatch, tmp_path):
    _, run_dir, _ = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    adaptive = {r['publication_id'].rsplit('/', 1)[-1]: r
                for r in json.loads((run_dir / 'verification.json').read_text())['bibliography']}
    fixed = {r['publication_id']: r for r in run_fixed(monkeypatch, tmp_path / 'baseline')['verification']['bibliography']}
    shared = adaptive.keys() & fixed.keys()
    assert shared
    for pid in shared:
        assert adaptive[pid]['fields_compared'] == fixed[pid]['fields_compared'] == [
            'doi', 'title', 'authors', 'year', 'venue']
        assert adaptive[pid]['fields_not_compared'] == fixed[pid]['fields_not_compared'] == {}


# --- R-019: research plan and evidence coverage in report.html --------------

def test_adaptive_html_plan_and_coverage_equal_the_saved_state(monkeypatch, tmp_path):
    _, run_dir, state = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    page = sections(run_dir / 'report.html')
    plan_text = page.text['research-plan']
    for sq in state['plan']['subquestions']:
        assert f"{sq['id']}: {sq['question']}" in plan_text
    expected_searches = [[r['query'], ', '.join(r['subquestion_ids']), str(r['results_count'])]
                         for r in sorted(state['search_history'], key=lambda r: r['iteration'])]
    assert page.tables['research-plan'] == expected_searches
    for iteration in {r['iteration'] for r in state['search_history']}:
        assert f'Iteration {iteration}' in plan_text
    relevant = [p for p in state['publications'] if (p['relevance_score'] or 0) >= 3]
    expected_coverage = []
    for sq in state['plan']['subquestions']:
        count = sum(sq['id'] in p['retrieved_for_subquestion_ids'] for p in relevant)
        assert count == state['assessment_results']['coverage_counts'][sq['id']]
        expected_coverage.append([sq['id'], str(count), '2', 'Meets target' if count >= 2 else 'Below target'])
    assert page.tables['evidence-coverage'] == expected_coverage
    coverage_text = page.text['evidence-coverage']
    assert state['execution']['status'] == 'coverage_met'
    assert 'Stopped: coverage target met after 1 of 3 iterations' in coverage_text
    assert 'status: coverage_met' in coverage_text


def test_baseline_html_plan_and_coverage_equal_the_saved_state(monkeypatch, tmp_path):
    state = run_fixed(monkeypatch, tmp_path / 'baseline')
    page = sections(tmp_path / 'baseline' / 'report.html')
    history = {r['query']: r for r in state['search_history']}
    assert page.tables['research-plan'] == [
        [q, str(history[q]['results_count']), history[q]['status']] for q in state['queries']]
    coverage_text = page.text['evidence-coverage']
    assert (f"{len(state['publications'])} publication(s) were retrieved after removing duplicates, and "
            f"{len(state['selected_publications'])} selected (at most "
            f"{state['configuration']['max_selected']}).") in coverage_text
    assert 'evidence-coverage' not in page.tables  # No subquestion table for fixed queries.
    assert 'Completed: 2 of 2 fixed queries run, and the selected publications synthesised' in coverage_text
    assert 'status: completed' in coverage_text


# --- Plain-language labels -----------------------------------------------------

def test_summary_shows_sentences_with_the_raw_status(monkeypatch, tmp_path):
    _, run_dir, _ = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    summary = (run_dir / 'report.html').read_text().split('<main>')[0]
    assert ('<dt>Run status</dt><dd>Stopped: coverage target met after 1 of 3 iterations'
            '<small class="raw">status: coverage_met</small></dd>') in summary
    assert ('<dt>Final assessment</dt><dd>The final assessment was completed'
            '<small class="raw">status: completed</small></dd>') in summary


@pytest.mark.parametrize('status, iteration, sentence', [
    ('coverage_met', 2, 'Stopped: coverage target met after 2 of 3 iterations'),
    ('operational_limit_reached', 3, 'Stopped: iteration limit reached (3 of 3) before the coverage target was met'),
    ('operational_limit_reached', 1,
     'Stopped: the API-call or token limit was reached after 1 of 3 iterations, before the coverage target was met'),
    ('stopped_for_assessment_reserve', 2,
     'Stopped: searching ended after 2 of 3 iterations to keep enough budget for the final assessment'),
    ('no_new_queries', 2, 'Stopped: the planner proposed no new searches after 2 of 3 iterations'),
    ('failed', 1, 'The run failed after 1 of 3 iterations; the report may be incomplete'),
    ('evidence_sufficient', 2, 'Stopped: evidence judged sufficient after 2 of 3 iterations'),
])
def test_adaptive_status_sentences(status, iteration, sentence):
    state = {'execution': {'status': status, 'iteration': iteration, 'max_iterations': 3}}
    assert adaptive_status_sentence(state) == sentence


def test_every_finished_adaptive_status_has_a_sentence():
    statuses = ExecutionState.model_fields['status'].annotation.__args__
    for status in set(statuses) - {'not_started', 'running'}:
        sentence = adaptive_status_sentence({'execution': {'status': status, 'iteration': 1, 'max_iterations': 3}})
        assert sentence != 'The run did not finish', status


@pytest.mark.parametrize('status, sentence', [
    ('completed', 'Completed: 1 of 2 fixed queries run, and the selected publications synthesised'),
    ('no_evidence', 'Completed without evidence: 1 of 2 fixed queries returned no usable publications'),
    ('retrieval_limit_reached', 'Stopped: the API-call limit ended retrieval after 1 of 2 fixed queries'),
    ('request_limit_reached', 'Stopped: the API-call limit left no request for the synthesis'),
    ('token_preflight_limit_reached',
     'Stopped: the synthesis request would not fit in the token limit, so it was not sent'),
    ('token_limit_exceeded', 'Completed, but the synthesis call took the run over its token limit'),
    ('interrupted', 'The run was interrupted'),
    ('failed', 'The run failed during synthesis; the report may be incomplete'),
])
def test_baseline_status_sentences(status, sentence):
    state = {'queries': ['a', 'b'], 'search_history': [{'query': 'a', 'status': 'completed'}],
             'execution': {'status': status}, 'failure': {'stage': 'synthesis'}}
    assert baseline_status_sentence(state) == sentence


def test_html_lists_uncited_publications_as_retrieved_but_not_cited(monkeypatch, tmp_path):
    _, run_dir, _ = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    page = (run_dir / 'report.html').read_text()
    assert '<h2>Retrieved but not cited</h2>' in page
    assert '<h2>Bibliography</h2>' not in page
    assert '### Bibliography' in (run_dir / 'report.md').read_text()  # report.md keeps its heading.


# --- R-018: run time, API latency and verification time -------------------------

def test_api_latency_excludes_the_verifiers_crossref_requests():
    tracker = APIUsageTracker({'api_calls': 0, 'tokens_used': 0}, UsageLimits())
    tracker.record('screening', latency_seconds=3.0)
    tracker.record('openalex', latency_seconds=1.0)
    tracker.record('crossref', latency_seconds=0.5, budgeted=False)
    assert tracker.execution['api_latency_seconds'] == 4.0
    assert tracker.execution['usage_summary']['components']['crossref']['latency_seconds'] == 0.5


def test_run_time_and_verification_time_are_reported_separately(monkeypatch, tmp_path, capsys):
    _, run_dir, state = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    execution = state['execution']
    assert execution['api_latency_seconds'] <= execution['runtime_seconds']
    crossref_use = execution['usage_summary']['components']['crossref']
    elapsed = json.loads((run_dir / 'verification.json').read_text())['elapsed_seconds']
    printed = capsys.readouterr().out
    assert (f"Run time: {execution['runtime_seconds']:.2f} s, of which API latency "
            f"{execution['api_latency_seconds']:.2f} s") in printed
    assert (f"Verification time: {elapsed:.2f} s, of which Crossref {crossref_use['latency_seconds']:.2f} s "
            f"({crossref_use['calls']} request(s))") in printed
    footer = (run_dir / 'report.html').read_text().split('<footer>')[1]
    assert f"Run time: {run_time_text(execution)}" in footer
    assert f"Verification time: {verification_time_text(execution, elapsed)}" in footer


def test_baseline_prints_run_time_and_verification_time(monkeypatch, tmp_path, capsys):
    install_services(monkeypatch)
    install_baseline_llm(monkeypatch)
    assert baseline.main(['--question', QUESTION, '--query', 'bedtime routines sleep',
                          '--output-dir', str(tmp_path / 'baseline')]) == 0
    state = json.loads((tmp_path / 'baseline' / 'state.json').read_text())
    printed = capsys.readouterr().out
    assert f"Run time: {run_time_text(state['execution'])}" in printed
    assert "Verification time: " + verification_time_text(
        state['execution'], state['verification']['elapsed_seconds']) in printed
    assert state['execution']['api_latency_seconds'] <= state['execution']['runtime_seconds']


def test_time_texts_without_figures():
    assert run_time_text({}) == 'not recorded'
    assert verification_time_text({}, None) == 'not recorded'
    assert verification_time_text({'usage_summary': {}}, 1.234) == '1.23 s, no Crossref requests'


# --- The Crossref smoke script uses the same pool as the runs ------------------

def test_crossref_smoke_loads_env_and_uses_the_polite_pool(monkeypatch, capsys):
    from evaluation import crossref_smoke
    monkeypatch.setattr(crossref_smoke, 'load_dotenv',
                        lambda *a, **k: monkeypatch.setenv('CROSSREF_MAILTO', 'offline-test@example.org'))
    assert crossref_smoke.main(['10.1609/aimag.v17i3.1232']) == 0
    printed = capsys.readouterr().out
    assert 'Crossref pool: polite' in printed
    assert '10.1609/aimag.v17i3.1232: not_found' in printed


# --- Author rule: the first author decides; co-author differences are notes ---

def test_differing_co_authors_are_a_note_not_unresolved(monkeypatch, tmp_path):
    """The trial-1 case (W7213763828), with invented names: the same first author
    and a different second author, so the reference is verified with a note."""
    install_services(monkeypatch)
    install_baseline_llm(monkeypatch)
    work = openalex_work(1)
    work['authorships'] = [{'author': {'display_name': name}}
                           for name in ('Kim Tanaka', 'Lee Moreau', 'Ray Novak')]
    reply = Mock(status_code=200)
    reply.json.return_value = {'results': [work]}
    monkeypatch.setattr(openalex_retrieval.requests, 'get', Mock(return_value=reply))
    record = {**crossref_message(1), 'author': [{'family': 'Tanaka', 'sequence': 'first'},
                                                {'family': 'Quinn', 'sequence': 'additional'},
                                                {'family': 'Novak', 'sequence': 'additional'}]}
    monkeypatch.setattr(crossref, '_http_get', lambda url, **kwargs: (200, {}, {'message': record}))
    destination = tmp_path / 'baseline'
    state = baseline.run_baseline(QUESTION, destination, queries=['bedtime routines sleep'])
    verification = state['verification']
    reference = verification['bibliography'][0]
    assert reference['outcome'] == 'verified' and reference['ambiguous'] == []
    assert reference['notes'] == [{'field': 'authors', 'reason': 'author_list_differs',
                                   'openalex': ['Kim Tanaka', 'Lee Moreau', 'Ray Novak'],
                                   'crossref': ['Tanaka', 'Quinn', 'Novak'], 'openalex_count': 3,
                                   'crossref_count': 3, 'differing_positions': [2]}]
    assert verification['metrics']['bibliography']['unresolved'] == 0
    assert verification['metrics']['notes_by_reason'] == {'author_list_differs': 1}
    assert '- W1: verified; note: author_list_differs' in (destination / 'report.md').read_text()
    page = (destination / 'report.html').read_text()
    assert 'Crossref: verified</span>' in page
    assert ('Note (authors): the lists differ after the first author. OpenAlex: Kim Tanaka; '
            'Lee Moreau; Ray Novak. Crossref: Tanaka; Quinn; Novak.') in page


# --- References without a DOI say why there is no comparison --------------------

@pytest.mark.parametrize('detail, why', [(None, 'no DOI in OpenAlex'),
                                         ('malformed', 'the DOI in OpenAlex is not well formed')])
def test_a_reference_without_a_doi_says_it_was_not_checked(detail, why):
    from agent.report_html import render_html
    outcome = {'publication_id': 'W1', 'outcome': 'unresolved', 'reason': 'no_doi', 'conflicts': [],
               'ambiguous': [], **({'detail': detail} if detail else {})}
    page = render_html({'question': 'Q?', 'evidence': [{'publication_id': 'W1', 'title': 'T', 'doi': None}],
                        'statements': [], 'verification': {'bibliography': [outcome]}})
    assert f'Not checked against Crossref: {why}.' in page
    assert '<table' not in page.split('id="ref-W1"')[1].split('</li>')[0]


def test_retrieved_but_not_cited_has_a_plain_description(monkeypatch, tmp_path):
    _, run_dir, _ = run_adaptive(monkeypatch, tmp_path / 'adaptive')
    page = (run_dir / 'report.html').read_text()
    assert '<p>Publications in the evidence that no statement cites.</p>' in page
    assert 'report.md' not in page.split('<main>')[1].split('<footer>')[0]
