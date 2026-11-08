"""Evaluate screening_judge.py against a labelled Excel workbook.

Run:
    python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx --limit 4
    python -m evaluation.evaluate_screening_sample --input evaluation/data/screening_judge_deduplicated_76.xlsx

Requires: pip install openpyxl openai pydantic python-dotenv
The judge must use the 1–4 relevance rubric (not the older 1–5 rubric).
"""
import argparse
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook
from agent.screening_judge import evaluate_screening_batch


def headers(ws):
    return {cell.value: cell.column for cell in ws[1] if cell.value}


def value(ws, row, col, columns):
    return ws.cell(row, columns[col]).value


def put(ws, row, col, columns, data):
    ws.cell(row, columns[col]).value = data


def binary_metrics(pairs):
    tp = sum(p == 1 and h == 1 for p, h in pairs)
    fp = sum(p == 1 and h == 0 for p, h in pairs)
    fn = sum(p == 0 and h == 1 for p, h in pairs)
    tn = sum(p == 0 and h == 0 for p, h in pairs)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {'n': len(pairs), 'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'precision': precision, 'recall': recall, 'f1': f1}


def parse_score(v):
    if v is None or str(v).strip() == '':
        return None
    score = int(v)
    if score not in (1, 2, 3, 4):
        raise ValueError(f'Human relevance score must be 1–4, got {v!r}')
    return score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, help='Deduplicated .xlsx workbook')
    parser.add_argument('--output', help='New results workbook (default: <input>_results.xlsx)')
    parser.add_argument('--batch-size', type=int, default=4)
    parser.add_argument('--limit', type=int, help='Run only first N unscored publications (smoke test)')
    args = parser.parse_args()
    if args.batch_size < 1 or args.limit is not None and args.limit < 1:
        parser.error('--batch-size and --limit must be positive')

    source = Path(args.input)
    destination = Path(args.output) if args.output else source.with_name(source.stem + '_results.xlsx')
    if source.resolve() == destination.resolve():
        parser.error('Output must differ from input; original workbook must be preserved')
    # Resume from an existing results file, if present.
    wb = load_workbook(destination if destination.exists() else source)
    ws = wb['Screening annotations']
    maps = wb['Mapping pairs']
    cols, mcols = headers(ws), headers(maps)
    needed = ['research_question', 'publication_id', 'title', 'abstract',
              'judge_relevance_1_4', 'judge_relevant_3plus',
              'judge_mapped_SQ_IDs', 'judge_key_findings', 'judge_limitations',
              'human_relevance_1_4']
    missing = [c for c in needed if c not in cols]
    if missing:
        raise ValueError(f'Missing Screening annotations columns: {missing}')
    for c in ['publication_id', 'subquestion_id', 'subquestion_text',
              'judge_mapped_0_1', 'human_mapped_0_1']:
        if c not in mcols:
            raise ValueError(f'Missing Mapping pairs column: {c}')

    sq_text = {}
    mapping_rows = {}
    for row in range(2, maps.max_row + 1):
        pid = value(maps, row, 'publication_id', mcols)
        sid = value(maps, row, 'subquestion_id', mcols)
        question = value(maps, row, 'subquestion_text', mcols)
        if not pid or not sid:
            continue
        if sid in sq_text and sq_text[sid] != question:
            raise ValueError(f'Conflicting subquestion text for {sid}')
        sq_text[sid] = question
        mapping_rows[(str(pid), str(sid))] = row
    subquestions = [{'id': sid, 'question': text} for sid, text in sorted(sq_text.items())]
    if not subquestions:
        raise ValueError('No subquestions found in Mapping pairs')

    publication_rows = {}
    questions = set()
    pending = []
    for row in range(2, ws.max_row + 1):
        pid = value(ws, row, 'publication_id', cols)
        if not pid:
            continue
        pid = str(pid)
        if pid in publication_rows:
            raise ValueError(f'Duplicate publication ID: {pid}')
        publication_rows[pid] = row
        rq = value(ws, row, 'research_question', cols)
        questions.add(str(rq).strip())
        score = value(ws, row, 'judge_relevance_1_4', cols)
        if score is not None and str(score).strip() != '':
            continue  # Existing results are retained for resumable runs.
        pending.append({'publication_id': pid,
                        'title': str(value(ws, row, 'title', cols) or ''),
                        'abstract': str(value(ws, row, 'abstract', cols) or '')})
    if len(questions) != 1:
        raise ValueError(f'Expected one research question, found: {questions}')
    research_question = next(iter(questions))
    if args.limit:
        pending = pending[:args.limit]
    print(f'Unique publications: {len(publication_rows)}; to screen now: {len(pending)}')
    print(f'Expected judge calls: {(len(pending) + args.batch_size - 1) // args.batch_size}')
    print(f'Subquestions: {len(subquestions)}; output: {destination}')

    # Only the explicit input fields above are passed to the judge.
    # Human labels and provisional AI annotations NEVER enter this call.
    for start in range(0, len(pending), args.batch_size):
        batch = pending[start:start + args.batch_size]
        result = evaluate_screening_batch(research_question, subquestions, batch)
        for item in result.results:
            score = int(item.relevance_score)
            if score not in (1, 2, 3, 4):
                raise ValueError('The imported screening_judge.py returned a 1–5 score. '
                                 'Use the CURRENT 1–4 version before evaluating.')
            row = publication_rows[item.publication_id]
            put(ws, row, 'judge_relevance_1_4', cols, score)
            put(ws, row, 'judge_relevant_3plus', cols, int(score >= 3))
            selected = set(item.mapped_subquestion_ids)
            put(ws, row, 'judge_mapped_SQ_IDs', cols, ', '.join(sorted(selected)))
            put(ws, row, 'judge_key_findings', cols, '\n'.join(item.key_findings))
            put(ws, row, 'judge_limitations', cols, '\n'.join(item.limitations))
            for sid in sq_text:
                key = (item.publication_id, sid)
                if key not in mapping_rows:
                    raise ValueError(f'Missing Mapping pairs row for {key}')
                put(maps, mapping_rows[key], 'judge_mapped_0_1', mcols,
                    int(sid in selected))
        wb.save(destination)  # Checkpoint after each batch; safe to resume.
        print(f'Completed {min(start + len(batch), len(pending))}/{len(pending)}')

    # Score only records with actual human labels. Never use provisional AI columns.
    rel_pairs, score_errors = [], []
    for pid, row in publication_rows.items():
        predicted = value(ws, row, 'judge_relevance_1_4', cols)
        human = parse_score(value(ws, row, 'human_relevance_1_4', cols))
        if predicted is not None and human is not None:
            p = int(predicted)
            rel_pairs.append((int(p >= 3), int(human >= 3)))
            score_errors.append(abs(p - human))

    map_pairs = []
    for (pid, sid), row in mapping_rows.items():
        predicted = value(maps, row, 'judge_mapped_0_1', mcols)
        human = value(maps, row, 'human_mapped_0_1', mcols)
        if predicted in (0, 1) and human in (0, 1):
            map_pairs.append((int(predicted), int(human)))

    if 'Evaluation metrics' in wb.sheetnames:
        metrics_ws = wb['Evaluation metrics']
        metrics_ws.delete_rows(1, metrics_ws.max_row)
    else:
        metrics_ws = wb.create_sheet('Evaluation metrics')
    metrics_ws.append(['Metric', 'Value'])
    metrics_ws.append(['Unique publications', len(publication_rows)])
    metrics_ws.append(['Relevance comparisons with human labels', len(rel_pairs)])
    if rel_pairs:
        r = binary_metrics(rel_pairs)
        for k, v in r.items():
            metrics_ws.append(['Relevance ' + k, v])
        metrics_ws.append(['Relevance MAE (1–4)', sum(score_errors) / len(score_errors)])
    else:
        metrics_ws.append(['Relevance metrics', 'Pending human annotations'])
    metrics_ws.append(['Mapping comparisons with human labels', len(map_pairs)])
    if map_pairs:
        r = binary_metrics(map_pairs)
        for k, v in r.items():
            metrics_ws.append(['Mapping ' + k, v])
    else:
        metrics_ws.append(['Mapping metrics', 'Pending human annotations'])
    metrics_ws.column_dimensions['A'].width = 48
    metrics_ws.column_dimensions['B'].width = 30
    wb.save(destination)
    print('Saved:', destination)
    print('Human-labelled relevance comparisons:', len(rel_pairs))
    print('Human-labelled mapping comparisons:', len(map_pairs))


if __name__ == '__main__':
    main()
