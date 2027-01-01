# Evidence

This folder holds committed evidence of execution and testing: selected outputs
that are cited in the changelog, the remediation log, ADRs and pull requests.
It exists because `reports/` is git-ignored (see remediation entry R-003 and
ADR-001).

## Layout

| Folder | Contents |
|--------|----------|
| `tests/` | Output of `python -m pytest -q tests`: the console output (`.txt`) and JUnit XML (`.xml`). |
| `runs/` | Selected outputs of live agent or baseline runs, such as state JSON, reports and logs. |
| `trials/` | Live trial runs and smoke calls that check the pipeline before an experiment, with the scripts that produced them. |
| `comparisons/` | Selected outputs of baseline-versus-adaptive comparisons, such as `comparison.json` and the reports it lists. |

## Naming

`<YYYY-MM-DD>_<short-sha>_<kind>.<ext>`, for example
`2026-12-17_32caa6e_pytest.txt`.

- `YYYY-MM-DD`: the date the output was produced.
- `short-sha`: the seven-character hash of the **commit** the code ran on
  (`git rev-parse --short HEAD`). For a tag use `git rev-parse --short '<tag>^{commit}'`,
  because a plain `git rev-parse` on an annotated tag gives the tag object's hash.
  For a pull request's test evidence, this is the PR's final documentation
  commit; the evidence is committed after it, as the PR's last commit,
  adding files under `evidence/` only (see the Pull requests rule in
  `CLAUDE.md`).
- `kind`: what the file is, such as `pytest`, `run`, `comparison` or
  `screening-eval`.

## Rules

1. **Copy, don't commit `reports/`.** Copy selected outputs from `reports/`
   into this folder and rename them by the convention above. Never un-ignore
   or commit `reports/` itself.
2. **Check for credentials before committing.** This command must return
   nothing:

   ```bash
   grep -rniE --exclude=README.md "sk-[a-z0-9]|api[_-]?key|authorization|bearer" evidence/
   ```

   If it matches anything, do not commit that file at all (see Redaction
   below), and rotate the key if it is real.
3. **Every live-run file must record the commit it ran on.** The short hash
   is in the filename. If the output does not record the commit itself, add a
   sidecar note or a header line with the full hash (`git rev-parse HEAD`) and
   whether the working tree had uncommitted changes (`git status --short`).

## Redaction

Evidence files are raw tool output, with one exception: a scripted
substitution applied in the same way to every evidence file.

- The home directory path (`$HOME`) is replaced with `~`.
- The machine hostname (the output of `hostname`) is replaced with `<host>`.
  In XML files the token is written in its escaped form, `&lt;host&gt;`,
  because a literal `<` is not allowed in an attribute value. An XML parser
  reads it back as `<host>`.

Nothing else is changed, and evidence files are never edited by hand. To fix a
mistake, delete the file, run the command again and redact the new output.
The substitution is driven by `$HOME` and `hostname`, so no personal value is
typed in:

```bash
H="$(hostname)" python -c 'import os,sys,pathlib
for f in sys.argv[1:]:
    p=pathlib.Path(f); t=p.read_text(encoding="utf-8")
    host="&lt;host&gt;" if p.suffix==".xml" else "<host>"
    p.write_text(t.replace(os.environ["HOME"],"~").replace(os.environ["H"],host),encoding="utf-8")' <files>
```

Afterwards, `grep -nE "$HOME|$(hostname)" <files>` must return nothing, and
the result counts (for example `325 passed`, `tests="325"`) must be unchanged.

**Keys are never redacted.** A key, token or other credential found in an
evidence file means that the file must not be committed at all. Delete it,
fix the cause (for example, a key printed by the code) and produce the
evidence again.

🤖 *This was generated with Claude Code with the repository owner's input, review and edits*