"""Tight-token-budget scenario for R-001 / ADR-002 (offline; real SDK over mocked HTTP).

Run directly to print a summary of what the current code does:
    .venv/bin/python -m tests.test_budget_reserve_scenario

Scenario: subquestions 1 and 2 find relevant publications, but every
publication retrieved for subquestion 3 is screened as irrelevant. Subquestion 3
therefore stays under-covered and is requeried in every iteration, and the
search loop keeps spending tokens until the budget, not the iteration cap,
stops it. Iterations and API calls are generous so that only tokens bind.

Mocked usage is proportional to the request size (TOKENS_PER_BYTE) with fixed
output sizes per component, so that token use grows realistically with the
evidence. The figures are assumptions for an offline scenario, not
measurements.
"""
import json
import math
import socket
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

try:
    import httpx2 as httpx
except ImportError:
    import httpx
import requests
from openai import OpenAI

from agent import assessment_judge, crossref, input_parser, main, planner, screening_judge
from agent.shared_state import ResearchState

RQ = 'How do research agents support literature exploration?'
SQS = [{'id': f'subq{i}', 'question': f'Which evidence addresses aspect {i} of agent-supported literature exploration?'}
       for i in range(1, 4)]
TOKENS_PER_BYTE = 0.25
OUTPUT_TOKENS = {'ResearchPlan': 400, 'requery': 250, 'BatchScreeningResponse': 180, 'BaselineSynthesis': 1200}
MAX_TOKENS = 80000
OPTIONS = ['--max-iterations', '12', '--max-api-calls', '200', '--max-tokens', str(MAX_TOKENS),
           '--max-results-per-query', '5']
WORDS = ('agents retrieval screening evidence literature review automation large language model '
         'recall precision systematic exploration researchers workflow citation query synthesis').split()


def _abstract_index(seed, words=220):
    """A deterministic ~220-word abstract in OpenAlex's inverted-index format."""
    index = {}
    for position in range(words):
        index.setdefault(f'{WORDS[(seed + position) % len(WORDS)]}{position % 7}', []).append(position)
    return index


def _usage(body, component, outputs=1):
    input_tokens = math.ceil(len(body) * TOKENS_PER_BYTE)
    output_tokens = OUTPUT_TOKENS[component] * outputs
    return {'input_tokens': input_tokens, 'output_tokens': output_tokens,
            'total_tokens': input_tokens + output_tokens}


