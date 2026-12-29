"""Re-run the deterministic re-render check offline on saved runs (R-023).

The check at run time renders the report again before any Crossref lookup
(ADR-004). The saved state is written after verification, so it also holds the
Crossref usage recorded during verification. For each run, this script
re-renders the report from the saved state twice and compares each result with
the saved report_draft.md:

  saved_state            the state as saved
  pre_verification_state the state with the verification-time usage removed

The code under test is whatever `agent` is on PYTHONPATH (for example a
`git archive` of the run's recorded code version). No API or Crossref calls.

    PYTHONPATH=<code> python rerender_reverify.py <run folder> [<run folder> ...]

A run folder holds adaptive/run_*/ and baseline/, as in a trial folder or in
evidence/experiment-v1/runs/<question>/<run>/.
"""
import copy
import json
import sys
from pathlib import Path

from agent.api_usage import summarise_ledger
from agent.baseline_report import render_report
from agent.report_write import write_report

# Older code versions have no VERIFICATION_COMPONENTS constant; Crossref is the
# only component recorded during verification in every version (ADR-004).
VERIFICATION_COMPONENTS = ("crossref",)


def pre_verification(state):
    state = copy.deepcopy(state)
    execution = state["execution"]
    execution["usage_ledger"] = [r for r in execution.get("usage_ledger", [])
                                 if r.get("component") not in VERIFICATION_COMPONENTS]
    execution["usage_summary"] = summarise_ledger(execution["usage_ledger"])
    return state


def check(draft, render, state):
    return {name: "pass" if render(s) == draft else "mismatch"
            for name, s in (("saved_state", state), ("pre_verification_state", pre_verification(state)))}


def main(folders):
    for folder in map(Path, folders):
        adaptive_dir = next((folder / "adaptive").glob("run_*"))
        adaptive_state = json.loads((adaptive_dir / "research_state.json").read_text(encoding="utf-8"))
        baseline_dir = folder / "baseline"
        baseline_state = json.loads((baseline_dir / "state.json").read_text(encoding="utf-8"))
        verification = dict(baseline_state["verification"])
        result = {
            "adaptive": check((adaptive_dir / "report_draft.md").read_text(encoding="utf-8"),
                              write_report, adaptive_state),
            "baseline": check((baseline_dir / "report_draft.md").read_text(encoding="utf-8"),
                              lambda s: render_report({**s, "verification": verification}), baseline_state),
        }
        print(folder.as_posix(), json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1:])
