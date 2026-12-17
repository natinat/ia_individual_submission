"""Active research agent components."""

import sys

# The agent uses Python 3.10 syntax (PEP 604 unions such as `float | None` in
# Pydantic models). On an older interpreter those modules fail on import with
# an unhelpful "unsupported operand type(s) for |" TypeError; on macOS the
# default `python3` is Apple's 3.9, so a README setup can easily produce such
# an environment. The check lives here because Python executes the package
# __init__ before any `agent.*` submodule, so it runs before any 3.10 syntax is
# evaluated. This file must therefore itself stay parseable by old Pythons.
# See R-010 in docs/remediation_log.md.
MIN_PYTHON = (3, 10)


def _check_python_version():
    if tuple(sys.version_info[:2]) < MIN_PYTHON:
        raise RuntimeError(
            "This project requires Python %d.%d or newer (tested on 3.12); "
            "the current interpreter is Python %d.%d.%d (%s). Recreate the "
            "virtual environment with a newer interpreter, for example "
            "`python3.12 -m venv .venv`, and check `python --version`."
            % (MIN_PYTHON + tuple(sys.version_info[:3]) + (sys.executable,))
        )


_check_python_version()
