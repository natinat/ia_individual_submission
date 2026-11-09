"""Offline migration checks for current evaluations and preserved workbooks."""
import hashlib
import importlib
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from openpyxl import Workbook, load_workbook

from agent.assessment_judge import EvidenceAssessment
from agent.screening_judge import BatchScreeningResult, ScreeningItem
from evaluation import evaluate_assessment as assessment
from evaluation import evaluate_evidence_sufficiency as evidence
from evaluation import evaluate_screening as synthetic
from evaluation import evaluate_screening_sample as screening

DATA = Path(__file__).resolve().parents[1] / 'evaluation' / 'data'


def assessment_result():
    return EvidenceAssessment(
        synthesised_findings_gaps='Synthetic synthesis', evidence_strengths=['Finding'],
        evidence_limitations=['Small study'], contradictions=[], future_research_directions=[],
        justification='Synthetic evidence', evidence_sufficient=False,
    )


def assessment_workbook(path):
    wb = Workbook()
    ws = wb.active
    ws.title = assessment.TAB
    ws.append([assessment.HEADERS[k] for k in ('research_question', 'subquestions', 'description', 'mappings', 'evidence')]
              + ['final_decision', 'human_final_decision'])
    ws.append(['Question?', json.dumps([{'id': 'SQ1', 'question': 'Aspect?'}]), 'Synthetic case',
               json.dumps({'SQ1': ['P1']}), json.dumps([{
                   'publication_id': 'P1', 'title': 'Paper', 'key_findings': ['Finding'],
                   'gaps_by_subquestion': {'SQ1': ['Uncertain effect']}, 'relevance_score': 4,
               }]), 'legacy_stop', 'legacy_human_stop'])
    wb.save(path)
    wb.close()


def screening_workbook(path):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Screening annotations'
    ws.append(['research_question', 'publication_id', 'title', 'abstract', 'retrieved_for_SQ',
               'human_relevance_1_4', 'judge_relevance_1_4', 'judge_mapped_SQ_IDs'])
    ws.append(['Question?', 'P1', 'Paper', 'Abstract', 'SQ1', 4, 2, 'SQ2'])
    maps = wb.create_sheet('Mapping pairs')
    maps.append(['publication_id', 'subquestion_id', 'subquestion_text', 'human_mapped_0_1'])
    maps.append(['P1', 'SQ1', 'Aspect?', 1])
    maps.append(['P1', 'SQ2', 'Another aspect?', 1])
    wb.save(path)
    wb.close()


def test_assessment_uses_current_signature_and_preserves_old_columns(tmp_path, monkeypatch):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'output.xlsx'
    assessment_workbook(source)
    before = source.read_bytes()
    judge = Mock(return_value=assessment_result())
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    assert assessment.main(['--input', str(source), '--output', str(output)]) == 0
    args = judge.call_args.kwargs
    assert args['coverage_counts'] == {'SQ1': 1}
    assert args['plan'].search_queries == []
    assert args['execution_status'] == 'evaluation_scenario'
    assert 'search_history' not in args
    assert args['publications'][0]['gaps_by_subquestion'] == {'SQ1': ['Uncertain effect']}
    assert source.read_bytes() == before
    wb = load_workbook(output)
    ws = wb[assessment.TAB]
    cols = {c.value: c.column for c in ws[1]}
    assert ws.cell(2, cols['final_decision']).value == 'legacy_stop'
    assert ws.cell(2, cols['human_final_decision']).value == 'legacy_human_stop'
    assert ws.cell(2, cols['assessment_evidence_sufficient']).value is False
    assert json.loads(ws.cell(2, cols['assessment_evidence_strengths']).value) == ['Finding']
    wb.close()
    with pytest.raises(SystemExit):
        assessment.main(['--input', str(source), '--output', str(output)])
    assert judge.call_count == 1


