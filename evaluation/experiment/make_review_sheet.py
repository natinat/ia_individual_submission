"""Make the blind human-review sheet of ADR-003 from the run-1 reports.

python -m evaluation.experiment.make_review_sheet --experiment DIR --seed N --output-dir OUT

Writes three files:
- review_sheet.xlsx: for the reviewer, with the instructions rendered from rubric.md
- review_items.json: the same blinded items, for the LLM judge (no labels, no key)
- review_key.json: which system and run each item came from; keep it away
  from the reviewer until the review is complete
"""
import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

from agent.sufficiency import PLAIN_WORDS
from evaluation.experiment import runs as saved_runs
from evaluation.experiment.rubric import render, rubric_sha256

SUPPORT = ("Full", "Partial", "None")
AGREE = ("Agree", "Disagree")
EXCEL_CELL_LIMIT = 32767
STATEMENT_COLUMNS = ("item_id", "research_question", "statement_type", "statement", "cited_publications",
                     "support", "justification")
SUFFICIENCY_COLUMNS = ("item_id", "research_question", "sufficiency_level", "assessment_paragraph",
                       "evidence_supplied", "agree", "justification")
HOW_TO = """How to fill in this sheet

Statements tab: for each statement, read all its cited abstracts together and choose
support: Full, Partial or None. Give a justification whenever the choice is not Full.
Sufficiency tab: for each report's sufficiency decision, read the question, the level,
the assessment paragraph and all the evidence that was supplied, and choose Agree or
Disagree. When disagreeing, name the aspect concerned in the justification.
The statements come from several reports and are in random order. Do not try to work
out which system wrote a statement.
"""


def _publication_block(number, pid, record):
    year = record.get("year") or "n.d."
    return f"[{number}] {pid}: {record.get('title') or 'Untitled'} ({year})\n{record.get('abstract') or '[no abstract]'}"


def _cell(text):
    if len(text) > EXCEL_CELL_LIMIT:
        raise ValueError(f"A cell would exceed Excel's limit of {EXCEL_CELL_LIMIT} characters.")
    return text


def _level_text(level):
    return f"{level.capitalize()}: {PLAIN_WORDS[level]}" if level in PLAIN_WORDS else str(level)


def sample(units, seed):
    """One statement of each type from each run-1 report; missing types recorded, never substituted.

    Units and types are visited in a fixed order, so the same seed and runs
    always give the same sample.
    """
    rng = random.Random(seed)
    chosen, missing, decisions, excluded = [], [], [], []
    run_one = sorted((u for u in units if u["run"] == 1), key=lambda u: (u["question_id"], u["system"]))
    for unit in run_one:
        ref = {"unit": unit["unit"], "system": unit["system"], "question_id": unit["question_id"], "run": 1}
        if not unit.get("report_written") or not unit.get("statements"):
            missing.extend({**ref, "kind": kind, "reason": "no_completed_report"} for kind in saved_runs.KINDS)
        else:
            for kind in saved_runs.KINDS:
                candidates = [s for s in unit["statements"] if s["kind"] == kind]
                if not candidates:
                    missing.append({**ref, "kind": kind, "reason": "no_statement_of_this_type"})
                    continue
                statement = candidates[rng.randrange(len(candidates))]
                chosen.append({"ref": ref, "statement": statement, "unit": unit})
        sufficiency = unit.get("sufficiency") or {}
        if sufficiency.get("source") == "model" and sufficiency.get("level"):
            decisions.append({"ref": ref, "unit": unit})
        else:
            excluded.append({**ref, "reason": "set_by_rule" if sufficiency.get("source") == "rule"
                             else "no_model_assessment"})
    rng.shuffle(chosen)
    rng.shuffle(decisions)
    return chosen, missing, decisions, excluded


def build_items(chosen, decisions):
    statements, key_statements = [], {}
    for number, item in enumerate(chosen, 1):
        item_id = f"S{number:02d}"
        unit, statement = item["unit"], item["statement"]
        citations = [{"publication_id": pid, **unit["evidence"].get(pid, {"title": None, "year": None,
                                                                          "abstract": ""})}
                     for pid in statement["citation_ids"]]
        statements.append({"item_id": item_id, "research_question": unit["question"],
                           "statement_type": saved_runs.KIND_LABELS[statement["kind"]],
                           "statement": statement["text"], "citations": citations})
        key_statements[item_id] = {**item["ref"], "kind": statement["kind"], "index": statement["index"],
                                   "citation_ids": statement["citation_ids"]}
    sufficiency, key_sufficiency = [], {}
    for number, item in enumerate(decisions, 1):
        item_id = f"D{number:02d}"
        unit = item["unit"]
        assessment = unit["sufficiency"].get("assessment") or {}
        sufficiency.append({"item_id": item_id, "research_question": unit["question"],
                            "level": unit["sufficiency"]["level"],
                            "assessment_paragraph": assessment.get("text", ""),
                            "assessment_citation_ids": assessment.get("citation_ids", []),
                            "evidence": [{"publication_id": pid, **record}
                                         for pid, record in unit["evidence"].items()]})
        key_sufficiency[item_id] = {**item["ref"], "level": unit["sufficiency"]["level"],
                                    "source": unit["sufficiency"]["source"]}
    return statements, sufficiency, key_statements, key_sufficiency


