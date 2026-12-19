"""Crossref client and reference checks; Crossref is always mocked (ADR-004)."""
import json

import pytest
import requests

from agent import crossref
from agent.api_usage import APIUsageTracker, UsageLimits
from agent.crossref import CrossrefClient
from agent.verifier import check_reference

ZILBERSTEIN = '10.1609/aimag.v17i3.1232'
LIU = '10.18653/v1/2023.findings-emnlp.467'


VENUE = 'Findings of the Association for Computational Linguistics: EMNLP 2023'


def message(doi=LIU, title='Evaluating verifiability in generative search engines', family='Liu', year=2023,
            subtitle=None, date_field='published-print', others=('Zhang',), venue=VENUE):
    record = {'DOI': doi.upper(), 'title': [title],
              'author': [{'given': 'Nelson', 'family': family, 'sequence': 'first'}] +
                        [{'family': name, 'sequence': 'additional'} for name in others],
              date_field: {'date-parts': [[year, 12]]},
              'container-title': [venue] if venue else []}
    if subtitle:
        record['subtitle'] = [subtitle]
    return record


def publication(doi=f'https://doi.org/{LIU}', title='Evaluating Verifiability in Generative Search Engines',
                authors=('Nelson F. Liu', 'Tianyi Zhang'), year=2023, pid='W1', venue=VENUE):
    return {'publication_id': pid, 'doi': doi, 'title': title, 'authors': list(authors),
            'publication_year': year, 'venue': venue}


class Script:
    """Replies in order; each reply is (status, headers, body) or an exception."""

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, url, *, params, headers, timeout):
        self.calls.append({'url': url, 'params': params, 'headers': headers, 'timeout': timeout})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class Clock:
    def __init__(self, step=0.0):
        self.now, self.step, self.slept = 0.0, step, []

    def __call__(self):
        self.now += self.step
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def client(tmp_path, *, mailto=None, tracker=None, budget=60, clock=None):
    clock = clock or Clock()
    return CrossrefClient(mailto=mailto, tracker=tracker, cache_dir=tmp_path / 'cache',
                          time_budget_seconds=budget, clock=clock, sleep=clock.sleep, version='abc1234')


def found(record=None):
    return 200, {}, {'status': 'ok', 'message': record or message()}


def tracker():
    return APIUsageTracker({}, UsageLimits())


# --- Outcomes ---------------------------------------------------------------

def test_verified_reference_records_fields_and_source(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found()))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'verified'
    assert result['fields_compared'] == ['doi', 'title', 'authors', 'year', 'venue']
    assert result['title_match']['rule'] == 'equal_after_normalisation'
    assert result['year_match'] == {'result': 'match', 'matched_field': 'published-print',
                                    'crossref': 2023, 'openalex': 2023}
    assert result['source'] == 'crossref' and result['source_url'].endswith(LIU)
    assert result['conflicts'] == [] and result['ambiguous'] == []


@pytest.mark.parametrize('changes,field,ours,theirs', [
    ({'title': 'Evaluating factuality in generative search engines'}, 'title',
     'Evaluating Verifiability in Generative Search Engines', 'Evaluating factuality in generative search engines'),
    ({'family': 'Zhang'}, 'authors', 'Nelson F. Liu', 'Zhang'),
    ({'year': 2019}, 'year', 2023, {'published-print': 2019}),
    ({'doi': '10.18653/v1/2023.findings-emnlp.999'}, 'doi', LIU, '10.18653/V1/2023.FINDINGS-EMNLP.999'),
])
def test_conflicts_keep_both_values(tmp_path, monkeypatch, changes, field, ours, theirs):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(**changes))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'conflict_found'
    conflict = next(c for c in result['conflicts'] if c['field'] == field)
    assert (conflict['openalex'], conflict['crossref']) == (ours, theirs)


def test_year_matching_any_crossref_date_names_the_date_used(tmp_path, monkeypatch):
    record = message(year=2022, date_field='published-online')
    record['issued'] = {'date-parts': [[2023]]}
    monkeypatch.setattr(crossref, '_http_get', Script(found(record)))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'verified'
    assert result['year_match']['matched_field'] == 'issued'


def test_year_one_away_is_unresolved_not_a_conflict(tmp_path, monkeypatch):
    # Online-first against issue year: ambiguous, for manual review.
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(year=2024, date_field='issued'))))
    result = check_reference(publication(), client(tmp_path))
    assert (result['outcome'], result['reason'], result['ambiguous_fields']) == (
        'unresolved', 'ambiguous_field', ['year'])
    assert result['ambiguous'][0] == {'field': 'year', 'reason': 'year_differs_by_one', 'openalex': 2023,
                                      'crossref': {'issued': 2024}}
    assert result['conflicts'] == []