def test_assessment_validate_never_calls_judge_or_writes(tmp_path, monkeypatch):
    source = tmp_path / 'input.xlsx'
    assessment_workbook(source)
    judge = Mock(side_effect=AssertionError('Unexpected API call'))
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    assert assessment.main(['--input', str(source), '--validate']) == 0
    judge.assert_not_called()
    assert sorted(p.name for p in tmp_path.iterdir()) == ['input.xlsx']


def test_truncated_supplied_assessment_scenario_fails_before_api(monkeypatch, capsys):
    judge = Mock(side_effect=AssertionError('Unexpected API call'))
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    assert assessment.main(['--input', str(DATA / 'assessement_evaluation_sample.xlsx'), '--rows', '2', '--legacy-input', '--validate']) == 1
    assert 'missing from exported evidence' in capsys.readouterr().out
    judge.assert_not_called()


@pytest.mark.parametrize('name,count', [
    ('screening_judge_deduplicated_76.xlsx', 75),
    ('screening_judge_deduplicated_76_results.xlsx', 76),
])
def test_both_supplied_screening_layouts_validate_without_calls(name, count, monkeypatch, capsys):
    source = DATA / name
    before = hashlib.sha256(source.read_bytes()).digest()
    judge = Mock(side_effect=AssertionError('Unexpected API call'))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    assert screening.main(['--input', str(source), '--validate']) == 0
    assert f'{count} publications' in capsys.readouterr().out
    judge.assert_not_called()
    assert hashlib.sha256(source.read_bytes()).digest() == before


def test_screening_extracts_current_fields_without_label_leakage(tmp_path, monkeypatch):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'output.xlsx'
    screening_workbook(source)
    before = source.read_bytes()
    judge = Mock(return_value=BatchScreeningResult(results=[ScreeningItem(
        publication_id='P1', relevance_score=4, relevance_justification='Relevant',
        key_findings=['Finding'], gaps_by_subquestion={'SQ1': ['No comparison']},
    )]))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    assert screening.main(['--input', str(source), '--output', str(output)]) == 0
    rq, subquestions, publications = judge.call_args.args
    assert publications == [{'publication_id': 'P1', 'title': 'Paper', 'abstract': 'Abstract',
                             'retrieved_for_subquestion_ids': ['SQ1']}]
    assert source.read_bytes() == before
    wb = load_workbook(output)
    ws = wb['Screening annotations']
    cols = screening.headers(ws)
    assert ws.cell(2, cols['judge_relevance_1_4']).value == 2
    assert ws.cell(2, cols['judge_mapped_SQ_IDs']).value == 'SQ2'
    assert ws.cell(2, cols['current_relevance_1_4']).value == 4
    assert json.loads(ws.cell(2, cols['current_gaps_by_subquestion']).value) == {'SQ1': ['No comparison']}
    assert wb['Mapping pairs'].cell(2, 4).value == 1
    wb.close()
    assert screening.main(['--input', str(source), '--output', str(output), '--resume']) == 0
    assert judge.call_count == 1
    with pytest.raises(SystemExit):
        screening.main(['--input', str(source), '--output', str(output)])


def test_synthetic_screening_uses_retrieval_gap_contract(monkeypatch):
    def judge(rq, subquestions, publications):
        results = []
        for publication in publications:
            expected = next(s['expected'][publication['publication_id']] for s in synthetic.SCENARIOS
                            if publication['publication_id'] in s['expected'])
            results.append(ScreeningItem(
                publication_id=publication['publication_id'], relevance_score=expected.get('score', 1),
                relevance_justification='Synthetic', key_findings=['Finding'] if expected['findings'] else [],
                gaps_by_subquestion={sid: [] for sid in publication['retrieved_for_subquestion_ids']},
            ))
        return BatchScreeningResult(results=results)
    monkeypatch.setattr(synthetic, 'evaluate_screening_batch', judge)
    synthetic.main([])


