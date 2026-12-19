"""Report verifier: consistency, review flags and outcome semantics (ADR-004)."""
import copy
import json

import pytest

from agent import crossref, report_finalise
from agent.baseline_report import render_report
from agent.report_finalise import finalise_report
from agent.report_write import write_report
from agent.verifier import adaptive_inputs, baseline_inputs, evidence_snapshot, parse_sections, verify

LIU = '10.18653/v1/2023.findings-emnlp.467'


def adaptive_state(**assessment):
    publications = [
        {'publication_id': 'W1', 'title': 'Evaluating verifiability in generative search engines',
         'abstract': 'A', 'authors': ['Nelson Liu'], 'publication_year': 2023, 'doi': f'https://doi.org/{LIU}',
         'relevance_score': 4, 'retrieved_for_subquestion_ids': ['subq1']},
        {'publication_id': 'W2', 'title': 'Second paper', 'abstract': 'B', 'authors': ['A. Author'],
         'publication_year': 2021, 'doi': None, 'relevance_score': 3, 'retrieved_for_subquestion_ids': ['subq1', 'subq2']},
        {'publication_id': 'W3', 'title': 'Not relevant', 'abstract': 'C', 'relevance_score': 1,
         'retrieved_for_subquestion_ids': ['subq2']},
    ]
    results = {'assessment_format_version': 2, 'assessment_status': 'completed',
               'coverage_counts': {'subq1': 2, 'subq2': 1},
               'claims': [{'text': 'Two studies report a finding.', 'citation_ids': ['W1', 'W2']}],
               'evidence_gaps': [], 'limitations': [], 'contradictions': [], 'recommendations': [],
               'evidence_sufficient': False,
               'assessment': {'text': 'The evidence is insufficient for a qualified answer.', 'citation_ids': ['W1']}}
    results.update(assessment)
    return {'research_question': 'How do agents cite?',
            'plan': {'subquestions': [{'id': 'subq1', 'question': 'One?'}, {'id': 'subq2', 'question': 'Two?'}]},
            'publications': publications, 'assessment_results': results,
            'assessment_evidence_ids': ['W1', 'W2'], 'synthesis_evidence': evidence_snapshot(publications[:2]),
            'execution': {'status': 'operational_limit_reached', 'usage_ledger': []}}


def baseline_state():
    selected = [{'publication_id': 'W1', 'title': 'Paper 1', 'authors': ['A. Author'], 'publication_year': 2024,
                 'doi': '10.1234/1', 'url': 'https://openalex.org/W1'}]
    claim = {'text': 'The sample supports a qualified answer.', 'citation_ids': ['W1']}
    return {'research_question': 'Q?', 'plan': None, 'queries': ['q'], 'selected_publications': selected,
            'synthesis_evidence': evidence_snapshot(selected),
            'synthesis': {'claims': [claim], 'evidence_gaps': [], 'limitations': [], 'contradictions': [],
                          'recommendations': [], 'evidence_sufficient': True, 'assessment': claim},
            'execution': {'status': 'completed', 'usage_summary': {}}, 'verification': {'citation_existence': 'pass'}}


def run(state, draft=None):
    rendered = write_report(state)
    return verify(adaptive_inputs(state), rendered if draft is None else draft, rendered)


# --- C. Rendered values -------------------------------------------------------

def test_consistent_report_passes_every_check():
    result = run(adaptive_state())
    checks = {c['field'] + (f":{c['publication_id']}" if 'publication_id' in c else ''): c
              for c in result['consistency']['rendered_values']}
    assert {k: c['result'] for k, c in checks.items()} == {
        'execution_status': 'pass', 'coverage_counts': 'pass', 'assessment_status': 'pass',
        'evidence_sufficient': 'pass', 'bibliography_entries': 'pass',
        **{f'citations.{kind}': 'pass' for kind in ('claims', 'evidence_gaps', 'limitations',
                                                    'contradictions', 'recommendations', 'assessment')},
        'reference_lists': 'pass', 'bibliography_record:W1': 'pass', 'bibliography_record:W2': 'pass',
        'deterministic_rerender': 'pass'}
    assert checks['citations.claims']['rendered'] == [['W1', 'W2']]
    assert checks['coverage_counts']['rendered'] == {'subq1': 2, 'subq2': 1}
    assert result['integrity_passed'] and result['mechanical_checks_passed']
    assert result['report_structure'] == 'pass'
    assert result['citation_integrity']['status'] == 'pass'


