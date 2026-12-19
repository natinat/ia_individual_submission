"""Golden title pairs for the verifier's title comparison (ADR-004).

They bound the similarity threshold: the first table must match, the second
must not, whatever the ratio of the two strings.
"""
import pytest

from agent.crossref import TITLE_SIMILARITY_THRESHOLD, compare_titles, normalise_text

MUST_MATCH = [
    # (OpenAlex title, Crossref title, Crossref subtitle, expected rule)
    ('Sleep Habits In Children', 'sleep habits in children', None, 'equal_after_normalisation'),
    ('SLEEP HABITS IN CHILDREN', 'Sleep habits in children', None, 'equal_after_normalisation'),
    ('Sleep habits - a review', 'Sleep habits – a review', None, 'equal_after_normalisation'),
    ('Sleep habits — a review', 'Sleep habits ‐ a review', None, 'equal_after_normalisation'),
    ('Sleep habits − a review', 'Sleep habits ‑ a review', None, 'equal_after_normalisation'),
    ('Self-report measures of sleep', 'Self report measures of sleep', None, 'equal_after_normalisation'),
    ('Self-report measures of sleep', 'Selfreport measures of sleep', None, 'equal_without_spaces'),
    ('Self report measures of sleep', 'Selfreport measures of sleep', None, 'equal_without_spaces'),
    ('Café culture and sleep', 'Cafe culture and sleep', None, 'equal_after_normalisation'),
    ('Naïve Bayes for sleep staging', 'Naive Bayes for sleep staging', None, 'equal_after_normalisation'),
    ('Sleep & screens', 'Sleep and screens', None, 'equal_after_normalisation'),
    ('<i>In vitro</i> sleep &amp; mice', 'In vitro sleep and mice', None, 'equal_after_normalisation'),
    ('Sleep <sup>2</sup> study', 'Sleep 2 study', None, 'equal_after_normalisation'),
    ('Sleep in children: a review', 'Sleep in children', 'A review', 'equal_after_normalisation'),
    ('Sleep in children', 'Sleep in children', 'a review', 'subtitle_removed'),
    ('Sleep in children: a review', 'Sleep in children', None, 'subtitle_removed'),
    ('Bedtime routines and sleep quality in school-aged children',
     'Bedtime routines and sleep quality in school aged childen', None, 'similarity'),
    ('Behaviour problems and sleep in adolescents', 'Behavior problems and sleep in adolescents',
     None, 'similarity'),
]

MUST_NOT_MATCH = [
    ('Effects of screen time on sleep', 'Effects of sleep on screen time'),
    ('Sleep habits among children aged 6 to 12 years in urban schools',
     'Sleep habits among adolescents aged 6 to 12 years in urban schools'),
    ('Screen time is associated with sleep quality in children',
     'Screen time is not associated with sleep quality in children'),
    ('Sleep in children: a systematic review', 'Sleep in children: a cohort study'),
    ('Generative AI and critical thinking in undergraduates',
     'Generative AI and creative thinking in undergraduates'),
    ('Evaluating verifiability in generative search engines',
     'Evaluating factuality in generative search engines'),
]


@pytest.mark.parametrize('ours,theirs,subtitle,rule', MUST_MATCH)
def test_titles_that_must_match(ours, theirs, subtitle, rule):
    result = compare_titles(ours, theirs, subtitle)
    assert result['result'] in ('match', 'match_minor_difference'), result
    assert result['rule'] == rule
    if rule == 'similarity':
        # Both titles are kept so a reviewer can see the difference.
        assert result['result'] == 'match_minor_difference'
        assert result['ratio'] >= TITLE_SIMILARITY_THRESHOLD
        assert result['openalex'] == ours and result['crossref'] == theirs


@pytest.mark.parametrize('ours,theirs', MUST_NOT_MATCH)
def test_titles_that_must_not_match(ours, theirs):
    result = compare_titles(ours, theirs)
    assert result['result'] == 'conflict', result
    assert result['openalex'] == ours and result['crossref'] == theirs


def test_a_high_ratio_alone_is_not_enough():
    # Adding "not" keeps the character ratio above the threshold; the
    # word-level guard is what makes it a conflict.
    result = compare_titles('Screen time is associated with sleep quality in children',
                            'Screen time is not associated with sleep quality in children')
    assert result['ratio'] >= TITLE_SIMILARITY_THRESHOLD
    assert result['reason'] == 'negation_changed'


def test_threshold_is_a_named_setting():
    pair = ('Sleep quality in children', 'Sleep qualty in childrn')
    assert compare_titles(*pair, threshold=0.99)['result'] == 'conflict'
    assert compare_titles(*pair, threshold=0.8)['result'] == 'match_minor_difference'


def test_normalisation_is_identical_for_both_sides():
    assert normalise_text('  ÉTUDE—de   l’enfant &amp; <b>sommeil</b> ') == 'etude de l enfant and sommeil'