def _sheet(book, title, columns, rows, choice_column, choices):
    sheet = book.create_sheet(title)
    sheet.append(columns)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append([_cell(str(value)) for value in row])
    validation = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True,
                                showErrorMessage=True, errorTitle="Choose from the list",
                                error="Use one of: " + ", ".join(choices))
    letter = chr(ord("A") + columns.index(choice_column))
    sheet.add_data_validation(validation)
    validation.add(f"{letter}2:{letter}{max(len(rows) + 1, 2)}")
    widths = {"item_id": 9, "research_question": 30, "statement_type": 15, "statement": 60,
              "cited_publications": 80, "support": 10, "agree": 10, "justification": 40,
              "sufficiency_level": 30, "assessment_paragraph": 60, "evidence_supplied": 90}
    for index, column in enumerate(columns):
        sheet.column_dimensions[chr(ord("A") + index)].width = widths.get(column, 20)
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    sheet.freeze_panes = "A2"
    return sheet


def write_sheet(path, statements, sufficiency):
    book = Workbook()
    instructions = book.active
    instructions.title = "Instructions"
    for line in (HOW_TO + "\n" + render("human")).split("\n"):
        instructions.append([line])
    instructions.column_dimensions["A"].width = 110
    _sheet(book, "Statements", STATEMENT_COLUMNS,
           [(s["item_id"], s["research_question"], s["statement_type"], s["statement"],
             "\n\n".join(_publication_block(n, c["publication_id"], c) for n, c in enumerate(s["citations"], 1)),
             "", "") for s in statements], "support", SUPPORT)
    _sheet(book, "Sufficiency", SUFFICIENCY_COLUMNS,
           [(d["item_id"], d["research_question"], _level_text(d["level"]),
             d["assessment_paragraph"] + (f" [{', '.join(d['assessment_citation_ids'])}]"
                                          if d["assessment_citation_ids"] else ""),
             "\n\n".join(_publication_block(n, e["publication_id"], e) for n, e in enumerate(d["evidence"], 1)),
             "", "") for d in sufficiency], "agree", AGREE)
    book.save(path)


def make_review_sheet(units, output_dir, seed, *, dry_run=False, source=None):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    chosen, missing, decisions, excluded = sample(units, seed)
    statements, sufficiency, key_statements, key_sufficiency = build_items(chosen, decisions)
    sheet_path = output_dir / "review_sheet.xlsx"
    write_sheet(sheet_path, statements, sufficiency)
    common = {"format": 1, "created_at": datetime.now(timezone.utc).isoformat(), "dry_run": dry_run,
              "seed": seed, "rubric_sha256": rubric_sha256(), "source": source}
    items = {**common, "statements": statements, "sufficiency": sufficiency}
    (output_dir / "review_items.json").write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n",
                                                   encoding="utf-8")
    key = {**common, "sheet_sha256": hashlib.sha256(sheet_path.read_bytes()).hexdigest(),
           "statements": key_statements, "sufficiency": key_sufficiency, "missing": missing,
           "sufficiency_excluded": excluded}
    (output_dir / "review_key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
    return {"sheet": sheet_path, "items": output_dir / "review_items.json", "key": output_dir / "review_key.json",
            "statements": len(statements), "sufficiency": len(sufficiency), "missing": len(missing)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--experiment", type=Path, help="An experiment directory (run_experiment.py).")
    source.add_argument("--comparison", type=Path, action="append",
                        help="Dry run: a run_comparison directory; repeat for several questions.")
    parser.add_argument("--seed", type=int, required=True, help="Recorded in every output.")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.experiment:
        try:
            manifest, units = saved_runs.load_experiment(args.experiment)
        except ValueError as error:
            parser.error(str(error))
        dry_run, source_text = manifest.get("dry_run", True), str(args.experiment.name)
    else:
        units, dry_run, source_text = saved_runs.load_comparisons(args.comparison), True, [
            str(p.name) for p in args.comparison]
    result = make_review_sheet(units, args.output_dir, args.seed, dry_run=dry_run, source=source_text)
    print(f"Review sheet: {result['sheet']} ({result['statements']} statements, "
          f"{result['sufficiency']} sufficiency decisions; {result['missing']} statement types missing)")
    print(f"Judge items: {result['items']}")
    print(f"Key (keep away from the reviewer): {result['key']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
