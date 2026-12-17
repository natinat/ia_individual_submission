## What changed

<!-- A short summary of the change and the files or components affected. -->

## Why

<!-- The problem or requirement. Link the ADR if there is one, e.g. docs/decisions/ADR-002-....md -->

## How it was tested

<!-- Commands run and their results, with a link to the evidence file. -->

```text
python -m pytest -q tests
<result, e.g. 325 passed>
```

Evidence: `evidence/tests/<YYYY-MM-DD>_<short-sha>_pytest.txt`

## Remediation log entries affected

<!-- e.g. R-001: Open -> Fixed. Write "None" if not applicable. -->

## Checklist

- [ ] Tests pass (`python -m pytest -q tests`)
- [ ] CHANGELOG.md updated under Unreleased
- [ ] Code comments explain why, not what (and point to an ADR where relevant)
- [ ] No secrets in evidence or staged changes (credential checks in `evidence/README.md` and `CLAUDE.md` return nothing)