def test_current_sufficiency_evaluator_writes_semantic_outputs(tmp_path, monkeypatch):
    output = tmp_path / 'results.json'
    judge = Mock(return_value=assessment_result())
    monkeypatch.setattr(evidence, 'evaluate_assessment', judge)
    assert evidence.main(['--validate']) == 0
    judge.assert_not_called()
    assert evidence.main(['--output', str(output)]) == 0
    saved = json.loads(output.read_text())
    assert len(saved) == len(evidence.load_cases(evidence.DEFAULT_INPUT))
    assert all('evidence_sufficient' in row['assessment'] and 'decision' not in row['assessment'] for row in saved)
    with pytest.raises(SystemExit):
        evidence.main(['--output', str(output)])


@pytest.mark.parametrize('name', ['evaluate_relevance', 'evaluate_sufficiency', 'evaluate_sufficiency_test2',
                                 'evaluate_sufficiency_consolidated', 'evaluate_sufficiency_revise_plan'])
def test_legacy_evaluator_imports_do_not_call_apis(name, monkeypatch):
    from archive import relevance_judge, sufficiency_judge
    relevance = Mock(side_effect=AssertionError('Unexpected legacy call'))
    sufficiency = Mock(side_effect=AssertionError('Unexpected legacy call'))
    monkeypatch.setattr(relevance_judge, 'evaluate_relevance', relevance)
    monkeypatch.setattr(sufficiency_judge, 'evaluate_sufficiency', sufficiency)
    importlib.import_module('archive.' + name)
    relevance.assert_not_called()
    sufficiency.assert_not_called()


def test_current_assessment_requires_explicit_legacy_input(monkeypatch, capsys):
    judge = Mock(side_effect=AssertionError('Unexpected API call'))
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    args = ['--input', str(DATA / 'assessement_evaluation_sample.xlsx'), '--rows', '3', '--validate']
    assert assessment.main(args) == 1
    assert '--legacy-input' in capsys.readouterr().out
    assert assessment.main(args + ['--legacy-input']) == 0
    judge.assert_not_called()


def test_current_assessment_accepts_current_headers_and_row_status(tmp_path, monkeypatch):
    source, output = tmp_path / 'current.xlsx', tmp_path / 'out.xlsx'
    assessment_workbook(source)
    wb = load_workbook(source)
    ws = wb[assessment.TAB]
    ws.cell(1, 2, 'subquestions')
    ws.cell(1, 5, 'publications')
    ws.cell(1, 8, 'execution_status')
    ws.cell(2, 8, 'coverage_met')
    wb.save(source)
    wb.close()
    judge = Mock(return_value=assessment_result())
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    assert assessment.main(['--input', str(source), '--output', str(output)]) == 0
    assert judge.call_args.kwargs['execution_status'] == 'coverage_met'


@pytest.mark.parametrize('field,value', [
    ('relevance_score', 5),
    ('key_findings', None),
    ('gaps_by_subquestion', None),
    ('gaps_by_subquestion', {'UNKNOWN': []}),
    ('gaps_by_subquestion', {'SQ1': 'not a list'}),
])
def test_assessment_preflights_all_rows_before_paid_calls(tmp_path, monkeypatch, field, value):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'out.xlsx'
    assessment_workbook(source)
    wb = load_workbook(source)
    ws = wb[assessment.TAB]
    values = [cell.value for cell in ws[2]]
    publications = json.loads(values[4])
    publications[0][field] = value
    values[4] = json.dumps(publications)
    ws.append(values)
    wb.save(source)
    wb.close()
    judge = Mock(side_effect=AssertionError('Unexpected API call'))
    monkeypatch.setattr(assessment, 'evaluate_assessment', judge)
    assert assessment.main(['--input', str(source), '--output', str(output)]) == 1
    judge.assert_not_called()
    assert not output.exists()


@pytest.mark.parametrize('column,value', [('abstract', ''), ('human_relevance_1_4', 5), ('retrieved_for_SQ', 'UNKNOWN')])
def test_screening_preflights_before_paid_calls(tmp_path, monkeypatch, column, value):
    source = tmp_path / 'input.xlsx'
    screening_workbook(source)
    wb = load_workbook(source)
    ws = wb['Screening annotations']
    ws.cell(2, screening.headers(ws)[column], value)
    wb.save(source)
    wb.close()
    judge = Mock(side_effect=AssertionError('Unexpected call'))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    with pytest.raises(ValueError):
        screening.main(['--input', str(source)])
    judge.assert_not_called()


