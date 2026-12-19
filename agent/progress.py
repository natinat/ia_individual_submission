"""One line per step of a run: printed to stderr and saved as run_log.txt in the run's folder.

The log only reports what the run did; nothing reads it back, so a run's
state and reports are the same with or without it.
"""
import os
import socket
import sys
from pathlib import Path
from time import perf_counter

LOG_NAME = "run_log.txt"


def redact(text):
    """The evidence redaction rule (evidence/README.md): the home path becomes ~, the hostname <host>.

    Applied to every line, so a log can be copied into evidence/ as it is.
    """
    text = str(text).replace(os.path.expanduser("~"), "~")
    host = socket.gethostname()
    return text.replace(host, "<host>") if host else text


def silent(message):
    """The default when no log is wanted (library use and tests)."""


class Progress:
    def __init__(self, quiet=False, stream=None):
        self.quiet = quiet
        self.stream = stream
        self.lines = []
        self.started = perf_counter()

    def __call__(self, message):
        line = f"[{perf_counter() - self.started:7.1f} s] {redact(message)}"
        self.lines.append(line)
        if not self.quiet:
            print(line, file=self.stream or sys.stderr, flush=True)

    def write(self, folder, name=LOG_NAME):
        """Save the lines; the file is written even when printing is turned off."""
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.lines) + ("\n" if self.lines else ""), encoding="utf-8")
        return path


def counts_text(counts, target=None):
    """'subq1 2/2, subq2 1/2' (with a target) or 'subq1 2, subq2 1'."""
    return ", ".join(f"{key} {value}" + (f"/{target}" if target is not None else "")
                     for key, value in counts.items()) or "none"
