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


# A system's status in comparison.json when it has not finished. "pending" and
# "skipped" mean it never started, so there is nothing to record; "running"
# (the process died) and "interrupted" (Ctrl-C) mean it started and left no
# result that can count.
NOT_STARTED = {None, "pending", "skipped", "not_requested"}
UNFINISHED = {"running", "interrupted"}
COUNTED = ("completed", "failed")
# Two tries in all for an interrupted unit; after a second interruption the
# decision is the repository owner's (ADR-003).
MAX_INTERRUPTED_ATTEMPTS = 2


class _Stop(Exception):
    def __init__(self, status):
        super().__init__(status)
        self.status = status


def _now():
    return datetime.now(timezone.utc).isoformat()


def _comparison_runs(comparison_dir):
    try:
        return json.loads((Path(comparison_dir) / "comparison.json").read_text(encoding="utf-8")).get("runs", {})
    except (OSError, ValueError):
        return {}


def _find(manifest, question_id, run, system):
    name = f"{question_id}/run{run}/{system}"
    return next((u for u in manifest["units"] if u["unit"] == name), None)


def _counted(entry):
    return entry is not None and entry["outcome"] in COUNTED


def _new_dir(directory, question_id, run, systems, label):
    """A folder no earlier attempt used, so a new attempt never mixes with old output."""
    names = [f"run{run}"] if label is None else []
    suffix = "" if len(systems) == 2 else f"-{systems[0]}"
    names.append(f"run{run}-{label or 'resume'}{suffix}")
    for name in names:
        if not (directory / question_id / name).exists():
            return directory / question_id / name
    n = 2
    while (directory / question_id / f"{names[-1]}-{n}").exists():
        n += 1
    return directory / question_id / f"{names[-1]}-{n}"


def _record(manifest, directory, progress):
    """Record what one comparison left for each of its systems; return the units interrupted."""
    runs = _comparison_runs(directory / progress["comparison_dir"])
    interrupted = []
    for system in progress["systems"]:
        record = runs.get(system) or {}
        if record.get("status") in NOT_STARTED:
            continue
        entry = _find(manifest, progress["question_id"], progress["run"], system)
        if entry is None:
            entry = {"unit": f"{progress['question_id']}/run{progress['run']}/{system}",
                     "question_id": progress["question_id"], "run": progress["run"], "system": system,
                     "attempts": [], "counted_attempt": None, "outcome": "pending"}
            manifest["units"].append(entry)
        attempt = _attempt(record, directory / progress["comparison_dir"], directory)
        if progress.get("rerun_reason"):
            attempt["rerun_reason"] = progress["rerun_reason"]
        entry["attempts"].append(attempt)
        if record.get("status") in UNFINISHED:
            attempt.update(status="interrupted", recorded_status=record.get("status"))
            tries = sum(a["status"] == "interrupted" for a in entry["attempts"])
            entry["outcome"] = "needs_decision" if tries >= MAX_INTERRUPTED_ATTEMPTS else "interrupted"
            interrupted.append(entry["unit"])
        elif infrastructure_failure(attempt) and not any(
                a.get("rerun_reason") == "infrastructure_failure" for a in entry["attempts"]):
            entry["outcome"] = "infrastructure_failure"
        else:
            entry.update(counted_attempt=len(entry["attempts"]) - 1,
                         outcome="failed" if attempt["status"] == "failed" else "completed")
    return interrupted


def _next_group(manifest, question_id, run):
    """The systems to run next for one question and run, and why; None when both units count."""
    entries = {s: _find(manifest, question_id, run, s) for s in SYSTEMS}
    todo = [s for s in SYSTEMS if not _counted(entries[s])]
    if not todo:
        return None
    if len(todo) == 2 and entries["adaptive"] is None and entries["baseline"] is None:
        return SYSTEMS, None
    system = todo[0]
    entry = entries[system]
    if entry is not None and entry["outcome"] == "needs_decision":
        raise _Stop("needs_decision")
    reason = {"infrastructure_failure": "infrastructure_failure", "interrupted": "interrupted"}.get(
        entry["outcome"] if entry else None)
    return (system,), reason


def _unit_order(manifest):
    order = {name: i for i, name in enumerate(manifest["run_order"])}
    manifest["units"].sort(key=lambda u: order[u["unit"]])