def test_rendering_mismatch_is_an_integrity_failure():
    state = adaptive_state()
    draft = write_report(state).replace('`operational_limit_reached`', '`coverage_met`', 1)
    result = run(state, draft)
    failed = {f['field'] for f in result['rendering_failures']}
    assert failed == {'execution_status', 'deterministic_rerender'}
    assert result['integrity_passed'] is False and result['mechanical_checks_passed'] is False
    assert result['metrics']['rendering_failures'] == 2


def test_state_and_report_counts_must_agree():
    state = adaptive_state()
    state['assessment_results']['coverage_counts']['subq1'] = 5  # The controller's count disagrees.
    result = run(state)
    mismatch = next(c for c in result['rendering_failures'] if c['field'] == 'coverage_counts')
    assert mismatch['state'] == {'subq1': 5, 'subq2': 1} and mismatch['rendered'] == {'subq1': 2, 'subq2': 1}
    assert result['integrity_passed'] is False


def test_missing_heading_fails_report_structure():
    state = adaptive_state()
    draft = write_report(state).replace('## 5. Supporting Publications', '## Supporting Publications')
    result = run(state, draft)
    assert result['report_structure'] == 'fail'
    assert {'check': 'report_structure', 'result': 'fail'} in result['rendering_failures']


def test_baseline_report_values_are_checked():
    state = baseline_state()
    draft = render_report(state)
    result = verify(baseline_inputs(state), draft, draft)
    assert result['integrity_passed'], result['rendering_failures']
    tampered = draft.replace('Selected publications: 1', 'Selected publications: 4')
    failed = verify(baseline_inputs(state), tampered, draft)['rendering_failures']
    assert {f['field'] for f in failed} == {'selected_publications', 'deterministic_rerender'}


def test_markdown_is_read_with_a_parser():
    sections = parse_sections('## 1. Title\n\n- **Key:** `value`\n- second\n\nText *here*\n\n### Sub\n\nP')
    assert sections['Title'] == {'items': ['Key: value', 'second'], 'paragraphs': ['Text here']}
    assert sections['Title / Sub']['paragraphs'] == ['P']


def test_shown_citations_must_match_the_state():
    state = adaptive_state()
    draft = write_report(state).replace('a finding. [W1, W2]', 'a finding. [W1]', 1)
    result = run(state, draft)
    mismatch = next(f for f in result['rendering_failures'] if f['field'] == 'citations.claims')
    assert (mismatch['state'], mismatch['rendered']) == ([['W1', 'W2']], [['W1']])
    assert result['integrity_passed'] is False


def test_bibliography_entry_must_show_the_cited_record():
    state = adaptive_state()
    draft = write_report(state).replace('A. Author; 2021', 'A. Author; 2012', 1)
    result = run(state, draft)
    record = next(f for f in result['rendering_failures'] if f['field'] == 'bibliography_record')
    assert (record['publication_id'], record['not_shown']) == ('W2', ['publication_year'])


def test_bibliography_entry_must_be_unique_per_id():
    state = adaptive_state()
    draft = write_report(state)
    lines = draft.splitlines()
    entry = next(line for line in lines if 'OpenAlex ID: W2' in line)
    draft = draft.replace(entry, entry + '\n- **Second paper** — A. Author; 2021  \nOpenAlex ID: W2', 1)
    result = run(state, draft)
    record = next(f for f in result['rendering_failures'] if f.get('publication_id') == 'W2')
    assert record['entries'] == 2


def test_uncited_relevant_publications_are_listed_under_bibliography():
    state = adaptive_state(claims=[{'text': 'A claim.', 'citation_ids': ['W1']}])
    sections = parse_sections(write_report(state))
    references = sections['Supporting Publications / References']['items']
    bibliography = sections['Supporting Publications / Bibliography']['items']
    assert [('W1' in e, 'W2' in e) for e in references] == [(True, False)]
    assert [('W1' in e, 'W2' in e) for e in bibliography] == [(False, True)]
    assert not any('Not relevant' in e for e in references + bibliography)
    checks = {c['field']: c for c in run(state)['consistency']['rendered_values']}
    assert checks['reference_lists']['rendered'] == {'references': ['W1'], 'bibliography': ['W2']}
    assert checks['reference_lists']['result'] == 'pass'


def test_without_an_assessment_every_relevant_publication_is_in_the_bibliography():
    state = adaptive_state(assessment_status='skipped_budget')
    sections = parse_sections(write_report(state))
    assert sections['Supporting Publications / References']['paragraphs'] == [
        'No publication is cited in this report.']
    assert len(sections['Supporting Publications / Bibliography']['items']) == 2


