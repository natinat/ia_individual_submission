"""Offline budget simulation behind the 100,000-token default (ADR-002, R-009).

Run from the repository root (no API calls; reads evaluation/data/*.csv):
    .venv/bin/python -m evaluation.simulate_budget

What it does
------------
It replays the adaptive search loop's budget arithmetic: initial planning, one
retrieval per planned query, screening in batches of 4, requery planning and
the final assessment. Before each query and each requery it applies the
ADR-002 reserve check with calibrated estimates (request bytes x observed ratio
x safety factor, plus the full output allowance). It reports how many
iterations and queries a budget allows and how far the estimates sit above the
simulated actual usage.

Request sizes are measured, not assumed: the planner and screening requests
come from the agent's own request builders, the prompts and schemas are the
real ones, and publication sizes come from the real OpenAlex titles and
abstracts in evaluation/data (truncated to 300 words, as the agent does).

Assumptions (stated so they can be checked against live runs)
-------------------------------------------------------------
- Actual output tokens per call: initial plan 400, requery plan 250,
  screening 180 per publication, assessment 1,200.
- 70% of retrieved publications are screened as relevant; 10% are duplicates.
- In the default scenario one under-covered subquestion is requeried in each
  later iteration (one query per requery). The heavy scenario requeries all
  three subquestions every iteration with no iteration cap.
- Actual input tokens = request bytes x r, where r is the tokens-per-byte
  ratio. r = 0.19 is fitted to the design report's Appendix G (about 18,600
  actual tokens for 2 iterations): the script searches r in 0.080-0.400 for
  the value whose simulated 2-iteration total is closest to 18,600. Ratios of
  0.25, 0.30 and 0.40 test sensitivity.
- Estimator settings mirror ADR-002: framing margin 1,024 bytes, safety factor
  1.5, output allowances planner 1,500, screening 2,000 per batch,
  assessment from FINAL_CALL_MAX_OUTPUT_TOKENS (6,000 since ADR-005).
"""
import csv
import json
import math
import statistics
from pathlib import Path

from agent.api_usage import FINAL_CALL_MAX_OUTPUT_TOKENS
from agent.planner import PlannerRequest, build_planner_request
from agent.screening_judge import build_screening_request
from agent.assessment_judge import ADAPTIVE_ASSESSMENT_INSTRUCTIONS
from agent.baseline_report import synthesis_response_format

ROOT = Path(__file__).resolve().parents[1]
APPENDIX_G_TOKENS, APPENDIX_G_ITERATIONS = 18_600, 2
MARGIN, SAFETY = 1024, 1.5
OUTPUT_ALLOWANCE = {'plan': 1500, 'screen': 2000, 'assess': FINAL_CALL_MAX_OUTPUT_TOKENS}
REAL_OUTPUT = {'plan': 400, 'requery': 250, 'screen_per_publication': 180, 'assess': 1200}
RELEVANT_SHARE, UNIQUE_SHARE, PER_QUERY = 0.7, 0.9, 3
RQ = 'How do research agents support academic literature screening and exploration?'
SUBQUESTIONS = [{'id': f'subq{i}', 'question': f'Which evidence addresses aspect {i} of agent-supported literature screening?'}
                for i in range(1, 4)]


def size(messages, text_format):
    return len(json.dumps(messages, ensure_ascii=False).encode()) + len(
        json.dumps(text_format.model_json_schema(), ensure_ascii=False).encode())


def load_publications():
    publications = []
    for path in sorted((ROOT / 'evaluation' / 'data').glob('*.csv')):
        with path.open(newline='', encoding='utf-8') as file:
            for row in csv.DictReader(file):
                if row.get('title') and row.get('abstract'):
                    publications.append({'title': row['title'], 'abstract': ' '.join(row['abstract'].split()[:300])})
    return publications


class Sizes:
    """Measured request sizes for a typical (median-size) publication."""

    def __init__(self, publications):
        self.median_pub = sorted(publications, key=lambda p: len(json.dumps(p).encode()))[len(publications) // 2]
        self.initial_plan = size(*build_planner_request(PlannerRequest(original_rq=RQ, mode='initial')))
        # A requery carries the plan, history and diagnostics: about 1,500 bytes more.
        self.requery_plan = self.initial_plan + 1500

    def pubs(self, n):
        return [{'publication_id': f'https://openalex.org/W{4000000000 + i}', **self.median_pub,
                 'retrieved_for_subquestion_ids': ['subq1']} for i in range(n)]

    def screen(self, n):
        return size(*build_screening_request(RQ, SUBQUESTIONS, self.pubs(n)))

    def assess(self, n):
        # Mirrors the assessment context in agent/assessment_judge.py.
        publications = [{**p, 'key_findings': ['f' * 180] * 2, 'gaps_by_subquestion': {'subq1': ['g' * 150]},
                         'relevance_score': 4} for p in self.pubs(n)]
        context = {'research_question': RQ, 'subquestions': SUBQUESTIONS,
                   'coverage_counts': {sq['id']: 2 for sq in SUBQUESTIONS},
                   'execution_status': 'stopped_for_assessment_reserve', 'publications': publications}
        messages = [{'role': 'system', 'content': ADAPTIVE_ASSESSMENT_INSTRUCTIONS},
                    {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)}]
        return size(messages, synthesis_response_format(publications))


