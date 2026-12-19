"""Re-run the report verifier offline on the saved runs of live trial 2 (R-020).

No API or Crossref calls: each run's saved Crossref responses (its crossref/
folder) are loaded into a temporary cache, and the only network function is
replaced by one that raises. Prints the review flags and the verifier's
summary for each system, so a before and an after run can be compared.

    PYTHONPATH=. python r020_reverify_saved_runs_after.py <trial folder>

The same as r020_reverify_saved_runs.py, except that it reads the metric under
its new name, candidate_flags (it was consistency_flags before R-020).
"""
import json
import sys
import tempfile
from pathlib import Path

from agent import crossref
from agent.baseline_report import render_report
from agent.report_write import write_report
from agent.verifier import adaptive_inputs, baseline_inputs, verify


def no_network(*args, **kwargs):
    raise AssertionError("network access is not allowed in the offline re-verification")


def client_from_saved(run_dir, cache_dir):
    for path in sorted((run_dir / "crossref").glob("*.json")):
        saved = json.loads(path.read_text(encoding="utf-8"))
        entry = {k: saved.get(k) for k in ("doi", "result", "http_status", "message", "retrieved_at")}
        (cache_dir / crossref._cache_name(entry["doi"])).write_text(json.dumps(entry), encoding="utf-8")
    return crossref.CrossrefClient(cache_dir=cache_dir, version="offline")


def reverify(system, run_dir, state, rerender, inputs_of):
    with tempfile.TemporaryDirectory() as cache:
        client = client_from_saved(run_dir, Path(cache))
        draft = (run_dir / "report_draft.md").read_text(encoding="utf-8")
        result = verify(inputs_of(state), draft, rerender(state), client=client)
        assert client.requests == 0, "a Crossref request was attempted"
        return {"system": system, "crossref_requests": client.requests, "cache_hits": client.cache_hits,
                "verification_status": result["verification_status"],
                "integrity_passed": result["integrity_passed"],
                "candidate_flags": result["metrics"]["candidate_flags"],
                "candidate_flags_by_kind": result["metrics"]["candidate_flags_by_kind"],
                "bibliography": result["metrics"]["bibliography"],
                "text_flags": result["consistency"]["text_flags"]}


def main(trial):
    crossref._http_get = no_network
    trial = Path(trial)
    adaptive_dir = next((trial / "adaptive").glob("run_*"))
    adaptive_state = json.loads((adaptive_dir / "research_state.json").read_text(encoding="utf-8"))
    baseline_dir = trial / "baseline"
    baseline_state = json.loads((baseline_dir / "state.json").read_text(encoding="utf-8"))
    legacy = dict(baseline_state["verification"])
    results = [
        reverify("adaptive", adaptive_dir, adaptive_state, write_report, adaptive_inputs),
        reverify("baseline", baseline_dir, baseline_state,
                 lambda s: render_report({**s, "verification": legacy}), baseline_inputs),
    ]
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