def test_an_entry_in_the_wrong_list_is_a_rendering_failure():
    state = adaptive_state(claims=[{'text': 'A claim.', 'citation_ids': ['W1']}])
    draft = write_report(state)
    entry = next(line for line in draft.splitlines() if line.startswith('- **Second paper**'))
    second = draft.index('OpenAlex ID: W2') + len('OpenAlex ID: W2')
    moved = draft.replace('### References\n\n', '### References\n\n' + draft[draft.index(entry):second] + '\n', 1)
    moved = moved[:moved.rindex(entry)] + moved[moved.rindex('OpenAlex ID: W2') + len('OpenAlex ID: W2'):]
    failure = next(f for f in run(state, moved)['rendering_failures'] if f['field'] == 'reference_lists')
    assert failure['rendered'] == {'references': ['W2', 'W1'], 'bibliography': []}


def test_baseline_lists_uncited_selected_publications_under_bibliography():
    state = baseline_state()
    state['selected_publications'].append({'publication_id': 'W2', 'title': 'Paper 2', 'authors': ['B. Author'],
                                           'publication_year': 2022, 'doi': None,
                                           'url': 'https://openalex.org/W2'})
    state['synthesis_evidence'] = evidence_snapshot(state['selected_publications'])
    draft = render_report(state)
    sections = parse_sections(draft)
    assert [e.startswith('[W1]') for e in sections['Supporting Publications / References']['items']] == [True]
    assert [e.startswith('[W2]') for e in sections['Supporting Publications / Bibliography']['items']] == [True]
    assert verify(baseline_inputs(state), draft, draft)['integrity_passed']


def test_baseline_citations_are_read_for_every_kind():
    state = baseline_state()
    cite = {'text': 'A statement.', 'citation_ids': ['W1']}
    state['synthesis'].update(evidence_gaps=[cite], limitations=[cite, cite], contradictions=[cite],
                              recommendations=[cite])
    draft = render_report(state)
    checks = {c['field']: c for c in verify(baseline_inputs(state), draft, draft)['consistency']['rendered_values']}
    assert {kind: len(checks[f'citations.{kind}']['rendered']) for kind in (
        'claims', 'evidence_gaps', 'limitations', 'contradictions', 'recommendations', 'assessment')} == {
        'claims': 1, 'evidence_gaps': 1, 'limitations': 2, 'contradictions': 1, 'recommendations': 1,
        'assessment': 1}
    assert all(c['result'] == 'pass' for c in checks.values())


# --- A. Citation integrity -------------------------------------------------------

def test_each_citation_resolves_to_the_supplied_record():
    result = run(adaptive_state())
    integrity = result['citation_integrity']
    assert integrity['status'] == 'pass' and integrity['schema_enforces_membership'] is True
    assert [(c['item'], c['publication_id'], c['result']) for c in integrity['citations']] == [
        ('claims', 'W1', 'pass'), ('claims', 'W2', 'pass'), ('assessment', 'W1', 'pass')]
    assert result['metrics']['citation_integrity'] == {'citations': 3, 'failures': 0, 'failures_by_kind': {}}


def test_a_record_changed_after_the_call_fails_integrity():
    # The report is rendered from the changed record, so only this check sees it.
    state = adaptive_state()
    state['publications'][1]['publication_year'] = 2020
    result = run(state)
    failed = [c for c in result['citation_integrity']['citations'] if c['result'] != 'pass']
    assert [(c['publication_id'], c['result'], c['changed_fields']) for c in failed] == [
        ('W2', 'record_changed', ['publication_year'])]
    assert result['rendering_failures'] == [] and result['integrity_passed'] is False
    assert result['metrics']['citation_integrity']['failures_by_kind'] == {'record_changed': 1}


def test_an_id_that_was_not_supplied_fails_integrity():
    # The schema prevents this today; the check guards against a schema or model change.
    state = adaptive_state(claims=[{'text': 'A claim.', 'citation_ids': ['W9']}])
    results = {c['publication_id']: c['result'] for c in run(state)['citation_integrity']['citations']}
    assert results == {'W9': 'not_supplied', 'W1': 'pass'}


def test_a_cited_record_missing_or_duplicated_in_the_saved_evidence_fails_integrity():
    state = adaptive_state()
    state['publications'][1]['relevance_score'] = 1  # Dropped from the saved evidence.
    state['publications'].append(dict(state['publications'][0]))  # Deduplication failed.
    results = {c['publication_id']: c['result'] for c in run(state)['citation_integrity']['citations']}
    assert results == {'W1': 'duplicate_saved_record', 'W2': 'not_in_saved_evidence'}


