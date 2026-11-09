"""Structural and human-review evaluation of the active Planner.

--list/--validate are offline. --plans scores supplied raw JSON plans offline.
Without --plans, evaluation calls the active planner once per selected case.
Qualitative scores are left blank for human reviewers; no quality is inferred
from structural validity. Outputs must be new files.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from agent.planner import PlannerRequest, ResearchPlan, _canonicalise_query_ids, _query_key, plan_research

DEFAULT_INPUT = Path(__file__).with_name('planner_scenarios.json')
CRITERIA = {
    'rq_alignment': ('both', 'Does the plan address the original question without adding unsupported assumptions?'),
    'subquestion_coverage': ('initial', 'Do the subquestions cover the important aspects at a useful level of detail?'),
    'subquestion_distinctness': ('initial', 'Are the subquestions complementary rather than redundant?'),
    'query_usefulness': ('both', 'Are queries focused, scholarly and appropriate for the intended subquestions?'),
    'requery_novelty': ('requery', 'Do queries offer meaningful alternatives beyond cosmetic wording changes?'),
}


def load_cases(path):
    data = json.loads(Path(path).read_text())
    cases = data['cases']
    if not isinstance(cases, list) or not cases:
        raise ValueError('A nonempty cases list is required')
    names = set()
    prepared = []
    for case in cases:
        name = case['name']
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError('Cases require unique nonempty names')
        names.add(name)
        request = PlannerRequest.model_validate(case['request'])
        if not request.original_rq.strip():
            raise ValueError(f'{name}: research question is empty')
        if request.mode == 'initial':
            if request.targets or request.existing_subquestions or request.queries_already_run:
                raise ValueError(f'{name}: initial requests cannot include requery context')
        else:
            ids = [sq.id for sq in request.existing_subquestions]
            if not ids or len(ids) != len(set(ids)) or any(not sq.id.strip() or not sq.question.strip() for sq in request.existing_subquestions):
                raise ValueError(f'{name}: existing subquestions must have unique nonempty IDs/text')
            if not request.targets or len(request.targets) != len(set(request.targets)) or set(request.targets) - set(ids):
                raise ValueError(f'{name}: requery targets must be unique existing IDs')
            if any(not q.query.strip() or not q.subquestion_ids or set(q.subquestion_ids) - set(ids)
                   or len(q.subquestion_ids) != len(set(q.subquestion_ids)) for q in request.queries_already_run):
                raise ValueError(f'{name}: invalid search history')
        prepared.append((case, request))
    return prepared


def structural_checks(request, plan):
    ids = [sq.id for sq in plan.subquestions]
    targets = set(ids if request.mode == 'initial' else request.targets)
    counts = Counter(sid for query in plan.search_queries for sid in query.subquestion_ids)
    keys = [_query_key(query.query) for query in plan.search_queries]
    prior = {_query_key(query.query) for query in request.queries_already_run}
    return {
        'schema_valid': True,
        'original_question_preserved': plan.research_question == request.original_rq,
        'subquestions_unique_and_nonempty': len(ids) == len(set(ids)) and bool(ids)
            and all(sq.id.strip() and sq.question.strip() for sq in plan.subquestions),
        'initial_subquestion_count': 3 <= len(ids) <= 4 if request.mode == 'initial' else None,
        'existing_subquestions_preserved': plan.subquestions == request.existing_subquestions if request.mode == 'requery' else None,
        'queries_nonempty_and_distinct': bool(keys) and all(keys) and len(keys) == len(set(keys)),
        'queries_not_previously_executed': not bool(set(keys) & prior) if request.mode == 'requery' else None,
        'query_ids_unique_and_nonempty': all(query.subquestion_ids and len(query.subquestion_ids) == len(set(query.subquestion_ids))
                                              for query in plan.search_queries),
        'only_allowed_target_ids': not bool(set(counts) - targets),
        'exactly_one_mapping_per_target': bool(targets) and all(counts[sid] == 1 for sid in targets),
    }


def review_template(mode):
    return {
        'reviewer': '', 'review_date': '',
        'criteria': {name: {'score': None, 'rationale': '', 'guidance': guidance}
                     for name, (scope, guidance) in CRITERIA.items() if scope in ('both', mode)},
        'scale': '1=poor; 2=weak; 3=adequate; 4=good; 5=strong. Unreviewed scores remain null.',
    }


def evaluate_plan(request, raw):
    try:
        parsed = ResearchPlan.model_validate(raw)
    except ValidationError:
        return {'status': 'invalid_schema', 'raw_plan': raw, 'checks': {'schema_valid': False},
                'raw_checks': {'schema_valid': False}, 'id_normalisation_applied': False}
    normalised = _canonicalise_query_ids(parsed)
    checks = structural_checks(request, normalised)
    return {
        'status': 'accepted' if all(value for value in checks.values() if value is not None) else 'invalid_structure',
        'raw_plan': raw, 'plan': normalised.model_dump(),
        'raw_checks': structural_checks(request, parsed), 'checks': checks,
        'metrics': plan_metrics(request, normalised),
        'id_normalisation_applied': normalised != parsed,
    }


def plan_metrics(request, plan):
    targets = set(sq.id for sq in plan.subquestions) if request.mode == 'initial' else set(request.targets)
    covered = {sid for query in plan.search_queries for sid in query.subquestion_ids} & targets
    keys = [_query_key(query.query) for query in plan.search_queries]
    previous = {_query_key(query.query) for query in request.queries_already_run}
    return {
        'query_count': len(keys), 'duplicate_query_count': len(keys) - len(set(keys)),
        'repeated_previous_query_count': sum(key in previous for key in keys),
        'target_count': len(targets), 'targets_covered': len(covered),
        'target_coverage': len(covered) / len(targets) if targets else None,
    }


def summarise(outcomes):
    counts = Counter(row['status'] for row in outcomes)
    checks = {}
    for name in sorted({name for row in outcomes for name in row['checks']}):
        values = [row['checks'][name] for row in outcomes if row['checks'].get(name) is not None]
        checks[name] = {'passed': sum(bool(value) for value in values), 'evaluated': len(values),
                        'pass_rate': sum(bool(value) for value in values) / len(values) if values else None}
    metrics = [row['metrics'] for row in outcomes if 'metrics' in row]
    query_count = sum(item['query_count'] for item in metrics)
    duplicate_count = sum(item['duplicate_query_count'] for item in metrics)
    accepted = counts['accepted']
    return {
        'attempted_cases': len(outcomes), 'accepted_cases': accepted,
        'acceptance_rate': accepted / len(outcomes) if outcomes else None,
        'status_counts': dict(counts), 'checks': checks,
        'duplicate_query_rate': duplicate_count / query_count if query_count else None,
        'queries_in_duplicate_rate': query_count,
        'interpretation': 'Structural acceptance is not planning quality. Per-check rates cover only available checks; inspect schema rejections and service errors separately. Human scores remain unassigned.',
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--case', nargs='+', help='Case names')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--validate', action='store_true')
    parser.add_argument('--plans', type=Path, help='Offline JSON object mapping case names to raw ResearchPlan objects')
    parser.add_argument('--output', type=Path, help='New JSON file for results and blank human review fields')
    args = parser.parse_args(argv)
    prepared = load_cases(args.input)
    if args.case:
        known = {case['name'] for case, _ in prepared}
        if set(args.case) - known:
            parser.error(f'Unknown cases: {sorted(set(args.case) - known)}')
        prepared = [(case, request) for case, request in prepared if case['name'] in args.case]
    raw_plans = None
    if args.plans:
        raw_plans = json.loads(args.plans.read_text())
        if not isinstance(raw_plans, dict) or {case['name'] for case, _ in prepared} - raw_plans.keys():
            parser.error('--plans must map every selected case name to a raw plan')
    if args.list or args.validate:
        for case, request in prepared:
            print(f"{case['name']}: {request.mode}; targets={request.targets}; {request.original_rq}")
        return 0
    if args.output is None:
        parser.error('--output is required')
    if args.output.exists() or args.output.resolve() in {args.input.resolve(), args.plans.resolve() if args.plans else args.input.resolve()}:
        parser.error('Output must be a new file, different from scenario and plan inputs')
    print('Offline saved-plan evaluation' if args.plans else f'Live planner evaluation: {len(prepared)} calls; no retrieval or other judges are run.')
    outcomes = []
    for case, request in prepared:
        if raw_plans is not None:
            outcome = evaluate_plan(request, raw_plans[case['name']])
            source = 'saved_raw_plan'
        else:
            source = 'active_planner_return'
            try:
                # The active planner validates/normalises before returning. Rejected
                # response bodies are unavailable here; never fabricate a raw plan.
                plan = plan_research(request)
                outcome = evaluate_plan(request, plan.model_dump())
                outcome['raw_plan'] = None
                outcome['raw_checks'] = None
                outcome['id_normalisation_applied'] = None
            except (ValueError, ValidationError) as error:
                outcome = {'status': 'validation_rejection', 'checks': {}, 'error_type': type(error).__name__}
            except Exception as error:
                outcome = {'status': 'service_error', 'checks': {}, 'error_type': type(error).__name__}
        outcome.update(case=case['name'], mode=request.mode, source=source, request=request.model_dump(),
                       review_focus=case.get('review_focus', []), human_review=review_template(request.mode))
        outcomes.append(outcome)
        payload = {'summary': summarise(outcomes), 'outcomes': outcomes}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"{case['name']}: {outcome['status']}")
        if outcome['status'] == 'service_error':
            # Do not keep making paid requests after an authentication/network failure.
            break
    return int(any(row['status'] != 'accepted' for row in outcomes))


if __name__ == '__main__':
    raise SystemExit(main())
