"""Evaluate the current post-loop Assessment Judge using explicit JSON scenarios.

--list and --validate are offline. Actual evaluation makes one OpenAI call per case.
Expected sufficiency labels are synthetic hypotheses, not validated ground truth.
Scenario files must be assessment format 3, with expected_evidence_sufficiency
levels; older files with a boolean hypothesis are refused, not converted (ADR-006).
"""
import argparse
import json
from pathlib import Path

from agent.assessment_judge import ASSESSMENT_FORMAT_VERSION, evaluate_assessment
from agent.baseline_report import synthesis_response_format
from agent.sufficiency import LEVELS
from evaluation.evaluate_assessment import prepare_scenario

DEFAULT_INPUT = Path(__file__).with_name('evidence_scenarios_v2.json')


class ScenarioFormatError(ValueError):
    """A scenario file in a format this evaluation does not read."""


def load_cases(path):
    data = json.loads(Path(path).read_text())
    if data.get('assessment_format_version') != ASSESSMENT_FORMAT_VERSION:
        raise ScenarioFormatError(
            f"{path} is assessment format {data.get('assessment_format_version', 1)}, with a yes/no sufficiency "
            f"hypothesis; this evaluation needs format {ASSESSMENT_FORMAT_VERSION}, with expected_evidence_sufficiency "
            f"as one of {', '.join(LEVELS)}. Old scenario files are not converted.")
    cases = data['cases']
    names = [case['name'] for case in cases]
    if not cases or len(names) != len(set(names)):
        raise ValueError('Scenarios need unique names')
    prepared = []
    for case in cases:
        inputs = prepare_scenario(
            case['research_question'], [(sq['id'], sq['question']) for sq in case['subquestions']],
            case['publications'], case['publication_mappings'], case['name'],
        )
        if case.get('expected_evidence_sufficiency') not in LEVELS:
            raise ValueError(f"Case {case['name']} needs expected_evidence_sufficiency, one of {', '.join(LEVELS)}")
        prepared.append((case, inputs))
    return prepared


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_INPUT)
    parser.add_argument('--output', type=Path, help='New JSON results file (required for paid evaluation)')
    parser.add_argument('--case', nargs='+', help='Scenario names')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--validate', action='store_true')
    args = parser.parse_args(argv)
    try:
        prepared = load_cases(args.input)
    except ScenarioFormatError as error:
        parser.error(str(error))
    if args.case:
        known = {case['name'] for case, _ in prepared}
        if set(args.case) - known:
            parser.error(f'Unknown cases: {sorted(set(args.case) - known)}')
        prepared = [(case, inputs) for case, inputs in prepared if case['name'] in args.case]
    if args.list or args.validate:
        for case, inputs in prepared:
            print(f"{case['name']}: coverage={inputs['coverage_counts']}; hypothesis={case['expected_evidence_sufficiency']}")
        return 0
    if args.output is None:
        parser.error('--output is required; choose a new file to preserve prior results')
    if args.output.resolve() == args.input.resolve() or args.output.exists():
        parser.error('Output must be a new file, different from input')
    outcomes = []
    for case, inputs in prepared:
        result = (evaluate_assessment(**inputs, execution_status=case.get('execution_status', 'evaluation_scenario'))
                  if inputs['publications'] else None)
        if result is None and inputs['publications']:
            raise ValueError('Assessment returned no result for nonempty evidence')
        if result is not None:
            result = synthesis_response_format(inputs['publications']).model_validate(result.model_dump())
        # No evidence: insufficient by rule, as in the controller.
        level = result.evidence_sufficiency if result is not None else 'insufficient'
        outcomes.append({
            'case': case['name'], 'coverage_counts': inputs['coverage_counts'],
            'assessment_format_version': ASSESSMENT_FORMAT_VERSION,
            'assessment_status': 'completed' if result is not None else 'no_evidence',
            'evidence_sufficiency': level,
            'expected_evidence_sufficiency': case['expected_evidence_sufficiency'],
            'sufficiency_matches_hypothesis': level == case['expected_evidence_sufficiency'],
            'assessment': result.model_dump() if result is not None else None,
        })
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(outcomes, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"{case['name']}: evidence_sufficiency={level}")
    print('Hypothesis agreement is not independently validated accuracy. Review synthesis and attribution manually.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