def test_integrity_references_the_bibliographic_outcome_without_counting_it(monkeypatch, tmp_path):
    scripted(monkeypatch, (200, {}, {'message': {'DOI': LIU, 'title': ['A different paper entirely']}}))
    state = adaptive_state()
    rendered = write_report(state)
    client = crossref.CrossrefClient(cache_dir=tmp_path, version='x')
    result = verify(adaptive_inputs(state), rendered, rendered, client=client)
    accuracy = {c['publication_id']: c['bibliographic_accuracy'] for c in result['citation_integrity']['citations']}
    assert accuracy == {'W1': 'conflict_found', 'W2': 'unresolved'}
    assert result['citation_integrity']['status'] == 'pass'
    assert result['metrics']['citation_integrity']['failures'] == 0


def test_integrity_without_a_snapshot_is_not_checked_and_does_not_fail():
    state = adaptive_state()
    del state['synthesis_evidence']
    result = run(state)
    assert result['citation_integrity'] == {'status': 'not_checked', 'reason': 'no_supplied_snapshot',
                                            'citations': []}
    assert result['integrity_passed'] is True


def test_integrity_is_not_applicable_without_statements():
    state = adaptive_state(assessment_status='skipped_budget')
    assert run(state)['citation_integrity']['status'] == 'not_applicable'


def test_baseline_snapshot_is_checked_the_same_way():
    state = baseline_state()
    state['selected_publications'][0]['title'] = 'Paper one'
    draft = render_report(state)
    result = verify(baseline_inputs(state), draft, draft)
    assert result['citation_integrity']['citations'][0]['changed_fields'] == ['title']
    assert result['integrity_passed'] is False


# --- C. Generated text: review flags, never integrity failures ------------------

def test_counts_in_text_are_flagged_against_state():
    state = adaptive_state(claims=[
        {'text': 'Three studies report a finding.', 'citation_ids': ['W1']},
        {'text': 'Two cross-sectional studies agree.', 'citation_ids': ['W1']},
        {'text': 'One study reports it; 2 papers disagree.', 'citation_ids': ['W1', 'W2']}])
    result = run(state)
    flags = [(f['kind'], f['index'], f['stated'], f['authoritative']) for f in result['consistency']['text_flags']]
    assert flags == [('count_exceeds_evidence_set', 0, 3, 2), ('count_exceeds_citations', 1, 2, 1)]
    assert result['integrity_passed'] is True
    assert result['metrics']['consistency_flags_by_kind'] == {
        'count_exceeds_citations': 1, 'count_exceeds_evidence_set': 1}


@pytest.mark.parametrize('sufficient,text,flagged', [
    (True, 'The evidence is insufficient to answer the question.', True),
    (False, 'The sample is sufficient for a qualified answer.', True),
    (False, 'The evidence is insufficient for a qualified answer.', False),
    (True, 'The sample is sufficient for a qualified answer.', False),
])
def test_sufficiency_wording_is_flagged(sufficient, text, flagged):
    state = adaptive_state(evidence_sufficient=sufficient, assessment={'text': text, 'citation_ids': ['W1']})
    flags = [f for f in run(state)['consistency']['text_flags'] if f['kind'] == 'sufficiency_wording']
    assert bool(flags) is flagged
    if flagged:
        assert flags[0]['authoritative'] is sufficient


# --- B and outcomes -------------------------------------------------------------

def scripted(monkeypatch, *replies):
    replies = list(replies)
    monkeypatch.setattr(crossref, '_http_get', lambda url, **kwargs: replies.pop(0))


def test_bibliographic_conflicts_are_review_flags_only(monkeypatch, tmp_path):
    scripted(monkeypatch, (200, {}, {'message': {'DOI': LIU, 'title': ['A different paper entirely'],
                                                 'author': [{'family': 'Liu', 'sequence': 'first'}],
                                                 'issued': {'date-parts': [[2023]]}}}))
    state = adaptive_state()
    rendered = write_report(state)
    client = crossref.CrossrefClient(cache_dir=tmp_path, version='x')
    result = verify(adaptive_inputs(state), rendered, rendered, client=client)
    outcomes = {r['publication_id']: (r['outcome'], r.get('reason')) for r in result['bibliography']}
    assert outcomes == {'W1': ('conflict_found', None), 'W2': ('unresolved', 'no_doi')}
    assert result['integrity_passed'] is True and result['verification_status'] == 'completed'
    assert result['metrics']['bibliography'] == {
        'references': 2, 'verified': 0, 'conflict_found': 1, 'unresolved': 1, 'not_checked': 0,
        'unresolved_by_reason': {'no_doi': 1}}
    assert result['metrics']['conflicts_by_field'] == {'title': 1}