@pytest.mark.parametrize('venue', ['Findings of ACL: EMNLP 2023', 'Nature'])
def test_a_different_venue_is_unresolved_never_a_conflict(tmp_path, monkeypatch, venue):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(venue=venue))))
    result = check_reference(publication(), client(tmp_path))
    assert (result['outcome'], result['reason'], result['ambiguous_fields']) == (
        'unresolved', 'ambiguous_field', ['venue'])
    assert result['conflicts'] == []


def test_venue_differing_only_in_case_and_punctuation_matches(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(venue=VENUE.upper().replace(':', ' -')))))
    assert check_reference(publication(), client(tmp_path))['outcome'] == 'verified'


def test_missing_venue_is_recorded_as_not_compared(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(venue=None))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'verified'
    assert result['fields_not_compared'] == {'venue': 'no_crossref_venue'}


@pytest.mark.parametrize('others,count,positions', [((), 1, []), (('Zhang', 'Liang'), 3, []),
                                                    (('Wang',), 2, [2])])
def test_author_list_differing_after_the_first_is_verified_with_a_note(tmp_path, monkeypatch, others, count,
                                                                       positions):
    # The first author's surname decides; a different co-author list is shown
    # as a note and does not make the reference unresolved (ADR-004).
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(others=others))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'verified' and 'reason' not in result
    assert result['ambiguous'] == [] and 'authors' in result['fields_compared']
    note = result['notes'][0]
    assert (note['field'], note['reason']) == ('authors', 'author_list_differs')
    assert note['openalex'] == ['Nelson F. Liu', 'Tianyi Zhang'] and note['crossref'] == ['Liu', *others]
    assert (note['crossref_count'], note['differing_positions']) == (count, positions)


def test_a_different_first_author_is_still_a_conflict(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(family='Zhang'))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'conflict_found' and result['notes'] == []


def test_a_conflict_outranks_an_ambiguous_field(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(family='Zhang', venue='Nature'))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'conflict_found' and 'reason' not in result
    assert [a['field'] for a in result['ambiguous']] == ['venue']


def test_minor_title_difference_is_not_a_conflict(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(found(message(title='Evaluating verifiability in generativ search engines'))))
    result = check_reference(publication(), client(tmp_path))
    assert result['outcome'] == 'verified'
    assert result['title_match']['result'] == 'match_minor_difference'


def test_organisation_author_is_not_checked(tmp_path, monkeypatch):
    record = message()
    record['author'] = [{'name': 'OpenAI', 'sequence': 'first'}]
    monkeypatch.setattr(crossref, '_http_get', Script(found(record)))
    result = check_reference(publication(), client(tmp_path))
    assert result['fields_not_compared'] == {'authors': 'no_crossref_family_name'}
    assert result['outcome'] == 'verified'


@pytest.mark.parametrize('doi,detail', [(None, None), ('', None), ('offline-subq1_a', 'malformed'),
                                        ('https://doi.org/not-a-doi', 'malformed')])
def test_no_doi_is_not_looked_up(tmp_path, monkeypatch, doi, detail):
    script = Script()
    monkeypatch.setattr(crossref, '_http_get', script)
    result = check_reference(publication(doi=doi), client(tmp_path))
    assert (result['outcome'], result['reason'], result.get('detail')) == ('unresolved', 'no_doi', detail)
    assert script.calls == []


def test_unknown_doi_is_not_found(tmp_path, monkeypatch):
    # Mocked as a 404, as a non-Crossref DOI would be (ADR-004).
    script = Script((404, {}, None))
    monkeypatch.setattr(crossref, '_http_get', script)
    result = check_reference(publication(doi=f'https://doi.org/{ZILBERSTEIN}'), client(tmp_path))
    assert (result['outcome'], result['reason']) == ('unresolved', 'not_found')
    assert script.calls[0]['url'] == crossref.WORKS_URL + ZILBERSTEIN
    assert len(script.calls) == 1  # No retry after a 404.


@pytest.mark.parametrize('replies,reason,calls', [
    ([(500, {}, None), (503, {}, None)], 'service_error', 2),
    ([requests.ConnectionError(), requests.ConnectionError()], 'service_error', 2),
    ([requests.Timeout(), requests.Timeout()], 'timeout', 2),
    ([(429, {'Retry-After': '1'}, None), (429, {'Retry-After': '1'}, None)], 'rate_limited', 2),
    ([(400, {}, None)], 'service_error', 1),
])
def test_failures_after_one_retry(tmp_path, monkeypatch, replies, reason, calls):
    script = Script(*replies)
    monkeypatch.setattr(crossref, '_http_get', script)
    result = check_reference(publication(), client(tmp_path))
    assert (result['outcome'], result['reason']) == ('unresolved', reason)
    assert len(script.calls) == calls


@pytest.mark.parametrize('first', [(500, {}, None), requests.Timeout(), requests.ConnectionError()])
def test_one_retry_can_succeed(tmp_path, monkeypatch, first):
    monkeypatch.setattr(crossref, '_http_get', Script(first, found()))
    assert check_reference(publication(), client(tmp_path))['outcome'] == 'verified'


