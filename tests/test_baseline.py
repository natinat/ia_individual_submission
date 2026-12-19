"""Baseline workflow tests using real selection/reporting and mocked transports."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agent import baseline, openalex_retrieval


def work(number, abstract=True):
    return {
        'id': f'https://openalex.org/W{number}', 'title': f'Paper {number}',
        'abstract_inverted_index': {'Sleep': [0], 'evidence': [1]} if abstract else None,
        'authorships': [{'author': {'display_name': 'A. Author'}}],
        'publication_year': 2024, 'doi': f'https://doi.org/10.1234/{number}',
    }


@pytest.fixture
def services(monkeypatch):
    reply = Mock(status_code=200)
    reply.json.return_value = {'results': [work(1), work(1), work(2, False), work(3)]}
    get = Mock(return_value=reply)
    monkeypatch.setattr(openalex_retrieval.requests, 'get', get)

    def parse(**kwargs):
        claim = {'text': 'The sample supports a qualified answer.', 'citation_ids': ['W1']}
        parsed = kwargs['text_format'].model_validate({
            'claims': [claim], 'evidence_gaps': [], 'limitations': [],
            'contradictions': [], 'recommendations': [],
            'evidence_sufficiency': 'sufficient', 'assessment': claim,
        })
        return SimpleNamespace(output_parsed=parsed, status='completed', usage=SimpleNamespace(
            input_tokens=100, output_tokens=50, total_tokens=150))

    client = Mock()
    client.__enter__ = Mock(return_value=client)
    client.__exit__ = Mock(return_value=False)
    client.responses.parse.side_effect = parse
    factory = Mock(return_value=client)
    monkeypatch.setattr(baseline, 'OpenAI', factory)
    return get, factory, client


def test_baseline_full_workflow_and_outputs(tmp_path, services):
    get, factory, client = services
    destination = tmp_path / 'baseline'
    config = baseline.BaselineConfig(min_citations=5, year_from=2020, year_to=2025,
                                     max_selected=1, max_results_per_query=4)
    state = baseline.run_baseline('Sleep question?', destination,
                                  queries=['routine sleep', 'screen time sleep'], config=config)
    assert state['execution']['status'] == 'completed'
    assert state['execution']['api_calls'] == 3
    assert state['execution']['retrieval_calls'] == 2
    assert state['execution']['tokens_used'] == 150
    assert get.call_count == 2
    assert [p['publication_id'] for p in state['selected_publications']] == ['W1']
    assert {'duplicate', 'missing_abstract', 'selection_limit'} <= {
        p['reason'] for p in state['excluded']}
    assert state['verification']['mechanical_checks_passed']
    for call in get.call_args_list:
        params = call.kwargs['params']
        assert params['per_page'] == 4
        assert 'cited_by_count:>4' in params['filter']
        assert 'from_publication_date:2020-01-01' in params['filter']
        assert 'to_publication_date:2025-12-31' in params['filter']
    context = json.loads(client.responses.parse.call_args.kwargs['input'][1]['content'])
    assert context['research_question'] == 'Sleep question?'
    assert [p['publication_id'] for p in context['publications']] == ['W1']
    assert factory.call_count == 1
    for filename in ('state.json', 'evidence.json', 'evidence.csv', 'verification.json',
                     'report_draft.md', 'report.md', 'report.html', 'human_review.csv',
                     'synthesis_request.json'):
        assert (destination / filename).is_file()
    saved = json.loads((destination / 'state.json').read_text())
    assert saved['execution']['status'] == 'completed'
    assert 'Paper 1' in (destination / 'report.md').read_text()
    assert 'qualified answer' in (destination / 'human_review.csv').read_text()
    # ADR-004: the shared verifier ran in the final save, with Crossref mocked.
    verification = json.loads((destination / 'verification.json').read_text())
    assert verification['verification_status'] == 'completed'
    assert verification['integrity_passed'] is verification['mechanical_checks_passed'] is True
    assert verification['bibliography'][0]['reason'] == 'not_found'
    assert verification['citation_existence'] == 'pass'  # Kept for information.
    assert verification['citation_integrity']['status'] == 'pass'
    assert [r['publication_id'] for r in state['synthesis_evidence']] == [
        p['publication_id'] for p in state['selected_publications']]
    assert verification['online_reference_lookup'] == 'crossref'
    assert (destination / 'report.md').read_text().startswith((destination / 'report_draft.md').read_text())
    assert state['report_files']['report_html_uri'] == (destination / 'report.html').resolve().as_uri()
    crossref_calls = [r for r in state['execution']['usage_ledger'] if r['component'] == 'crossref']
    assert len(crossref_calls) == 1 and not crossref_calls[0]['budgeted']
    assert state['execution']['api_calls'] == 3  # Crossref is not budgeted.
    # Three-level sufficiency (ADR-006): stored, rendered and verified as a level, no yes/no value.
    assert saved['synthesis_format_version'] == 3
    assert saved['synthesis']['evidence_sufficiency'] == 'sufficient' and 'evidence_sufficient' not in saved['synthesis']
    assert saved['evidence_outcome']['evidence_sufficiency'] == 'sufficient'
    assert saved['evidence_outcome']['evidence_sufficiency_source'] == 'model'
    assert 'insufficient_evidence' not in saved['evidence_outcome']
    assert ('- Evidence sufficiency (model assessment): Sufficient (the retrieved studies are enough for a '
            'qualified answer to the whole question).') in (destination / 'report.md').read_text()
    assert verification['evidence_sufficiency'] == {'format': 3, 'level': 'sufficient', 'source': 'model'}
    assert {'field': 'evidence_sufficiency', 'state': 'sufficient', 'rendered': 'sufficient', 'result': 'pass'} in \
        verification['consistency']['rendered_values']
    assert 'Evidence sufficiency (model assessment):</strong> Sufficient' in (destination / 'report.html').read_text()


def test_crossref_runs_only_in_the_final_save(tmp_path, services, offline_crossref, monkeypatch):
    from agent import baseline_report
    real, lookups = baseline_report.finalise_report, []

    def spy(*args, **kwargs):
        lookups.append(kwargs['lookups'])
        return real(*args, **kwargs)

    monkeypatch.setattr(baseline_report, 'finalise_report', spy)
    state = baseline.run_baseline('Sleep?', tmp_path / 'run', queries=['a', 'b'],
                                  config=baseline.BaselineConfig(max_selected=1))
    # Two checkpoint saves without lookups, then one final save with them.
    assert lookups == [False, False, True]
    assert [c['url'].rsplit('/', 2)[-2:] for c in offline_crossref] == [['10.1234', '1']]
    assert state['verification']['verification_status'] == 'completed'


def test_snapshot_mismatch_is_a_rendering_failure(tmp_path, services, monkeypatch):
    original = baseline.select_publications

    def tampered(batches, max_selected):
        records, selected, excluded = original(batches, max_selected)
        selected = [{**selected[0], 'title': 'Edited after retrieval'}]
        return records, selected, excluded

    monkeypatch.setattr(baseline, 'select_publications', tampered)
    state = baseline.run_baseline('Sleep?', tmp_path / 'run', config=baseline.BaselineConfig(max_selected=1))
    verification = state['verification']
    assert {'check': 'metadata_consistency', 'publication_id': 'W1', 'fields': ['title'],
            'result': 'fail'} in verification['rendering_failures']
    assert verification['integrity_passed'] is False and verification['mechanical_checks_passed'] is False


def test_main_prints_report_link_and_exit_code_follows_integrity(tmp_path, services, capsys, monkeypatch):
    assert baseline.main(['--question', 'Sleep?', '--output-dir', str(tmp_path / 'ok')]) == 0
    output = capsys.readouterr().out
    assert f"Report: {(tmp_path / 'ok' / 'report.html').resolve().as_uri()}" in output
    assert 'Verification: completed; integrity passed' in output
    from agent import report_finalise
    real = report_finalise.verify
    monkeypatch.setattr(report_finalise, 'verify', lambda *a, **k: {**real(*a, **k), 'integrity_passed': False,
                                                                    'mechanical_checks_passed': False})
    assert baseline.main(['--question', 'Sleep?', '--output-dir', str(tmp_path / 'bad')]) == 1


def test_no_eligible_evidence_skips_synthesis(tmp_path, services):
    get, factory, _ = services
    get.return_value.json.return_value = {'results': [work(2, False)]}
    state = baseline.run_baseline('Sleep?', tmp_path / 'empty')
    assert state['execution']['status'] == 'no_evidence'
    assert state['selected_publications'] == []
    factory.assert_not_called()
    assert state['excluded'][0]['reason'] == 'missing_abstract'
    # No evidence: insufficient by rule, not a model judgement (ADR-006).
    assert state['evidence_outcome']['evidence_sufficiency'] == 'insufficient'
    assert state['evidence_outcome']['evidence_sufficiency_source'] == 'rule'
    report = (tmp_path / 'empty' / 'report.md').read_text()
    assert ('- Evidence sufficiency (set by rule: no screened-relevant publications): Insufficient '
            '(the retrieved studies are not enough to answer the question).') in report
    assert state['verification']['integrity_passed'] is True
    assert state['verification']['evidence_sufficiency'] == {'format': 3, 'level': 'insufficient', 'source': 'rule'}


@pytest.mark.parametrize('stage', ['retrieval', 'synthesis'])
def test_failure_saves_partial_state(tmp_path, services, stage):
    get, _, client = services
    if stage == 'retrieval':
        get.side_effect = RuntimeError('Simulated failure')
    else:
        client.responses.parse.side_effect = RuntimeError('Simulated failure')
    destination = tmp_path / stage
    state = baseline.run_baseline('Sleep?', destination)
    assert state['execution']['status'] == 'failed'
    assert state['failure'] == {'stage': stage, 'type': 'RuntimeError'}
    saved = json.loads((destination / 'state.json').read_text())
    assert saved['failure'] == state['failure']
    assert bool(saved['selected_publications']) == (stage == 'synthesis')


def test_request_budget_reserves_synthesis(tmp_path, services):
    get, _, client = services
    config = baseline.BaselineConfig(max_api_calls=2)
    state = baseline.run_baseline('Sleep?', tmp_path / 'limited',
                                  queries=['first query', 'second query'], config=config)
    assert get.call_count == client.responses.parse.call_count == 1
    assert state['execution']['api_calls'] == 2
    assert state['synthesis'] is not None


def test_existing_output_directory_is_preserved(tmp_path, services):
    get, factory, _ = services
    marker = tmp_path / 'keep.txt'
    marker.write_text('Existing run')
    with pytest.raises(FileExistsError):
        baseline.run_baseline('Sleep?', tmp_path)
    assert marker.read_text() == 'Existing run'
    get.assert_not_called()
    factory.assert_not_called()


def test_malformed_response_is_saved_as_failure_not_no_evidence(tmp_path, services):
    get, factory, _ = services
    get.return_value.json.return_value = {'error': 'Unexpected payload'}
    destination = tmp_path / 'malformed'
    state = baseline.run_baseline('Sleep?', destination)
    assert state['execution']['status'] == 'failed'
    assert state['failure'] == {'stage': 'retrieval', 'type': 'OpenAlexResponseError'}
    assert state['search_history'][0]['status'] == 'failed'
    assert state['execution']['api_calls'] == 1
    factory.assert_not_called()
    assert json.loads((destination / 'state.json').read_text())['failure'] == state['failure']
