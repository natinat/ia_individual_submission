"""Run the experiment of ADR-003: 3 runs per question per system, from the frozen tag.

Live runs incur API usage. Run from the repository root:
python -m evaluation.experiment.run_experiment --help

It refuses to run unless the working tree is clean and HEAD is the tag
experiment-v1. --dry-run-unfrozen lifts that check for a dry run only; every
output then says so.
"""
import argparse
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from agent.api_usage import DEFAULT_LIMITS, DEFAULT_MODEL, FINAL_CALL_MAX_OUTPUT_TOKENS, FINAL_EVIDENCE_CAP, REASONING
from agent.baseline import implementation_version
from agent.verifier import CACHE_DIR_VARIABLE

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_PATH = Path(__file__).with_name("questions.json")
TAG = "experiment-v1"
RUNS_PER_QUESTION = 3
SYSTEMS = ("adaptive", "baseline")
DRY_RUN_NOTICE = "DRY_RUN_NOT_FROZEN.txt"

# The frozen settings (ADR-003), taken from the code's own defaults so the
# manifest records what the code would use anyway.
SETTINGS = {
    "max_iterations": DEFAULT_LIMITS.max_iterations,
    "max_api_calls": DEFAULT_LIMITS.max_api_calls,
    "max_tokens": DEFAULT_LIMITS.max_tokens,
    "max_results_per_query": DEFAULT_LIMITS.max_results_per_query,
    "max_output_tokens": FINAL_CALL_MAX_OUTPUT_TOKENS,
    # The baseline's one query is the question text; it keeps up to the
    # shared evidence cap of results, in OpenAlex order.
    "baseline_max_queries": 1,
    "baseline_max_results_per_query": FINAL_EVIDENCE_CAP,
    "baseline_max_selected": FINAL_EVIDENCE_CAP,
    "adaptive_assessment_cap": FINAL_EVIDENCE_CAP,
    "model": DEFAULT_MODEL, "temperature": 0, "reasoning": REASONING,
    "structured_input": True,
}

# An error from a service the run depends on, not from the run itself
# (connection, timeout, server error, rate limit). A run that failed with one
# produced no output and may be repeated once; any other run counts as it is.
INFRASTRUCTURE_ERRORS = {"APIConnectionError", "APITimeoutError", "InternalServerError", "RateLimitError",
                         "ConnectionError", "Timeout", "ConnectTimeout", "ReadTimeout", "HTTPError"}


def comparison_arguments(question, output_dir, systems="both", quiet=False):
    args = ["--question", question, "--output-dir", str(output_dir),
            "--max-iterations", str(SETTINGS["max_iterations"]),
            "--max-api-calls", str(SETTINGS["max_api_calls"]),
            "--max-tokens", str(SETTINGS["max_tokens"]),
            "--max-results-per-query", str(SETTINGS["max_results_per_query"]),
            "--max-output-tokens", str(SETTINGS["max_output_tokens"]),
            "--max-queries", str(SETTINGS["baseline_max_queries"]),
            "--baseline-max-results-per-query", str(SETTINGS["baseline_max_results_per_query"]),
            "--max-selected", str(SETTINGS["baseline_max_selected"]),
            "--systems", systems]
    return args + (["--quiet"] if quiet else [])


def run_comparison(argv):
    # Imported here so the checks run before any client is built.
    from evaluation.run_comparison import main
    return main(argv)


def _git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def freeze_check():
    """{'clean', 'head', 'tag_commit', 'frozen'}: the tree is clean and HEAD is the tag."""
    status = _git("status", "--porcelain")
    head = _git("rev-parse", "HEAD")
    tag_commit = _git("rev-parse", "--verify", "--quiet", f"{TAG}^{{commit}}")
    clean = status == ""
    return {"clean": clean, "head": head, "tag": TAG, "tag_commit": tag_commit,
            "frozen": bool(clean and head and tag_commit and head == tag_commit)}


