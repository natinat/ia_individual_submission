"""Real pipeline and SDK parsing; only HTTP responses are replaced locally."""
import json
import csv
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

try:
    import httpx2 as httpx
except ImportError:
    import httpx
import pytest
import requests
from openai import OpenAI
from pydantic import ValidationError

from agent import assessment_judge, controller, input_parser, main, planner, screening_judge
from agent.openalex_retrieval import OpenAlexResponseError
from agent.shared_state import ResearchState
from tests.api_schema_checks import assert_closed_schema

RQ = 'How do research agents support literature exploration?'
SQS = [{'id': f'subq{i}', 'question': f'Aspect {i}?'} for i in range(1, 4)]
# Real-form DOIs (from docs/references.md) so the verifier's Crossref step is
# exercised; Crossref itself is mocked by conftest.py (a 404 for every DOI).
DOIS = {'subq1_a': 'https://doi.org/10.1609/aimag.v17i3.1232',
        'subq2_a': 'https://doi.org/10.18653/v1/2023.findings-emnlp.467',
        'subq3_a': 'https://doi.org/10.1038/s41598-023-41032-5'}


@pytest.fixture
def service(monkeypatch, tmp_path):
    calls = []
    settings = {'scenario': 'coverage', 'bad': None, 'requeries': 0}

    def respond(request):
        data = json.loads(request.content)
        settings.setdefault('bodies', []).append((request.url.path, data))
        if request.url.path.endswith('/chat/completions'):
            schema = data['response_format']['json_schema']
            calls.append(schema['name'])
            assert_closed_schema(schema['schema'])
            payload = {'research_question': RQ, 'min_citations': 5, 'year_from': 2015, 'year_to': 2026}
            return httpx.Response(200, json={
                'id': 'chatcmpl-offline', 'object': 'chat.completion', 'created': 0,
                'model': data['model'],
                'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {
                    'role': 'assistant', 'content': json.dumps(payload), 'refusal': None,
                }}], 'usage': {'prompt_tokens': 10, 'completion_tokens': 10, 'total_tokens': 20},
            })
        assert request.url.path.endswith('/responses')
        schema = data['text']['format']
        calls.append(schema['name'])
        assert_closed_schema(schema['schema'])
        context = json.loads(data['input'][1]['content'])
        if schema['name'] == 'ResearchPlan':
            if context['mode'] == 'initial':
                queries = [{'query': f'initial {i}', 'subquestion_ids': [f'subq{i}']} for i in range(1, 4)]
            else:
                settings['requeries'] += 1
                queries = {f'target_{i}': {'query': f'requery {sq} {settings["requeries"]}', 'subquestion_id': sq}
                           for i, sq in enumerate(context['targets'], 1)}
                if settings['bad'] == 'unknown_id':
                    queries['target_1']['subquestion_id'] = 'subq999'
                if settings['bad'] == 'duplicate_query':
                    queries['target_1']['query'] = 'initial 2'
            payload = {'research_question': RQ, 'subquestions': SQS, 'search_queries': queries, 'reasoning': 'Synthetic plan'}
        elif schema['name'] == 'BatchScreeningResponse':
            payload = {'results': [{
                'publication_id': p['publication_id'], 'relevance_score': 4,
                'relevance_justification': 'Synthetic relevance', 'key_findings': ['Synthetic finding'],
                'gaps_by_subquestion': [{'subquestion_id': sq['id'], 'gaps': []} for sq in p['subquestions']],
            } for p in context['publications']]}
            if settings['bad'] == 'missing_field':
                del payload['results'][0]['gaps_by_subquestion']
            if settings['bad'] == 'duplicate_gap':
                payload['results'][0]['gaps_by_subquestion'] *= 2
            payload['results'] = {f'publication_{i}': item for i, item in enumerate(payload['results'], 1)}
        elif schema['name'] == 'BaselineSynthesis':
            assert all('gaps_by_subquestion' in p for p in context['publications'])
            assert all(p.get('abstract') for p in context['publications'])
            ids = [p['publication_id'] for p in context['publications']]
            claim = {'text': 'Synthetic synthesis of retrieved evidence.', 'citation_ids': ids[:1]}
            payload = {'claims': [claim], 'evidence_gaps': [], 'limitations': [],
                       'contradictions': [], 'recommendations': [], 'assessment': claim,
                       'evidence_sufficiency': 'partial'}
            if settings['bad'] == 'assessment_field':
                del payload['evidence_sufficiency']
        else:
            raise AssertionError(f'Unexpected schema: {schema["name"]}')
        text = '{invalid json' if settings['bad'] == 'invalid_json' else json.dumps(payload)
        return httpx.Response(200, json={
            'id': f'resp-offline-{len(calls)}', 'object': 'response', 'created_at': 0,
            'status': 'completed', 'model': data['model'], 'error': None, 'incomplete_details': None,
            'output': [{'id': 'msg-offline', 'type': 'message', 'status': 'completed', 'role': 'assistant',
                        'content': [{'type': 'output_text', 'text': text, 'annotations': []}]}],
            'usage': {'input_tokens': 10, 'output_tokens': 10, 'total_tokens': 20},
        })

    def openalex(session, request, **kwargs):
        assert urlsplit(request.url).netloc == 'api.openalex.org'
        params = parse_qs(urlsplit(request.url).query)
        assert 'cited_by_count:>4' in params['filter'][0]
        assert 'from_publication_date:2015-01-01' in params['filter'][0]
        assert 'to_publication_date:2026-12-31' in params['filter'][0]
        query = params['search'][0]
        calls.append('OpenAlex:' + query)
        if settings['bad'] == 'openalex_failure' and query == 'initial 2':
            response = requests.Response()
            response.status_code = 400
            response._content = b'{"error": "synthetic invalid request"}'
            response.request = request
            return response
        scenario = settings['scenario']
        ids = []
        if scenario != 'no_results':
            if query.startswith('initial '):
                sq = 'subq' + query.split()[-1]
                ids = [sq + '_a', sq + '_b']
                if sq == 'subq2' and scenario in ('requery', 'undercovered'):
                    ids = [sq + '_a']
            else:
                sq = query.split()[1]
                ids = [sq + '_a'] if scenario == 'undercovered' else [sq + '_a', sq + '_b']
        # Keep synthetic data in the actual OpenAlex ID format so response
        # validation is exercised without bypassing it in end-to-end tests.
        work_ids = {f'subq{i}_{suffix}': f'https://openalex.org/W{i}{number}'
                    for i in range(1, 4) for number, suffix in enumerate(('a', 'b'), 1)}
        works = [{'id': work_ids[pid], 'title': f'Synthetic {pid}', 'abstract_inverted_index': {'Synthetic': [0], 'finding': [1]},
                  'authorships': [{'author': {'display_name': 'Synthetic Author'}}],
                  'publication_year': 2020, 'doi': DOIS.get(pid),
                  'type': 'article', 'cited_by_count': 10} for pid in ids]
        response = requests.Response()
        response.status_code = 200
        payload = ({'unexpected': 'missing results'} if settings['bad'] == 'openalex_schema'
                   and query == 'initial 2' else {'results': works})
        response._content = json.dumps(payload).encode()
        response.request = request
        return response

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with OpenAI(api_key='offline-test-key', http_client=http, max_retries=0) as sdk:
            monkeypatch.setattr(input_parser, 'OpenAI', lambda **kwargs: sdk)
            for module in (planner, screening_judge, assessment_judge):
                monkeypatch.setattr(module, 'client', sdk)
            monkeypatch.setattr(requests.Session, 'send', openalex)
            settings.update(calls=calls, reports=tmp_path / 'reports')
            yield settings