@pytest.mark.parametrize('field,value', [
    ('current_key_findings', '[" "]'),
    ('current_gaps_by_subquestion', '{"SQ2": []}'),
    ('current_gaps_by_subquestion', '{"SQ1": ["a", "b", "c"]}'),
    ('current_input_sha256', 'wrong'),
])
def test_screening_resume_rejects_invalid_saved_fields(tmp_path, monkeypatch, field, value):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'out.xlsx'
    screening_workbook(source)
    judge = Mock(return_value=BatchScreeningResult(results=[ScreeningItem(
        publication_id='P1', relevance_score=4, relevance_justification='Relevant',
        key_findings=['Finding'], gaps_by_subquestion={'SQ1': []},
    )]))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    assert screening.main(['--input', str(source), '--output', str(output)]) == 0
    wb = load_workbook(output)
    ws = wb['Screening annotations']
    ws.cell(2, screening.headers(ws)[field], value)
    wb.save(output)
    wb.close()
    with pytest.raises(ValueError):
        screening.main(['--input', str(source), '--output', str(output), '--resume'])
    assert judge.call_count == 1


def test_screening_resume_rejects_changed_source_inputs(tmp_path, monkeypatch):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'out.xlsx'
    screening_workbook(source)
    judge = Mock(return_value=BatchScreeningResult(results=[ScreeningItem(
        publication_id='P1', relevance_score=4, relevance_justification='Relevant',
        key_findings=['Finding'], gaps_by_subquestion={'SQ1': []},
    )]))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    screening.main(['--input', str(source), '--output', str(output)])
    wb = load_workbook(source)
    ws = wb['Screening annotations']
    ws.cell(2, screening.headers(ws)['abstract'], 'Changed abstract')
    wb.save(source)
    wb.close()
    with pytest.raises(ValueError, match='Resume inputs differ'):
        screening.main(['--input', str(source), '--output', str(output), '--resume'])
    assert judge.call_count == 1


def test_screening_checkpoints_batches_and_resumes_after_failure(tmp_path, monkeypatch):
    source, output = tmp_path / 'input.xlsx', tmp_path / 'out.xlsx'
    screening_workbook(source)
    wb = load_workbook(source)
    ws = wb['Screening annotations']
    row = [c.value for c in ws[2]]
    row[1] = 'P2'
    ws.append(row)
    wb.save(source)
    wb.close()
    first = BatchScreeningResult(results=[ScreeningItem(
        publication_id='P1', relevance_score=4, relevance_justification='Relevant',
        key_findings=['Finding'], gaps_by_subquestion={'SQ1': []},
    )])
    judge = Mock(side_effect=[first, RuntimeError('Synthetic API failure')])
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    args = ['--input', str(source), '--output', str(output), '--batch-size', '1']
    with pytest.raises(RuntimeError, match='Synthetic API failure'):
        screening.main(args)
    assert output.exists()
    wb = load_workbook(output)
    ws = wb['Screening annotations']
    cols = screening.headers(ws)
    metrics = dict(wb['Current screening metrics'].iter_rows(min_row=2, values_only=True))
    assert metrics['Screened publications'] == 1
    assert metrics['Source publications'] == 2
    assert metrics['Evaluation status'].startswith('Partial')
    assert ws.cell(2, cols['current_screening_schema']).value == screening.SCHEMA_VERSION
    assert ws.cell(3, cols['current_screening_schema']).value is None
    wb.close()
    judge.side_effect = None
    judge.return_value = BatchScreeningResult(results=[ScreeningItem(
        publication_id='P2', relevance_score=3, relevance_justification='Relevant',
        key_findings=['Another finding'], gaps_by_subquestion={'SQ1': []},
    )])
    assert screening.main(args + ['--resume']) == 0
    assert [p['publication_id'] for p in judge.call_args.args[2]] == ['P2']
    assert judge.call_count == 3