def test_time_budget_makes_verification_partial(tmp_path):
    state = adaptive_state()
    rendered = write_report(state)
    client = crossref.CrossrefClient(cache_dir=tmp_path, version='x', time_budget_seconds=0)
    result = verify(adaptive_inputs(state), rendered, rendered, client=client)
    assert result['verification_status'] == 'partial'
    assert result['bibliography'][0]['reason'] == 'time_budget_exhausted'
    assert result['integrity_passed'] is True


def test_checkpoint_without_lookups_is_partial():
    result = run(adaptive_state())
    assert result['verification_status'] == 'partial' and result['crossref'] == {'lookups': 'not_run'}
    assert {r['outcome'] for r in result['bibliography'] if r['publication_id'] == 'W1'} == {'not_checked'}


def test_verifier_error_still_writes_the_report(monkeypatch, tmp_path):
    def broken(*args, **kwargs):
        raise RuntimeError('bug')

    monkeypatch.setattr(report_finalise, 'verify', broken)
    state = adaptive_state()
    draft = write_report(state)
    verification, final_report, files = finalise_report('adaptive', state, draft, lambda: draft, tmp_path / 'run')
    assert verification['verification_status'] == 'failed' and verification['error'] == {'type': 'RuntimeError'}
    assert verification['integrity_passed'] is None and verification['mechanical_checks_passed'] is False
    for name in ('report_draft.md', 'verification.json', 'report.md', 'report.html'):
        assert (tmp_path / 'run' / name).is_file()
    assert final_report.startswith(draft) and 'Verifier error: RuntimeError' in final_report


def test_issues_are_counted_on_the_draft_before_any_change(tmp_path):
    state = adaptive_state(claims=[{'text': 'Three studies agree.', 'citation_ids': ['W1']}])
    before = copy.deepcopy(state['assessment_results'])
    draft = write_report(state)
    verification, final_report, files = finalise_report('adaptive', state, draft, lambda: draft, tmp_path / 'run')
    assert (tmp_path / 'run' / 'report_draft.md').read_text() == draft
    assert final_report.startswith(draft)  # The LLM text is never edited.
    assert state['assessment_results'] == before
    saved = json.loads((tmp_path / 'run' / 'verification.json').read_text())
    assert saved['metrics']['consistency_flags'] == 1 == verification['metrics']['consistency_flags']


def test_crossref_responses_used_are_copied_into_the_run(monkeypatch, tmp_path):
    scripted(monkeypatch, (404, {}, None))
    state = adaptive_state()
    draft = write_report(state)
    finalise_report('adaptive', state, draft, lambda: draft, tmp_path / 'run')
    saved = [json.loads(p.read_text()) for p in (tmp_path / 'run' / 'crossref').glob('*.json')]
    assert [(s['doi'], s['result'], s['source']) for s in saved] == [(LIU, 'not_found', 'crossref')]
    assert saved[0]['retrieved_at']
    ledger = [r for r in state['execution']['usage_ledger'] if r['component'] == 'crossref']
    assert [(r['status'], r['budgeted']) for r in ledger] == [('not_found', False)]


def test_rerender_happens_before_the_state_is_touched(tmp_path):
    # A state with no usage summary yet: creating the Crossref usage tracker adds
    # one, which would change a later re-render and fake a rendering failure.
    state = adaptive_state()
    draft = write_report(state)
    verification, _, _ = finalise_report('adaptive', state, draft, lambda: write_report(state), tmp_path / 'run')
    assert verification['integrity_passed'] is True, verification['rendering_failures']


def test_footer_shows_resources_used_and_run_time(tmp_path):
    from agent.api_usage import APIUsageTracker, UsageLimits
    state = adaptive_state()
    state['execution']['runtime_seconds'] = 12.5
    usage = APIUsageTracker(state['execution'], UsageLimits())
    usage.record('assessment', model='gpt-6-luna', usage={'input_tokens': 900, 'output_tokens': 100,
                                                          'total_tokens': 1000})
    usage.record('openalex')
    draft = write_report(state)
    finalise_report('adaptive', state, draft, lambda: write_report(state), tmp_path / 'run', limits='API calls 40')
    page = (tmp_path / 'run' / 'report.html').read_text()
    footer = page.split('<footer>')[1]
    assert 'Limits: API calls 40' in footer
    assert 'Used: API calls 2, tokens 1000, OpenAlex requests 1, Crossref requests 1, estimated cost USD 0.0001' in footer
    assert 'Run time: 12.50 s, of which API latency ' in footer
    assert 'Verification time: ' in footer and ' s, of which Crossref ' in footer