def invoke(service, *options):
    return main.main(['--question', RQ, '--reports-dir', str(service['reports']), *options])


@pytest.mark.parametrize('scenario,options,status,history', [
    ('coverage', [], 'coverage_met', 3),
    ('requery', ['--max-iterations', '2'], 'coverage_met', 4),
    ('undercovered', ['--max-iterations', '1'], 'operational_limit_reached', 3),
    ('coverage', ['--max-api-calls', '1'], 'operational_limit_reached', 0),
    ('coverage', ['--max-api-calls', '2'], 'operational_limit_reached', 1),
    # ADR-002: 4 calls cover planning, one search with screening and the
    # assessment, so the reserve stops searching after one query and the
    # assessment runs (previously: 3 searches, then the assessment was skipped).
    ('coverage', ['--max-api-calls', '4'], 'stopped_for_assessment_reserve', 1),
    ('coverage', ['--max-tokens', '1'], 'operational_limit_reached', 0),
    ('no_results', ['--max-iterations', '2'], 'operational_limit_reached', 6),
])
def test_pipeline_round_trip(service, scenario, options, status, history):
    service['scenario'] = scenario
    assert invoke(service, *options) == 0
    paths = list(service['reports'].glob('run_*/research_state.json'))
    assert len(paths) == 1
    state = ResearchState.model_validate_json(paths[0].read_text())
    review = Path(state.human_review_path)
    assert review.is_file()
    with review.open(newline='') as file:
        review_rows = list(csv.DictReader(file))
    if state.assessment_results.get('assessment_status') == 'completed':
        assert review_rows
        assert all(row['citation_ids'] and 'Synthetic finding' in row['evidence'] for row in review_rows)
        assert all(row['score'] == '' and row['correct_attribution'] == '' for row in review_rows)
    else:
        assert review_rows == []
    assert state.execution.status == status
    assert len(state.search_history) == history
    assert state.draft_report
    # ADR-004: one run folder inside --reports-dir with all report artefacts.
    run_dir = paths[0].parent
    assert {'report_draft.md', 'verification.json', 'report.md', 'report.html'} <= {
        p.name for p in run_dir.iterdir()}
    assert (run_dir / 'report_draft.md').read_text() == state.draft_report
    assert state.final_report == (run_dir / 'report.md').read_text()
    assert state.report_files['report_html_uri'] == (run_dir / 'report.html').resolve().as_uri()
    verification = json.loads((run_dir / 'verification.json').read_text())
    assert verification == state.verification_results
    assert verification['verification_status'] == 'completed' and verification['integrity_passed']
    assert verification['evidence_set'] == state.assessment_evidence_ids
    if verification['citation_integrity']['status'] != 'not_applicable':
        # The controller recorded what it supplied, and every citation still resolves to it.
        assert [r['publication_id'] for r in state.synthesis_evidence] == state.assessment_evidence_ids
        assert verification['citation_integrity']['status'] == 'pass'
    assert not list(service['reports'].glob('literature_report_*'))
    assert state.execution.api_calls == len(service['calls']) - 1  # Input parser is not controller-tracked.
    if scenario == 'requery':
        assert len(state.publications) == 6
        assert all(q.subquestion_ids == ['subq2'] for q in state.search_history if q.iteration == 2)
    if status == 'coverage_met':
        assert state.assessment_results['evidence_sufficiency'] == 'partial'
        assert state.assessment_results['evidence_sufficiency_source'] == 'model'
        assert all(p.gaps_by_subquestion for p in state.publications)
    if options in (['--max-api-calls', '1'], ['--max-api-calls', '2'], ['--max-tokens', '1']):
        assert 'BaselineSynthesis' not in service['calls']
        # Below the start-up minimum: no reserve, as before, but now with a warning.
        assert state.budget_reserve.reserve_enabled is False
        assert 'below the estimated minimum' in state.budget_reserve.warnings[0]
        assert 'below the estimated minimum' in state.draft_report
    if options == ['--max-api-calls', '4']:
        assert 'BaselineSynthesis' in service['calls']
        assert state.assessment_results['assessment_status'] == 'completed'
        assert state.budget_reserve.reserve_enabled and state.budget_reserve.stopped_retrieval
        assert state.execution.api_calls == 4
    if options == ['--max-api-calls', '2']:
        assert len(state.publications) == 2
        assert all(p.relevance_score is None for p in state.publications)


