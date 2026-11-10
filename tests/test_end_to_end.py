"""Real pipeline and SDK parsing; only HTTP responses are replaced locally."""
import json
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
from agent.shared_state import ResearchState
from tests.api_schema_checks import assert_closed_schema

RQ = 'How do research agents support literature exploration?'
SQS = [{'id': f'SQ{i}', 'question': f'Aspect {i}?'} for i in range(1, 4)]


@pytest.fixture
def service(monkeypatch, tmp_path):
    calls = []
    settings = {'scenario': 'coverage', 'bad': None, 'requeries': 0}

    def respond(request):
        data = json.loads(request.content)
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
                queries = [{'query': f'initial {i}', 'subquestion_ids': [f'SQ{i}']} for i in range(1, 4)]
            else:
                settings['requeries'] += 1
                queries = {f'target_{i}': {'query': f'requery {sq} {settings["requeries"]}', 'subquestion_id': sq}
                           for i, sq in enumerate(context['targets'], 1)}
                if settings['bad'] == 'unknown_id':
                    queries['target_1']['subquestion_id'] = 'SQ999'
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
        elif schema['name'] == 'EvidenceAssessment':
            assert all('gaps_by_subquestion' in p for p in context['publications'])
            payload = {
                'synthesised_findings_gaps': 'Synthetic synthesis of retrieved evidence.',
                'evidence_strengths': ['Consistent synthetic findings'] if context['publications'] else [],
                'evidence_limitations': ['Abstracts only'], 'contradictions': [],
                'future_research_directions': [], 'justification': 'Synthetic evidence only',
                'evidence_sufficient': False,
            }
            if settings['bad'] == 'assessment_field':
                del payload['evidence_sufficient']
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
                sq = 'SQ' + query.split()[-1]
                ids = [sq + '_a', sq + '_b']
                if sq == 'SQ2' and scenario in ('requery', 'undercovered'):
                    ids = [sq + '_a']
            else:
                sq = query.split()[1]
                ids = [sq + '_a'] if scenario == 'undercovered' else [sq + '_a', sq + '_b']
        works = [{'id': pid, 'title': f'Synthetic {pid}', 'abstract_inverted_index': {'Synthetic': [0], 'finding': [1]},
                  'authorships': [{'author': {'display_name': 'Synthetic Author'}}],
                  'publication_year': 2020, 'doi': f'https://doi.org/offline-{pid}',
                  'type': 'article', 'cited_by_count': 10} for pid in ids]
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps({'results': works}).encode()
        response.request = request
        return response

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        with OpenAI(api_key='offline-test-key', http_client=http, max_retries=0) as sdk:
            monkeypatch.setattr(input_parser, 'OpenAI', lambda **kwargs: sdk)
            for module in (planner, screening_judge, assessment_judge):
                monkeypatch.setattr(module, 'client', sdk)
            monkeypatch.setattr(requests.Session, 'send', openalex)
            monkeypatch.setattr(controller, '__file__', str(tmp_path / 'agent' / 'controller.py'))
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
    ('coverage', ['--max-api-calls', '4'], 'operational_limit_reached', 3),
    ('coverage', ['--max-tokens', '1'], 'operational_limit_reached', 0),
    ('no_results', ['--max-iterations', '2'], 'operational_limit_reached', 6),
])
def test_pipeline_round_trip(service, scenario, options, status, history):
    service['scenario'] = scenario
    assert invoke(service, *options) == 0
    paths = list(service['reports'].glob('research_state_*.json'))
    assert len(paths) == 1
    state = ResearchState.model_validate_json(paths[0].read_text())
    assert state.execution.status == status
    assert len(state.search_history) == history
    assert state.draft_report
    reports = list(service['reports'].glob('literature_report_*.txt'))
    assert len(reports) == 1 and reports[0].read_text() == state.draft_report
    assert state.execution.api_calls == len(service['calls']) - 1  # Input parser is not controller-tracked.
    if scenario == 'requery':
        assert len(state.publications) == 6
        assert all(q.subquestion_ids == ['SQ2'] for q in state.search_history if q.iteration == 2)
    if status == 'coverage_met':
        assert state.assessment_results['evidence_sufficient'] is False
        assert all(p.gaps_by_subquestion for p in state.publications)
    if options in (['--max-api-calls', '1'], ['--max-api-calls', '2'], ['--max-api-calls', '4'], ['--max-tokens', '1']):
        assert 'EvidenceAssessment' not in service['calls']
    if options == ['--max-api-calls', '2']:
        assert len(state.publications) == 2
        assert all(p.relevance_score is None for p in state.publications)


@pytest.mark.parametrize('bad,scenario,error,stage', [
    ('unknown_id', 'requery', ValidationError, 'controller'),
    ('duplicate_query', 'requery', ValueError, 'controller'),
    ('missing_field', 'coverage', ValidationError, 'controller'),
    ('duplicate_gap', 'coverage', ValueError, 'controller'),
    ('assessment_field', 'coverage', ValidationError, 'controller'),
    ('invalid_json', 'coverage', ValidationError, 'controller'),
    ('openalex_failure', 'coverage', requests.HTTPError, 'controller'),
])
def test_bad_api_responses_fail_with_partial_snapshot(service, bad, scenario, error, stage):
    service.update(bad=bad, scenario=scenario)
    with pytest.raises(error):
        invoke(service, *(['--max-iterations', '2'] if scenario == 'requery' else []))
    assert not list(service['reports'].glob('research_state_*.json'))
    paths = list(service['reports'].glob('failed_research_state_*.json'))
    assert len(paths) == 1
    saved = json.loads(paths[0].read_text())
    assert saved['state']['execution']['status'] == 'failed'
    assert saved['failure']['stage'] == stage
    assert saved['failure']['type'] == error.__name__
    if bad != 'invalid_json':
        assert saved['state']['publications']
        assert saved['state']['search_history']
    if bad in ('unknown_id', 'duplicate_query', 'assessment_field'):
        assert saved['state']['publications'][0]['key_findings']
    assert paths[0].with_suffix('.txt').exists()


def test_network_guard_blocks_accidental_connections():
    import socket
    with pytest.raises(AssertionError, match='Network access blocked'):
        socket.create_connection(('example.invalid', 443))