def _questions_record(questions_path):
    path = Path(questions_path).resolve()
    return {"path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _new_manifest(directory, questions_path, freeze, runs):
    questions = load_questions(questions_path)
    directory.mkdir(parents=True, exist_ok=False)
    cache = directory / "crossref-cache"
    cache.mkdir()
    manifest = {
        "format": 1, "created_at": _now(),
        "frozen": freeze["frozen"], "dry_run": not freeze["frozen"],
        "freeze_check": freeze, "implementation_version": implementation_version(),
        "settings": SETTINGS, "runs_per_question": runs,
        "questions_file": _questions_record(questions_path),
        "questions": questions,
        # A new, empty cache: no lookup is reused from the trials (ADR-003).
        "crossref_cache": str(cache.relative_to(directory)),
        "rerun_rule": "A run that failed with an infrastructure error and produced no output is repeated "
                      "once; any run that completes, including one that fails a check, counts as it is.",
        "interruption_rule": "A run interrupted before it finished is tried once more on resume; after a "
                             "second interruption the experiment stops for the repository owner to decide.",
        "run_order": [f"{q}/run{r}/{s}" for r, q, s in run_order(questions, runs)],
        "status": "running", "units": [], "in_progress": None, "stops": [], "resumes": [],
    }
    if manifest["dry_run"]:
        (directory / DRY_RUN_NOTICE).write_text(
            "Dry run: not run from the frozen tag experiment-v1 with a clean tree. Not experiment data.\n",
            encoding="utf-8")
    return manifest


def _resume_manifest(directory, questions_path, freeze, runs):
    path = directory / "experiment.json"
    if not path.exists():
        raise SystemExit(f"Nothing to resume: {path} does not exist.")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if questions_path is None:
        # A file outside the repository is recorded by name only (no personal paths).
        questions_path = ROOT / manifest["questions_file"]["path"]
        if not questions_path.is_file():
            raise SystemExit(f"Refusing to resume: the questions file {manifest['questions_file']['path']} "
                             "is not in the repository; pass it with --questions.")
    # Resuming changes nothing else (ADR-003): the same mode, code, settings,
    # questions and runs as the run it continues.
    checks = [
        (manifest.get("status") != "complete", "the experiment is already complete"),
        (manifest["dry_run"] == (not freeze["frozen"]), "the run mode differs (frozen or dry run)"),
        (manifest["implementation_version"] == implementation_version(), "the code version differs"),
        (manifest["settings"] == json.loads(json.dumps(SETTINGS)), "the settings differ"),
        (Path(questions_path).exists() and manifest["questions_file"]["sha256"]
         == hashlib.sha256(Path(questions_path).read_bytes()).hexdigest(), "the questions file differs"),
        (runs is None or runs == manifest["runs_per_question"], "the number of runs differs"),
        ("run_order" in manifest and "units" in manifest, "the manifest has no run order"),
    ]
    problems = [message for ok, message in checks if not ok]
    if problems:
        raise SystemExit("Refusing to resume: " + "; ".join(problems) + ".")
    manifest.setdefault("stops", [])
    manifest.setdefault("resumes", [])
    previous = manifest.get("in_progress")
    if previous:
        _record(manifest, directory, previous)
        manifest["in_progress"] = None
    last_stop = manifest["stops"][-1] if manifest["stops"] else None
    if last_stop and last_stop["at"] >= (manifest["resumes"][-1]["resumed_at"] if manifest["resumes"] else ""):
        reason = f"{last_stop['reason']} ({', '.join(last_stop.get('units') or []) or 'between runs'})"
    else:
        reason = "the previous process ended without recording a stop"
    pending = [name for name in manifest["run_order"]
               if not _counted(next((u for u in manifest["units"] if u["unit"] == name), None))]
    manifest["resumes"].append({"resumed_at": _now(), "from_unit": pending[0] if pending else None,
                                "reason": reason, "recovered_in_progress": previous})
    manifest["status"] = "running"
    return manifest


def run_experiment(directory, questions_path=None, *, dry_run_unfrozen=False, runs=None,
                   quiet=False, runner=run_comparison, check=freeze_check, resume=False):
    directory = Path(directory)
    freeze = check()
    if not freeze["frozen"] and not dry_run_unfrozen:
        reasons = [] if freeze["clean"] else ["the working tree is not clean"]
        if not freeze["tag_commit"]:
            reasons.append(f"the tag {TAG} does not exist")
        elif freeze["head"] != freeze["tag_commit"]:
            reasons.append(f"HEAD is not the tag {TAG}")
        raise SystemExit("Refusing to run the experiment: " + "; ".join(reasons) + ".")
    if resume:
        manifest = _resume_manifest(directory, questions_path, freeze, runs)
    else:
        if directory.exists():
            raise SystemExit(f"Refusing to run the experiment: {directory} already exists; "
                             "choose a new folder, or resume it with --resume.")
        manifest = _new_manifest(directory, questions_path or QUESTIONS_PATH, freeze,
                                 RUNS_PER_QUESTION if runs is None else runs)
    path = directory / "experiment.json"

    def save():
        _unit_order(manifest)
        manifest["finished_at"] = _now()
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    save()
    previous = os.environ.get(CACHE_DIR_VARIABLE)
    os.environ[CACHE_DIR_VARIABLE] = str((directory / manifest["crossref_cache"]).resolve())
    by_id = {q["id"]: q for q in manifest["questions"]}
    try:
        for run in range(1, manifest["runs_per_question"] + 1):
            for question_id, question in by_id.items():
                while (group := _next_group(manifest, question_id, run)) is not None:
                    systems, reason = group
                    label = {None: None, "infrastructure_failure": "rerun"}.get(reason, "resume")
                    comparison_dir = _new_dir(directory, question_id, run, systems, label)
                    comparison_dir.parent.mkdir(exist_ok=True)
                    manifest["in_progress"] = {
                        "question_id": question_id, "run": run, "systems": list(systems),
                        "comparison_dir": str(comparison_dir.relative_to(directory)),
                        "rerun_reason": reason, "started_at": _now()}
                    save()
                    runner(comparison_arguments(question["question"], comparison_dir,
                                                "both" if len(systems) == 2 else systems[0], quiet))
                    interrupted = _record(manifest, directory, manifest["in_progress"])
                    manifest["in_progress"] = None
                    if interrupted:
                        manifest["stops"].append({"at": _now(), "reason": "interrupted", "units": interrupted})
                        raise _Stop("interrupted")
                    save()
        manifest["status"] = "complete"
    except _Stop as stop:
        manifest["status"] = stop.status
        if stop.status == "needs_decision":
            manifest["stops"].append({"at": _now(), "reason": "interrupted twice; the decision is the "
                                      "repository owner's",
                                      "units": [u["unit"] for u in manifest["units"]
                                                if u["outcome"] == "needs_decision"]})
    except KeyboardInterrupt:
        # Ctrl-C outside a comparison (which records its own interruption).
        if manifest["in_progress"]:
            units = _record(manifest, directory, manifest["in_progress"])
            manifest["in_progress"] = None
        else:
            units = []
        manifest["status"] = "interrupted"
        manifest["stops"].append({"at": _now(), "reason": "interrupted", "units": units})
    finally:
        if previous is None:
            os.environ.pop(CACHE_DIR_VARIABLE, None)
        else:
            os.environ[CACHE_DIR_VARIABLE] = previous
        save()
    return manifest


EXIT_CODES = {"complete": 0, "interrupted": 130, "needs_decision": 2}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output-dir", type=Path, help="New directory for the experiment.")
    target.add_argument("--resume", type=Path, metavar="DIR",
                        help="Continue an interrupted experiment in DIR, skipping every run already counted.")
    parser.add_argument("--questions", type=Path, help="Default: evaluation/experiment/questions.json "
                        "(on --resume: the file the experiment recorded).")
    parser.add_argument("--runs", type=int, help=f"Runs per question per system (default {RUNS_PER_QUESTION}).")
    parser.add_argument("--plan", action="store_true", help="Print the run order and settings; run nothing.")
    parser.add_argument("--dry-run-unfrozen", action="store_true",
                        help="Dry run only: run without the frozen tag; every output is marked as a dry run.")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    if args.plan:
        questions = load_questions(args.questions or QUESTIONS_PATH)
        print(json.dumps({"settings": SETTINGS, "freeze_check": freeze_check(),
                          "run_order": [f"{q}/run{r}/{s}" for r, q, s in
                                        run_order(questions, args.runs or RUNS_PER_QUESTION)]}, indent=2))
        return 0
    directory = args.resume or args.output_dir
    manifest = run_experiment(directory, args.questions, dry_run_unfrozen=args.dry_run_unfrozen,
                              runs=args.runs, quiet=args.quiet, resume=args.resume is not None)
    failed = [u["unit"] for u in manifest["units"] if u["outcome"] == "failed"]
    counted = sum(_counted(u) for u in manifest["units"])
    print(f"Experiment manifest: {directory / 'experiment.json'}"
          + (" (DRY RUN, not frozen)" if manifest["dry_run"] else ""))
    print(f"Status: {manifest['status']}; units counted: {counted} of {len(manifest['run_order'])}; "
          f"failed: {', '.join(failed) or 'none'}")
    if manifest["status"] == "interrupted":
        print(f"Interrupted. To continue: python -m evaluation.experiment.run_experiment --resume {directory}"
              + (" --dry-run-unfrozen" if manifest["dry_run"] else ""))
    elif manifest["status"] == "needs_decision":
        print("Stopped: " + manifest["stops"][-1]["reason"] + ": " + ", ".join(manifest["stops"][-1]["units"]))
    return EXIT_CODES[manifest["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
