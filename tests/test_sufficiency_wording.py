"""Golden examples for the sufficiency-wording check (R-020, ADR-004).

The check proposes candidate flags when the assessment's wording about the
answer, or the evidence as a whole, contradicts evidence_sufficient in the
state. These tables bound it: each sentence MUST or MUST NOT flag, in both
directions. Wording about causation, a specific claim, generalisation or a
subgroup must never flag.
"""
import pytest

from agent.verifier import text_flags

# The two trial-2 assessments (evidence/trials/2026-12-19_fda85ff_trial-2.md), verbatim.
TRIAL2_ADAPTIVE = (
    'This sample supports a qualified, preliminary answer: it identifies child age and sex, behavioral '
    'difficulties, parental napping beliefs, childcare nap policies, bedtime routines, and selected '
    'family-context correlates as associated with aspects of sleep. However, evidence is uneven across ages '
    'and populations, several studies are observational or narrowly sampled, and the abstracts do not support '
    'causal conclusions or a comprehensive ranking of factors.')
TRIAL2_BASELINE = (
    'The sample supports a qualified, preliminary answer: screen time, household income, parent–child sleep '
    'interactions, and bedtime parental involvement are associated with aspects of young children’s sleep in '
    'the supplied studies. It does not support a causal ranking of factors or a comprehensive account for all '
    'children aged 1–5, given the varied age ranges, samples, and measures.')

# (sentence, state's evidence_sufficient, must flag)
GOLDEN = [
    # The state says sufficient: flag only wording that the answer or the evidence as a whole is insufficient.
    ('The evidence is insufficient to answer the question.', True, True),
    ('The sample does not allow a conclusion about the research question.', True, True),
    ('Insufficient evidence for a qualified answer.', True, True),
    ('The abstracts are not sufficient.', True, True),
    ('The supplied evidence does not allow an answer.', True, True),
    ('The research question cannot be answered from these abstracts.', True, True),
    ('The evidence is not sufficient for a qualified preliminary answer.', True, True),
    (TRIAL2_ADAPTIVE, True, False),
    (TRIAL2_BASELINE, True, False),
    ('The abstracts do not support a causal claim.', True, False),
    ('These studies do not establish causation.', True, False),
    ('The evidence is insufficient to establish causation.', True, False),
    ('Evidence is insufficient for children aged 1.', True, False),
    ('The findings cannot be generalised to all children aged 1-5.', True, False),
    ('It does not support a causal ranking of factors.', True, False),
    ('No single study is sufficient to explain sleep differences.', True, False),
    ('Sufficient for a qualified preliminary answer.', True, False),
    ('The evidence is sufficient, though limited.', True, False),
    # The state says insufficient: flag only wording that the answer or the evidence as a whole is sufficient.
    (TRIAL2_ADAPTIVE, False, True),
    (TRIAL2_BASELINE, False, True),
    ('Sufficient for a qualified preliminary answer.', False, True),
    ('The evidence is sufficient, though limited.', False, True),
    ('This sample supports a qualified answer.', False, True),
    ('The evidence is sufficient.', False, True),
    ('The sample is sufficient for a qualified, preliminary answer.', False, True),
    ('The abstracts support a qualified  preliminary\nanswer.', False, True),
    ('The evidence is insufficient to answer the question.', False, False),
    ('Insufficient evidence for a qualified answer.', False, False),
    ('The sample does not support a qualified answer.', False, False),
    ('The evidence is not sufficient for a qualified preliminary answer.', False, False),
    ('The sample does not allow a conclusion about the research question.', False, False),
    ('The abstracts do not support a causal claim.', False, False),
    ('These studies do not establish causation.', False, False),
    ('No single study is sufficient to explain sleep differences.', False, False),
]


def flags_for(text, sufficient):
    inputs = {'system': 'adaptive', 'evidence': [{}, {}], 'evidence_sufficient': sufficient,
              'statements': [('assessment', 0, {'text': text, 'citation_ids': ['W1']})]}
    return [f for f in text_flags(inputs, 'run-x') if f['kind'] == 'sufficiency_wording']


@pytest.mark.parametrize('text, sufficient, must_flag', GOLDEN,
                         ids=[f"{'flag' if g[2] else 'no-flag'}-state-{g[1]}-{i}" for i, g in enumerate(GOLDEN)])
def test_golden_sufficiency_wording(text, sufficient, must_flag):
    flags = flags_for(text, sufficient)
    assert bool(flags) is must_flag, text
    if must_flag:
        assert flags[0]['authoritative'] is sufficient
        assert flags[0]['excerpt'] in text  # The words that triggered it, for the reviewer.


def test_both_directions_are_covered_for_each_trial2_text():
    directions = {(text, sufficient) for text, sufficient, _ in GOLDEN if text in (TRIAL2_ADAPTIVE, TRIAL2_BASELINE)}
    assert directions == {(TRIAL2_ADAPTIVE, True), (TRIAL2_ADAPTIVE, False),
                          (TRIAL2_BASELINE, True), (TRIAL2_BASELINE, False)}


def test_flags_are_candidates_with_stable_ids():
    first = flags_for('The evidence is insufficient to answer the question.', True)
    again = flags_for('The evidence is insufficient to answer the question.', True)
    assert first == again
    assert first[0]['status'] == 'candidate'
    assert first[0]['id'] == 'run-x:sufficiency_wording:assessment:0:1'


def test_candidate_flags_reach_every_artefact_worded_for_review(tmp_path):
    import json
    from agent.report_finalise import finalise_report
    from agent.report_write import write_report
    from tests.test_verifier import adaptive_state
    state = adaptive_state(evidence_sufficient=True,
                           assessment={'text': 'The evidence is insufficient to answer the question.',
                                       'citation_ids': ['W1']})
    draft = write_report(state)
    finalise_report('adaptive', state, draft, lambda: draft, tmp_path / 'run', lookups=False)
    verification = json.loads((tmp_path / 'run' / 'verification.json').read_text())
    flag = verification['consistency']['text_flags'][0]
    assert flag['status'] == 'candidate'
    assert flag['id'].startswith('adaptive-') and flag['id'].endswith(':sufficiency_wording:assessment:0:1')
    assert verification['metrics']['candidate_flags'] == 1
    assert verification['metrics']['candidate_flags_by_kind'] == {'sufficiency_wording': 1}
    sentence = ('Possible inconsistency, for review: the text may say the evidence is insufficient '
                '("insufficient to answer the question"), while the state records evidence_sufficient = True')
    report = (tmp_path / 'run' / 'report.md').read_text()
    assert f"- {sentence} (`{flag['id']}`)" in report
    assert '**Possible inconsistencies in the generated text, for review:** 1' in report
    page = (tmp_path / 'run' / 'report.html').read_text()
    assert sentence.replace('"', '&quot;') in page
    assert '1 possible inconsistency for review' in page
    flag_text = page.split('class="flag">')[1].split('</span>')[0]
    assert 'Review flag' not in page and 'contradict' not in flag_text.lower()
