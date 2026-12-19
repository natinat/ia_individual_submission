"""Re-render trial 2's adaptive report.html offline, from the saved state and verification.

No API calls: it reads research_state.json and verification.json from the run
folder and renders them with the current HTML code, as the run itself does
after verification. The footer's limits are rebuilt from comparison.json.

    python evidence/trials/trial-2-2026-12-19/adaptive/rerender_report_html.py <run folder> <comparison.json> <output>
"""
import json
import sys
from argparse import Namespace
from pathlib import Path

from agent.main import _limits_text
from agent.report_finalise import footer
from agent.report_html import adaptive_view, render_html
from agent.verifier import adaptive_inputs

run_dir, manifest, output = (Path(arg) for arg in sys.argv[1:4])
state = json.loads((run_dir / "research_state.json").read_text(encoding="utf-8"))
verification = json.loads((run_dir / "verification.json").read_text(encoding="utf-8"))
comparison = json.loads(manifest.read_text(encoding="utf-8"))
shared, settings = comparison["shared_inputs"], comparison["adaptive_settings"]
limits = _limits_text(Namespace(max_iterations=settings["max_iterations"], **{
    k: shared[k] for k in ("max_api_calls", "max_tokens", "max_output_tokens", "max_results_per_query")}))
view = adaptive_view(state, verification, adaptive_inputs(state),
                     footer(state, limits, verification.get("elapsed_seconds")))
output.write_text(render_html(view), encoding="utf-8")
print(output)