@pytest.mark.parametrize('bad,scenario,error,stage', [
    ('unknown_id', 'requery', ValidationError, 'controller'),
    ('duplicate_query', 'requery', ValueError, 'controller'),
    ('missing_field', 'coverage', ValidationError, 'controller'),
    ('duplicate_gap', 'coverage', ValueError, 'controller'),
    ('invalid_json', 'coverage', ValidationError, 'controller'),
    ('openalex_failure', 'coverage', requests.HTTPError, 'controller'),
    ('openalex_schema', 'coverage', OpenAlexResponseError, 'controller'),
])
def test_bad_api_responses_fail_with_partial_snapshot(service, bad, scenario, error, stage):
    service.update(bad=bad, scenario=scenario)
    with pytest.raises(error):
        invoke(service, *(['--max-iterations', '2'] if scenario == 'requery' else []))
    assert not list(service['reports'].glob('run_*/research_state.json'))
    paths = list(service['reports'].glob('failed_research_state_*.json'))
    assert len(paths) == 1
    saved = json.loads(paths[0].read_text())
    assert saved['state']['execution']['status'] == 'failed'
    assert saved['failure']['stage'] == stage
    assert saved['failure']['type'] == error.__name__
    if bad != 'invalid_json':
        assert saved['state']['publications']
        assert saved['state']['search_history']
    if bad in ('unknown_id', 'duplicate_query'):
        assert saved['state']['publications'][0]['key_findings']
    assert paths[0].with_suffix('.txt').exists()


