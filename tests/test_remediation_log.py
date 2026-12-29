"""Structure checks for the remediation log table.

A "|" inside a code span still ends a Markdown table cell unless it is escaped
as "\\|", and a broken row renders as a shifted table without any error, so
the table is checked here (see the R-010 and R-014 rows).
"""

import re
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / "docs" / "remediation_log.md"
COLUMNS = ["ID", "Issue", "How found", "Cause", "Fix", "Verified by", "Status", "Commit/PR"]
# "Fixed in branch" was dropped: a PR's final docs commit sets Fixed (CLAUDE.md).
# "Withdrawn" marks an accepted limitation kept only for its ID (R-024).
STATUSES = ("Open", "Fixed", "Resolved", "Withdrawn")


def _cells(line: str) -> list[str]:
    inner = line.strip()
    assert inner.startswith("|") and inner.endswith("|"), line
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner[1:-1])]


def _table() -> tuple[list[str], list[list[str]]]:
    lines = LOG.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("| ID |"))
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append(_cells(line))
    return _cells(lines[start]), rows


def test_header_has_the_expected_columns():
    header, _ = _table()
    assert header == COLUMNS


def test_every_row_has_exactly_eight_cells():
    _, rows = _table()
    assert rows
    bad = {row[0]: len(row) for row in rows if len(row) != len(COLUMNS)}
    assert bad == {}


def test_ids_are_unique_and_well_formed():
    _, rows = _table()
    ids = [row[0] for row in rows]
    assert all(re.fullmatch(r"R-\d{3}", i) for i in ids), ids
    assert len(ids) == len(set(ids))


def test_every_status_is_a_defined_value():
    _, rows = _table()
    bad = {row[0]: row[6] for row in rows if row[6].split(" (")[0] not in STATUSES}
    assert bad == {}


def test_fixed_entries_name_their_pull_request():
    _, rows = _table()
    bad = [row[0] for row in rows if row[6] == "Fixed" and "PR #" not in row[7]]
    assert bad == []


def test_an_unescaped_pipe_in_a_code_span_is_detected():
    row = "| R-999 | a `x | y` b | c | d | e | f | Open | — |"
    assert len(_cells(row)) == 9
    assert len(_cells(row.replace("x | y", "x \\| y"))) == 8