def simulate(sizes, r, *, max_tokens=100_000, max_calls=40, iterations=3, heavy=False):
    """Return what a run would do under the ADR-002 reserve, for actual ratio r."""
    estimate = lambda request, output: math.ceil((request + MARGIN) * r * SAFETY) + output
    screen_cost = lambda n: sum(estimate(sizes.screen(min(4, n - s)), OUTPUT_ALLOWANCE['screen'])
                                for s in range(0, n, 4))
    used = sizes.initial_plan * r + REAL_OUTPUT['plan']
    calls, relevant, queries, completed, stop = 1, 0, 0, 0, None
    for iteration in range(1, (iterations if not heavy else 99) + 1):
        planned = 3 if iteration == 1 or heavy else 1
        if iteration > 1:
            need = (estimate(sizes.requery_plan, OUTPUT_ALLOWANCE['plan']) + screen_cost(PER_QUERY)
                    + estimate(sizes.assess(relevant + PER_QUERY), OUTPUT_ALLOWANCE['assess']))
            if used + need > max_tokens or calls + 4 > max_calls:
                stop = f'reserve stopped before the requery of iteration {iteration}'
                break
            used += sizes.requery_plan * r + REAL_OUTPUT['requery']
            calls += 1
        unscreened = 0
        for number in range(planned):
            n = unscreened + PER_QUERY
            need = screen_cost(n) + estimate(sizes.assess(relevant + n), OUTPUT_ALLOWANCE['assess'])
            if used + need > max_tokens or calls + 1 + math.ceil(n / 4) + 1 > max_calls:
                stop = f'reserve stopped before query {number + 1} of iteration {iteration}'
                break
            unscreened += round(PER_QUERY * UNIQUE_SHARE)
            queries += 1
            calls += 1
        for start in range(0, unscreened, 4):
            k = min(4, unscreened - start)
            used += sizes.screen(k) * r + REAL_OUTPUT['screen_per_publication'] * k
            calls += 1
        relevant += round(unscreened * RELEVANT_SHARE)
        completed = iteration
        if stop:
            break
    assessment_estimate = estimate(sizes.assess(relevant), OUTPUT_ALLOWANCE['assess'])
    assessment_actual = sizes.assess(relevant) * r + REAL_OUTPUT['assess']
    return {'r': round(r, 3), 'iterations_completed': completed, 'queries': queries,
            'relevant_publications': relevant, 'api_calls': calls + 1,
            'actual_tokens_before_assessment': round(used),
            'assessment_estimate': assessment_estimate, 'assessment_actual': round(assessment_actual),
            'actual_total_tokens': round(used + assessment_actual), 'stopped_by': stop or 'iteration cap'}


def main():
    publications = load_publications()
    sizes = Sizes(publications)
    byte_sizes = sorted(len(json.dumps(p, ensure_ascii=False).encode()) for p in publications)
    print(f'Real publications: {len(publications)}; title+abstract bytes median '
          f'{statistics.median(byte_sizes):.0f}, max {byte_sizes[-1]}')
    print(f'Measured requests (bytes): initial plan {sizes.initial_plan}, screening batch of 4 '
          f'{sizes.screen(4)}, assessment with 3 / 10 publications {sizes.assess(3)} / {sizes.assess(10)}')
    fitted = min((abs(simulate(sizes, r / 1000, iterations=APPENDIX_G_ITERATIONS)['actual_total_tokens']
                      - APPENDIX_G_TOKENS), r / 1000) for r in range(80, 401))[1]
    print(f'Ratio fitted to Appendix G ({APPENDIX_G_TOKENS} tokens, {APPENDIX_G_ITERATIONS} iterations): r = {fitted:.3f}')
    startup = (sizes.initial_plan + MARGIN + OUTPUT_ALLOWANCE['plan'] + sizes.screen(PER_QUERY) + MARGIN
               + OUTPUT_ALLOWANCE['screen'] + sizes.assess(PER_QUERY) + MARGIN + OUTPUT_ALLOWANCE['assess'])
    print(f'Start-up check (raw bytes, before any call): {startup} of 100,000 tokens')
    for label, heavy in (('Default scenario (3 iterations, 40 calls, 100,000 tokens)', False),
                         ('Heavy scenario (all subquestions requeried, no iteration cap)', True)):
        print(f'\n{label}:')
        for r in (fitted, 0.25, 0.30, 0.40):
            print(json.dumps(simulate(sizes, r, heavy=heavy)))


if __name__ == '__main__':
    main()
