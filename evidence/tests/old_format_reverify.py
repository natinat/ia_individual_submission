"""Re-run the report verifier offline on the saved runs of live trials 1 and 2 (R-021, R-022, R-023).

Both trials were run before assessment format 3, so their states hold the
yes/no evidence_sufficient. No API or Crossref calls: each run's saved
Crossref responses (its crossref/ folder) are loaded into a temporary cache,
and the only network function is replaced by one that raises. Prints, per
system, integrity, the sufficiency view, the sufficiency and re-render
checks, and any metric or consistency key about flags.

    PYTHONPATH=<code> python old_format_reverify.py <trial folder> [<trial folder> ...]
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
        checks = {c["field"]: c["result"] for c in result["consistency"]["rendered_values"]
                  if "sufficien" in c["field"] or c["field"] == "deterministic_rerender"}
        return {"system": system, "crossref_requests": client.requests, "cache_hits": client.cache_hits,
                "verifier_version": result.get("verifier_version"),
                "verification_status": result["verification_status"],
                "integrity_passed": result["integrity_passed"],
                "rendering_failures": [f.get("field", f.get("check")) for f in result["rendering_failures"]],
                "evidence_sufficiency": result.get("evidence_sufficiency"),
                "checks": checks,
                "flag_keys": sorted([k for k in result["metrics"] if "flag" in k]
                                    + [k for k in result["consistency"] if "flag" in k]),
                "bibliography": result["metrics"]["bibliography"]}


def main(trials):
    crossref._http_get = no_network
    for trial in map(Path, trials):
        adaptive_dir = next((trial / "adaptive").glob("run_*"))
        adaptive_state = json.loads((adaptive_dir / "research_state.json").read_text(encoding="utf-8"))
        baseline_dir = trial / "baseline"
        baseline_state = json.loads((baseline_dir / "state.json").read_text(encoding="utf-8"))
        legacy = dict(baseline_state["verification"])
        print(f"## {trial.name}")
        print(json.dumps([
            reverify("adaptive", adaptive_dir, adaptive_state, write_report, adaptive_inputs),
            reverify("baseline", baseline_dir, baseline_state,
                     lambda s: render_report({**s, "verification": legacy}), baseline_inputs),
        ], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