def test_retry_after_is_honoured_once(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script((429, {'Retry-After': '3'}, None), found()))
    clock = Clock()
    assert check_reference(publication(), client(tmp_path, clock=clock))['outcome'] == 'verified'
    assert clock.slept == [3.0]


def test_rate_limit_without_retry_after_waits_the_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script((429, {}, None), found()))
    clock = Clock()
    check_reference(publication(), client(tmp_path, clock=clock))
    assert clock.slept == [crossref.RATE_LIMIT_FALLBACK_WAIT_SECONDS]


def test_retry_after_beyond_the_time_budget_is_rate_limited(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script((429, {'Retry-After': '120'}, None)))
    clock = Clock()
    result = check_reference(publication(), client(tmp_path, clock=clock, budget=60))
    assert result['reason'] == 'rate_limited' and clock.slept == []


def test_time_budget_exhausted_marks_remaining_references(tmp_path, monkeypatch):
    script = Script(found(), found())
    monkeypatch.setattr(crossref, '_http_get', script)
    lookup = client(tmp_path, budget=10, clock=Clock(step=6))
    first = check_reference(publication(pid='W1'), lookup)
    second = check_reference(publication(pid='W2', doi=f'https://doi.org/{ZILBERSTEIN}'), lookup)
    assert first['outcome'] == 'verified'
    assert (second['outcome'], second['reason']) == ('unresolved', 'time_budget_exhausted')
    assert len(script.calls) == 1


def test_timeout_is_five_seconds(tmp_path, monkeypatch):
    script = Script(found())
    monkeypatch.setattr(crossref, '_http_get', script)
    check_reference(publication(), client(tmp_path))
    assert script.calls[0]['timeout'] == crossref.TIMEOUT_SECONDS == 5


# --- Cache, pools and the ledger ---------------------------------------------

def test_one_lookup_per_doi_and_cache_hits(tmp_path, monkeypatch):
    script = Script(found())
    monkeypatch.setattr(crossref, '_http_get', script)
    lookup = client(tmp_path)
    check_reference(publication(pid='W1'), lookup)
    check_reference(publication(pid='W2'), lookup)  # Same DOI: no second request.
    assert len(script.calls) == 1
    again = client(tmp_path)  # A later run reads the cache.
    result = check_reference(publication(), again)
    assert result['cache'] is True and again.cache_hits == 1 and again.requests == 0
    assert len(script.calls) == 1


def test_only_definitive_answers_are_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script((500, {}, None), (500, {}, None), (404, {}, None)))
    check_reference(publication(pid='W1'), client(tmp_path))
    assert not list((tmp_path / 'cache').glob('*.json'))
    check_reference(publication(pid='W1'), client(tmp_path))
    cached = [json.loads(p.read_text()) for p in (tmp_path / 'cache').glob('*.json')]
    assert [(c['doi'], c['result']) for c in cached] == [(LIU, 'not_found')]


def test_public_pool_without_contact_address(tmp_path, monkeypatch):
    script = Script(found())
    monkeypatch.setattr(crossref, '_http_get', script)
    lookup = client(tmp_path)
    result = check_reference(publication(), lookup)
    assert lookup.pool == result['pool'] == 'public'
    assert script.calls[0]['params'] == {}
    assert script.calls[0]['headers']['User-Agent'] == 'ia-research-agent/abc1234'


def test_polite_pool_sends_mailto_and_user_agent(tmp_path, monkeypatch):
    script = Script(found())
    monkeypatch.setattr(crossref, '_http_get', script)
    lookup = client(tmp_path, mailto='you@example.com')
    assert check_reference(publication(), lookup)['pool'] == 'polite'
    assert script.calls[0]['params'] == {'mailto': 'you@example.com'}
    assert script.calls[0]['headers']['User-Agent'] == 'ia-research-agent/abc1234 (mailto:you@example.com)'


def test_every_attempt_is_an_unbudgeted_ledger_record(tmp_path, monkeypatch):
    monkeypatch.setattr(crossref, '_http_get', Script(requests.Timeout(), found()))
    usage = tracker()
    check_reference(publication(), client(tmp_path, tracker=usage))
    records = [r for r in usage.ledger if r['component'] == 'crossref']
    assert [(r['attempt'], r['status'], r['budgeted']) for r in records] == [(1, 'timeout', False), (2, 'ok', False)]
    assert usage.execution['api_calls'] == 0  # Not counted against the run's budget.
    assert usage.execution['usage_summary']['components']['crossref']['calls'] == 2


def test_default_cache_is_redirected_in_tests(tmp_path):
    # conftest.py points the cache at the test's tmp_path, never at the repository.
    assert crossref.CACHE_DIR == tmp_path / 'crossref-cache'