def test_invalid_assessment_response_is_a_handled_failure(service):
    # ADR-002 decision 6: an invalid assessment response no longer aborts the
    # run (it used to raise ValidationError). It is recorded as failed with the
    # reason, no partial result is used, and the report is still written.
    service.update(bad='assessment_field', scenario='coverage')
    assert invoke(service) == 0
    state = ResearchState.model_validate_json(next(service['reports'].glob('run_*/research_state.json')).read_text())
    results = state.assessment_results
    assert results['assessment_status'] == 'failed'
    assert results['failure_type'] == 'IncompleteResponseError'
    assert 'could not be parsed' in results['failure_reason']
    assert 'claims' not in results
    assert state.publications[0].key_findings
    assert 'incomplete or invalid' in state.draft_report
    assessment_calls = [r for r in state.execution.usage_ledger if r.component == 'assessment']
    assert [r.status for r in assessment_calls] == ['ValidationError']


def test_network_guard_blocks_accidental_connections():
    import socket
    with pytest.raises(AssertionError, match='Network access blocked'):
        socket.create_connection(('example.invalid', 443))


def test_integrity_failure_gives_exit_code_one_and_keeps_outputs(service, monkeypatch):
    from agent import report_finalise
    real = report_finalise.verify
    monkeypatch.setattr(report_finalise, 'verify', lambda *a, **k: {
        **real(*a, **k), 'integrity_passed': False, 'mechanical_checks_passed': False})
    assert invoke(service) == 1
    run_dir = next(service['reports'].glob('run_*'))
    assert {'report_draft.md', 'verification.json', 'report.md', 'report.html', 'research_state.json'} <= {
        p.name for p in run_dir.iterdir()}


def test_run_prints_report_file_uri(service, capsys):
    assert invoke(service) == 0
    run_dir = next(service['reports'].glob('run_*'))
    assert f"Report: {(run_dir / 'report.html').resolve().as_uri()}" in capsys.readouterr().out


def test_every_llm_request_uses_the_shared_model_settings(service):
    # ADR-005: one model, temperature 0 and an explicit reasoning effort for every call.
    assert invoke(service) == 0
    bodies = service['bodies']
    responses = [body for path, body in bodies if path.endswith('/responses')]
    chat = [body for path, body in bodies if path.endswith('/chat/completions')]
    assert responses and chat
    assert {body['model'] for _, body in bodies} == {'gpt-6-luna'}
    assert all(body['temperature'] == 0 and body['reasoning'] == {'effort': 'none'} for body in responses)
    assert all(body['temperature'] == 0 and body['reasoning_effort'] == 'none' for body in chat)
    assessment = [b for b in responses if b['text']['format']['name'] == 'BaselineSynthesis']
    assert [b['max_output_tokens'] for b in assessment] == [6000]