@pytest.mark.parametrize('mode', ['--list', '--validate'])
def test_synthetic_screening_offline_modes(monkeypatch, mode):
    judge = Mock(side_effect=AssertionError('Unexpected call'))
    monkeypatch.setattr(synthetic, 'evaluate_screening_batch', judge)
    assert synthetic.main([mode]) == 0
    judge.assert_not_called()


def test_synthetic_screening_reports_failed_hypothesis_and_saves_current_fields(tmp_path, monkeypatch):
    output = tmp_path / 'synthetic.json'
    def judge(rq, subquestions, publications):
        return BatchScreeningResult(results=[ScreeningItem(
            publication_id=p['publication_id'], relevance_score=1, relevance_justification='Synthetic',
            key_findings=['Finding'], gaps_by_subquestion={sid: [] for sid in p['retrieved_for_subquestion_ids']},
        ) for p in publications])
    mock = Mock(side_effect=judge)
    monkeypatch.setattr(synthetic, 'evaluate_screening_batch', mock)
    assert synthetic.main(['--scenario', '1', '--output', str(output)]) == 1
    saved = json.loads(output.read_text())
    assert saved[0]['checks']['R1']['score'] is False
    assert 'gaps_by_subquestion' in saved[0]['results'][0]
    assert 'mapped_subquestion_ids' not in saved[0]['results'][0]
    assert all('mapping' not in expected and 'limitations' not in expected
               for scenario in synthetic.SCENARIOS for expected in scenario['expected'].values())
    with pytest.raises(SystemExit):
        synthetic.main(['--scenario', '1', '--output', str(output)])
    assert mock.call_count == 1


@pytest.mark.parametrize('existing_note', [None, 'Reviewer note to preserve'])
def test_simple_sample_supports_score_labels_and_qualitative_gaps(tmp_path, monkeypatch, existing_note):
    source, output = tmp_path / 'sample.xlsx', tmp_path / 'results.xlsx'
    wb = Workbook()
    ws = wb.active
    ws.title = 'Sheet1'
    ws.append(['research_question', 'publication_id', 'title', 'abstract', 'retrieved_for_SQ',
               'human_relevance_1_4', 'jung_identified_gaps'])
    ws.append(['Question?', 'P1', 'Paper', 'Abstract', 'SQ1', 4, existing_note])
    definitions = wb.create_sheet('Subquestions')
    definitions.append(['subquestion_id', 'subquestion_text'])
    definitions.append(['SQ1', 'Aspect?'])
    wb.save(source)
    wb.close()
    before = source.read_bytes()
    judge = Mock(return_value=BatchScreeningResult(results=[ScreeningItem(
        publication_id='P1', relevance_score=4, relevance_justification='Relevant',
        key_findings=['Finding to review'], gaps_by_subquestion={'SQ1': ['Gap to review']},
    )]))
    monkeypatch.setattr(screening, 'evaluate_screening_batch', judge)
    assert screening.main(['--input', str(source), '--validate']) == 0
    judge.assert_not_called()
    assert screening.main(['--input', str(source), '--output', str(output)]) == 0
    assert judge.call_args.args[2] == [{'publication_id': 'P1', 'title': 'Paper', 'abstract': 'Abstract',
                                       'retrieved_for_subquestion_ids': ['SQ1']}]
    assert source.read_bytes() == before
    wb = load_workbook(output)
    ws = wb['Sheet1']
    cols = screening.headers(ws)
    gap_display = ws.cell(2, cols['jung_identified_gaps']).value
    assert gap_display == existing_note if existing_note else json.loads(gap_display) == {'SQ1': ['Gap to review']}
    assert json.loads(ws.cell(2, cols['current_gaps_by_subquestion']).value) == {'SQ1': ['Gap to review']}
    metrics = dict(wb['Current screening metrics'].iter_rows(min_row=2, values_only=True))
    assert metrics['Relevance n'] == 1
    assert metrics['Relevance f1'] == 1
    assert metrics['Relevance MAE (1–4)'] == 0
    wb.close()