def run_scenario(directory, options=OPTIONS, assessment='completed', capture=None):
    """Run the adaptive entry point offline; return a summary of the saved state.

    assessment: 'completed', or 'incomplete' (valid JSON, but the response
    status is incomplete) or 'truncated' (output cut off mid-JSON), the two
    shapes of a response that hit max_output_tokens (see the SDK probe in
    evidence/tests/2026-12-17_a90531c_sdk-incomplete-probe.txt), or
    'server_error' (HTTP 500, an API error that must still propagate).
    capture: an optional dict that receives the request bodies and the state.
    """
    directory = Path(directory)
    counter = {'requery': 0, 'work': 0}
    requests_seen = []

    def respond(request):
        data = json.loads(request.content)
        requests_seen.append(data)
        assert request.url.path.endswith('/responses')
        name = data['text']['format']['name']
        context = json.loads(data['input'][1]['content'])
        outputs = 1
        component = name
        if name == 'ResearchPlan':
            if context['mode'] == 'initial':
                queries = [{'query': f'initial {i}', 'subquestion_ids': [f'subq{i}']} for i in range(1, 4)]
            else:
                counter['requery'] += 1
                component = 'requery'
                queries = {f'target_{i}': {'query': f'requery {sq} {counter["requery"]}', 'subquestion_id': sq}
                           for i, sq in enumerate(context['targets'], 1)}
            payload = {'research_question': RQ, 'subquestions': SQS, 'search_queries': queries,
                       'reasoning': 'Scenario plan'}
        elif name == 'BatchScreeningResponse':
            outputs = len(context['publications'])
            payload = {'results': {f'publication_{i}': {
                'publication_id': p['publication_id'],
                # Subquestion 3 never finds relevant evidence, so it is always requeried.
                'relevance_score': 1 if any(sq['id'] == 'subq3' for sq in p['subquestions']) else 4,
                'relevance_justification': 'Scenario relevance judgement for this publication.',
                'key_findings': ['Agents reduce screening workload while keeping recall.'],
                'gaps_by_subquestion': [{'subquestion_id': sq['id'], 'gaps': ['No comparative evaluation.']}
                                        for sq in p['subquestions']],
            } for i, p in enumerate(context['publications'], 1)}}
        elif name == 'BaselineSynthesis':
            ids = [p['publication_id'] for p in context['publications']]
            claim = {'text': 'Agents can support screening in the retrieved sample.', 'citation_ids': ids[:1]}
            payload = {'claims': [claim], 'evidence_gaps': [], 'limitations': [], 'contradictions': [],
                       'recommendations': [], 'assessment': claim, 'evidence_sufficiency': 'insufficient'}
        else:
            raise AssertionError(f'Unexpected schema: {name}')
        if name == 'BaselineSynthesis' and assessment == 'server_error':
            return httpx.Response(500, json={'error': {'message': 'Scenario server error', 'type': 'server_error'}})
        text, status, details = json.dumps(payload), 'completed', None
        if name == 'BaselineSynthesis' and assessment != 'completed':
            status, details = 'incomplete', {'reason': 'max_output_tokens'}
            if assessment == 'truncated':
                text = text[:len(text) // 2]
        return httpx.Response(200, json={
            'id': 'resp-scenario', 'object': 'response', 'created_at': 0, 'status': status,
            'model': data['model'], 'error': None, 'incomplete_details': details,
            'output': [{'id': 'msg', 'type': 'message', 'status': status, 'role': 'assistant',
                        'content': [{'type': 'output_text', 'text': text, 'annotations': []}]}],
            'usage': _usage(request.content, component, outputs),
        })

    def openalex(session, request, **kwargs):
        assert urlsplit(request.url).netloc == 'api.openalex.org'
        params = parse_qs(urlsplit(request.url).query)
        works = []
        for _ in range(int(params['per_page'][0])):
            counter['work'] += 1
            number = counter['work']
            works.append({'id': f'https://openalex.org/W{9000000 + number}',
                          'title': f'Scenario publication {number} on agent-supported literature screening',
                          'abstract_inverted_index': _abstract_index(number),
                          'authorships': [{'author': {'display_name': 'Scenario Author'}}],
                          'publication_year': 2022, 'doi': f'https://doi.org/10.0000/scenario-{number}',
                          'type': 'article', 'cited_by_count': 10})
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps({'results': works}).encode()
        response.request = request
        return response

    def blocked(*args, **kwargs):
        raise AssertionError('Network access blocked in the offline scenario')

    with ExitStack() as stack, httpx.Client(transport=httpx.MockTransport(respond)) as http, \
            OpenAI(api_key='offline-test-key', http_client=http, max_retries=0) as sdk:
        for target, name in ((socket.socket, 'connect'), (socket.socket, 'connect_ex'),
                             (socket, 'create_connection'), (socket, 'getaddrinfo')):
            stack.enter_context(mock.patch.object(target, name, blocked))
        stack.enter_context(mock.patch.object(input_parser, 'OpenAI', lambda **kwargs: sdk))
        for module in (planner, screening_judge, assessment_judge):
            stack.enter_context(mock.patch.object(module, 'client', sdk))
        stack.enter_context(mock.patch.object(requests.Session, 'send', openalex))
        stack.enter_context(mock.patch.dict('os.environ', {'OPENALEX_API_KEY': ''}))
        # This module also runs outside pytest (evidence), where conftest.py's
        # Crossref stub is not active: Crossref gets a 404 and a temporary cache.
        stack.enter_context(mock.patch.object(crossref, '_http_get', lambda url, **kwargs: (404, {}, None)))
        stack.enter_context(mock.patch.object(crossref, 'CACHE_DIR', directory / 'crossref-cache'))
        stack.enter_context(mock.patch.dict('os.environ', {'CROSSREF_MAILTO': ''}))
        exit_code = main.main(['--structured-input', '--question', RQ,
                               '--reports-dir', str(directory / 'reports'), *options])
    state = ResearchState.model_validate_json(
        next((directory / 'reports').glob('run_*/research_state.json')).read_text())
    execution = state.execution
    if capture is not None:
        capture.update(requests=requests_seen, state=state)
    return {
        'exit_code': exit_code,
        'execution_status': execution.status,
        'assessment_status': state.assessment_results.get('assessment_status'),
        'iterations': execution.iteration,
        'queries_run': len(state.search_history),
        'publications': len(state.publications),
        'relevant_publications': sum((p.relevance_score or 0) >= 3 for p in state.publications),
        'api_calls': execution.api_calls,
        'tokens_used': execution.tokens_used,
        'max_tokens': MAX_TOKENS,
        'options': list(options),
    }


def test_tight_budget_reserves_assessment(tmp_path):
    summary = run_scenario(tmp_path)
    # ADR-002: the reserve stops searching early enough for the assessment to complete.
    assert summary['execution_status'] == 'stopped_for_assessment_reserve'
    assert summary['assessment_status'] == 'completed'
    assert summary['tokens_used'] <= MAX_TOKENS


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run_scenario(tmp), indent=2))
    sys.exit(0)
