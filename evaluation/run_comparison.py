"""Run both complete workflows with matching inputs; live runs incur API usage.

Run from the repository root: python -m evaluation.run_comparison --help
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from agent import api_usage
from agent.api_usage import DEFAULT_LIMITS, FINAL_CALL_MAX_OUTPUT_TOKENS, FINAL_EVIDENCE_CAP

# Estimator settings recorded with each comparison, so results can be traced (ADR-002).
RESERVE_SETTINGS = {name.lower(): getattr(api_usage, name) for name in (
    'PLANNER_OUTPUT_ALLOWANCE', 'SCREENING_OUTPUT_ALLOWANCE', 'FRAMING_MARGIN_BYTES',
    'ESTIMATE_SAFETY_FACTOR', 'DEFAULT_ASSESSMENT_PUBLICATION_BYTES', 'DEFAULT_SCREENING_PUBLICATION_BYTES')}
from agent.baseline import BaselineConfig, implementation_version, run_baseline
from agent.fixed_search import prepare_queries
from agent.input_parser import ResearchInput
from agent.baseline_report import save_adaptive_human_review
from agent.progress import Progress

SYSTEMS = ('adaptive', 'baseline')


def run_adaptive(arguments):
    # Defer imports that construct judge SDK clients until a run is requested.
    from agent.main import main

    return main(arguments)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--question', required=True)
    parser.add_argument('--output-dir', type=Path, required=True,
                        help='New comparison directory; existing directories are never reused.')
    parser.add_argument('--min-citations', type=int, default=0)
    parser.add_argument('--year-from', type=int)
    parser.add_argument('--year-to', type=int)
    # Defaults come from the single source in agent/api_usage.py (R-009); the
    # manifest still records every limit explicitly.
    parser.add_argument('--max-api-calls', type=int, default=DEFAULT_LIMITS.max_api_calls, help='Allowance per workflow.')
    parser.add_argument('--max-tokens', type=int, default=DEFAULT_LIMITS.max_tokens, help='Allowance per workflow.')
    parser.add_argument('--max-results-per-query', type=int, default=DEFAULT_LIMITS.max_results_per_query)
    # The baseline's one query may fetch more results than an adaptive query,
    # up to the shared evidence cap (ADR-003); the default keeps them equal.
    parser.add_argument('--baseline-max-results-per-query', type=int,
                        help='Baseline only; default: --max-results-per-query.')
    parser.add_argument('--max-iterations', type=int, default=DEFAULT_LIMITS.max_iterations, help='Adaptive only.')
    parser.add_argument('--query', action='append', help='Repeat for predefined baseline queries.')
    parser.add_argument('--max-queries', type=int, default=4, help='Baseline only.')
    parser.add_argument('--max-selected', type=int, default=FINAL_EVIDENCE_CAP, help='Baseline only.')
    # One output cap for both workflows' final call (ADR-002), recorded in the manifest.
    parser.add_argument('--max-output-tokens', type=int, default=FINAL_CALL_MAX_OUTPUT_TOKENS,
                        help='Final-call output cap for both workflows.')
    parser.add_argument('--systems', choices=('both', *SYSTEMS), default='both',
                        help='Run one workflow only, e.g. to repeat a run that produced no output.')
    parser.add_argument('--quiet', action='store_true',
                        help='Do not print the progress lines; each run still writes run_log.txt.')
    return parser


def _write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def _verification_summary(verification):
    """What comparison.json keeps per workflow; the metrics come from verification.json (ADR-004)."""
    if not verification:
        return None
    return {key: verification.get(key) for key in
            ('verification_status', 'integrity_passed', 'mechanical_checks_passed', 'metrics')}


def _sufficiency_summary(verification):
    """The level each workflow reported, with its format and source, as the verifier read it (ADR-006)."""
    return (verification or {}).get('evidence_sufficiency')


def _report_files(record, files):
    if files.get('report_html'):
        record.update(report_path=files['report_md'], report_html_path=files['report_html'],
                      report_html_uri=files['report_html_uri'], verification_path=files['verification_json'])


def _adaptive_outputs(directory):
    # A completed run has its own folder (ADR-004); a failed run leaves a snapshot.
    paths = sorted(directory.glob('run_*/research_state.json')) or sorted(directory.glob('*research_state_*.json'))
    if not paths:
        return {}
    state_path = paths[-1]
    payload = json.loads(state_path.read_text(encoding='utf-8'))
    state = payload.get('state', payload)
    result = {'status': state.get('execution', {}).get('status', 'unknown'),
              'execution': state.get('execution', {}), 'state_path': str(state_path),
              # Per-component usage from the shared ledger, so both workflows compare like for like (R-012).
              'usage_summary': state.get('execution', {}).get('usage_summary', {})}
    if payload.get('failure'):
        result['failure'] = payload['failure']
    if state.get('verification_results'):
        result['verification'] = _verification_summary(state['verification_results'])
        result['evidence_sufficiency'] = _sufficiency_summary(state['verification_results'])
    if state.get('report_files'):
        _report_files(result, state['report_files'])
        result['human_review_path'] = state.get('human_review_path')
        return result
    if state.get('draft_report'):
        report_path = directory / 'report.txt'
        report_path.write_text(state['draft_report'], encoding='utf-8')
        result['report_path'] = str(report_path)
    review_path = directory / 'human_review.csv'
    if not review_path.exists():
        save_adaptive_human_review(state, review_path)
    result['human_review_path'] = str(review_path)
    return result


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        request = ResearchInput(research_question=args.question.strip(),
                                min_citations=args.min_citations,
                                year_from=args.year_from, year_to=args.year_to)
        config = BaselineConfig(
            **request.model_dump(exclude={'research_question'}),
            max_api_calls=args.max_api_calls, max_tokens=args.max_tokens,
            max_results_per_query=(args.baseline_max_results_per_query
                                   if args.baseline_max_results_per_query is not None
                                   else args.max_results_per_query),
            max_queries=args.max_queries, max_selected=args.max_selected,
            max_output_tokens=args.max_output_tokens)
        queries = prepare_queries(request.research_question, args.query, config.max_queries)
        if args.max_iterations < 1:
            raise ValueError('--max-iterations must be at least 1')
    except ValueError as error:
        parser.error(str(error))

    destination = args.output_dir.resolve()
    try:
        destination.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error('Output directory already exists; choose a new comparison directory.')
    manifest_path = destination / 'comparison.json'
    adaptive_dir, baseline_dir = destination / 'adaptive', destination / 'baseline'
    shared = {**request.model_dump(), 'max_api_calls': args.max_api_calls,
              'max_tokens': args.max_tokens, 'max_results_per_query': args.max_results_per_query,
              'max_output_tokens': args.max_output_tokens}
    manifest = {
        'schema_version': 1, 'started_at': datetime.now(timezone.utc).isoformat(),
        'implementation_version': implementation_version(), 'shared_inputs': shared,
        'adaptive_settings': {'max_iterations': args.max_iterations, 'structured_input': True,
                              'assessment_reserve': RESERVE_SETTINGS},
        'baseline_settings': {**config.model_dump(), 'queries': queries},
        'comparison_scope': 'Complete workflows; evidence selection and synthesis differ.',
        'systems_run': list(SYSTEMS) if args.systems == 'both' else [args.systems],
        'runs': {system: {'status': 'pending'} if args.systems in ('both', system)
                 else {'status': 'not_requested'} for system in SYSTEMS},
    }
    _write_json(manifest_path, manifest)
    adaptive_args = ['--structured-input', '--question', request.research_question,
                     '--reports-dir', str(adaptive_dir), '--max-iterations', str(args.max_iterations)]
    for name in ('min_citations', 'year_from', 'year_to', 'max_api_calls',
                 'max_tokens', 'max_results_per_query', 'max_output_tokens'):
        if shared[name] is not None:
            adaptive_args.extend(['--' + name.replace('_', '-'), str(shared[name])])
    if args.quiet:
        adaptive_args.append('--quiet')

    interrupted = False
    try:
        for system in manifest['systems_run']:
            record = manifest['runs'][system]
            record.update(status='running', output_dir=str(destination / system))
            _write_json(manifest_path, manifest)
            try:
                if system == 'adaptive':
                    record['exit_code'] = run_adaptive(adaptive_args)
                    record.update(_adaptive_outputs(adaptive_dir))
                    if record['status'] == 'running':
                        raise ValueError('Adaptive run produced no saved state')
                else:
                    state = run_baseline(request.research_question, baseline_dir,
                                         queries=queries, config=config, progress=Progress(quiet=args.quiet))
                    record.update(status=state['execution']['status'], execution=state['execution'],
                                  usage_summary=state['execution'].get('usage_summary', {}),
                                  state_path=str(baseline_dir / 'state.json'),
                                  report_path=str(baseline_dir / 'report.md'),
                                  verification=_verification_summary(state.get('verification')),
                                  evidence_sufficiency=_sufficiency_summary(state.get('verification')))
                    _report_files(record, state.get('report_files') or {})
                    # Integrity only decides the exit code (ADR-004).
                    record['exit_code'] = 0 if (
                        record['status'] in ('completed', 'no_evidence')
                        and state['verification']['mechanical_checks_passed']) else 1
                    if state.get('failure'):
                        record['failure'] = state['failure']
            except Exception as error:
                if system == 'adaptive':
                    try:
                        record.update(_adaptive_outputs(adaptive_dir))
                    except Exception as snapshot_error:
                        record['snapshot_error_type'] = type(snapshot_error).__name__
                record.update(status='failed', exit_code=1,
                              error_type=type(error).__name__)
            except KeyboardInterrupt:
                record.update(status='interrupted', exit_code=130)
                interrupted = True
                if system == 'adaptive':
                    manifest['runs']['baseline'] = {
                        'status': 'skipped', 'reason': 'Comparison interrupted during adaptive run'}
                break
            finally:
                _write_json(manifest_path, manifest)
    finally:
        manifest['finished_at'] = datetime.now(timezone.utc).isoformat()
        _write_json(manifest_path, manifest)
    print(f'Comparison manifest: {manifest_path}')
    for system, record in manifest['runs'].items():
        print(f"{system}: {record['status']}")
        if record.get('report_html_uri'):
            print(f"{system} report: {record['report_html_uri']}")
    if interrupted:
        return 130
    return 1 if any(record.get('exit_code') or record['status'] == 'failed'
                    for record in manifest['runs'].values() if record['status'] != 'not_requested') else 0


if __name__ == '__main__':
    raise SystemExit(main())