def load_questions(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    questions = data["questions"]
    ids = [q["id"] for q in questions]
    if len(ids) != len(set(ids)) or not all(q.get("question", "").strip() for q in questions):
        raise ValueError("Each question needs a unique id and a non-empty question.")
    return questions


def run_order(questions, runs=RUNS_PER_QUESTION):
    """By run number, then question, then system: each comparison runs the adaptive agent first."""
    return [(run, q["id"], system) for run in range(1, runs + 1) for q in questions for system in SYSTEMS]


def _attempt(record, comparison_dir, directory):
    failure = record.get("error_type") or (record.get("failure") or {}).get("type")
    state = record.get("state_path")
    return {"comparison_dir": str(Path(comparison_dir).relative_to(directory)),
            "status": record.get("status"), "exit_code": record.get("exit_code"), "failure_type": failure,
            "state_path": str(Path(state).resolve().relative_to(directory.resolve())) if state else None}


def infrastructure_failure(attempt):
    return attempt["status"] == "failed" and attempt["failure_type"] in INFRASTRUCTURE_ERRORS


def run_experiment(directory, questions_path=QUESTIONS_PATH, *, dry_run_unfrozen=False, runs=RUNS_PER_QUESTION,
                   quiet=False, runner=run_comparison, check=freeze_check):
    directory = Path(directory)
    freeze = check()
    if not freeze["frozen"] and not dry_run_unfrozen:
        reasons = [] if freeze["clean"] else ["the working tree is not clean"]
        if not freeze["tag_commit"]:
            reasons.append(f"the tag {TAG} does not exist")
        elif freeze["head"] != freeze["tag_commit"]:
            reasons.append(f"HEAD is not the tag {TAG}")
        raise SystemExit("Refusing to run the experiment: " + "; ".join(reasons) + ".")
    questions = load_questions(questions_path)
    directory.mkdir(parents=True, exist_ok=False)
    cache = directory / "crossref-cache"
    cache.mkdir()
    manifest = {
        "format": 1, "created_at": datetime.now(timezone.utc).isoformat(),
        "frozen": freeze["frozen"], "dry_run": not freeze["frozen"],
        "freeze_check": freeze, "implementation_version": implementation_version(),
        "settings": SETTINGS, "runs_per_question": runs,
        "questions_file": {"path": str(Path(questions_path).resolve().relative_to(ROOT))
                           if Path(questions_path).resolve().is_relative_to(ROOT) else Path(questions_path).name,
                           "sha256": hashlib.sha256(Path(questions_path).read_bytes()).hexdigest()},
        "questions": questions,
        # A new, empty cache: no lookup is reused from the trials (ADR-003).
        "crossref_cache": str(cache.relative_to(directory)),
        "rerun_rule": "A run that failed with an infrastructure error and produced no output is repeated "
                      "once; any run that completes, including one that fails a check, counts as it is.",
        "run_order": [f"{q}/run{r}/{s}" for r, q, s in run_order(questions, runs)],
        "units": [],
    }
    if manifest["dry_run"]:
        (directory / DRY_RUN_NOTICE).write_text(
            "Dry run: not run from the frozen tag experiment-v1 with a clean tree. Not experiment data.\n",
            encoding="utf-8")
    path = directory / "experiment.json"

    def save():
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    save()
    previous = os.environ.get(CACHE_DIR_VARIABLE)
    os.environ[CACHE_DIR_VARIABLE] = str(cache.resolve())
    by_id = {q["id"]: q for q in questions}
    try:
        for run in range(1, runs + 1):
            for question_id in by_id:
                comparison_dir = directory / question_id / f"run{run}"
                comparison_dir.parent.mkdir(exist_ok=True)
                runner(comparison_arguments(by_id[question_id]["question"], comparison_dir, quiet=quiet))
                records = json.loads((comparison_dir / "comparison.json").read_text(encoding="utf-8"))["runs"]
                for system in SYSTEMS:
                    attempts = [_attempt(records[system], comparison_dir, directory)]
                    if infrastructure_failure(attempts[0]):
                        retry_dir = directory / question_id / f"run{run}-rerun-{system}"
                        runner(comparison_arguments(by_id[question_id]["question"], retry_dir, system, quiet))
                        retry = json.loads((retry_dir / "comparison.json").read_text(encoding="utf-8"))["runs"]
                        attempts.append({**_attempt(retry[system], retry_dir, directory),
                                         "rerun_reason": "infrastructure_failure"})
                    counted = attempts[-1]
                    manifest["units"].append({
                        "unit": f"{question_id}/run{run}/{system}", "question_id": question_id, "run": run,
                        "system": system, "attempts": attempts, "counted_attempt": len(attempts) - 1,
                        "outcome": "failed" if counted["status"] == "failed" else "completed"})
                    save()
    finally:
        if previous is None:
            os.environ.pop(CACHE_DIR_VARIABLE, None)
        else:
            os.environ[CACHE_DIR_VARIABLE] = previous
        manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
        save()
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory for the experiment.")
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--runs", type=int, default=RUNS_PER_QUESTION, help="Runs per question per system.")
    parser.add_argument("--plan", action="store_true", help="Print the run order and settings; run nothing.")
    parser.add_argument("--dry-run-unfrozen", action="store_true",
                        help="Dry run only: run without the frozen tag; every output is marked as a dry run.")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    if args.plan:
        questions = load_questions(args.questions)
        print(json.dumps({"settings": SETTINGS, "freeze_check": freeze_check(),
                          "run_order": [f"{q}/run{r}/{s}" for r, q, s in run_order(questions, args.runs)]},
                         indent=2))
        return 0
    manifest = run_experiment(args.output_dir, args.questions, dry_run_unfrozen=args.dry_run_unfrozen,
                              runs=args.runs, quiet=args.quiet)
    failed = [u["unit"] for u in manifest["units"] if u["outcome"] == "failed"]
    print(f"Experiment manifest: {args.output_dir / 'experiment.json'}"
          + (" (DRY RUN, not frozen)" if manifest["dry_run"] else ""))
    print(f"Units: {len(manifest['units'])}; failed: {', '.join(failed) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
