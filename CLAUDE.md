# Working conventions for this repository

This repository began as the Group B group submission (tag `group-submission`)
and is now under individual development. These conventions keep that
development traceable. See `docs/decisions/ADR-001-change-tracking.md`.

## Branches and merging

- One branch per change, named `feature/...`, `fix/...` or `docs/...`.
- Merge into `main` only through a pull request, using a merge commit
  (`.github/pull_request_template.md`). Never commit directly to `main`.
- Never rewrite history: no rebasing pushed commits, no force push, and no
  amending pushed commits.

## Pull requests

- Open the PR before the final documentation commit, and in that commit put
  the PR number into `docs/remediation_log.md` and `CHANGELOG.md`. Then hand
  the PR to the user to merge. Never leave PR placeholders for after the merge.
- The user merges PRs on GitHub. Do not say a PR is ready to merge until its
  final commit has been pushed.
- To find a PR number, use the GitHub API with `state=all` (the default lists
  only open PRs), for example
  `curl -s "https://api.github.com/repos/natinat/ia_individual_submission/pulls?head=natinat:<branch>&state=all"`,
  or `gh` if it is installed, or the merge commit message on `origin/main`
  ("Merge pull request #N from ..."). `git ls-remote origin 'refs/pull/*'`
  also lists PR numbers with their head commits.

## Records to update with every change

- `CHANGELOG.md`: add an entry under `## [Unreleased]` for every change.
- `docs/remediation_log.md`: add or update an entry when an issue is found,
  fixed or resolved. Keep IDs permanent and link the commit or PR.
- `docs/decisions/`: write an ADR for a significant design decision, not for
  every change, and add it to the index in `docs/decisions/README.md`.

## Code comments

Comments explain why a decision was made, not what the code does. They may
point to an ADR, e.g. `# See ADR-003`.

## Testing and evidence

- Run `.venv/bin/python -m pytest -q tests` before proposing a commit, and
  report the actual result. The `.venv` must be Python 3.10+ (3.12 tested;
  check with `.venv/bin/python --version`). On macOS, a `.venv` built from
  plain `python3` may be Apple's 3.9, which cannot import the code (R-010).
- When a change is merged, save the test output to `evidence/tests/` as
  `<YYYY-MM-DD>_<short-sha>_pytest.txt` (and `.xml` via `--junitxml`). Follow
  `evidence/README.md`.
- Redaction: evidence files are raw tool output except for one scripted
  substitution, applied identically to every evidence file: the home path
  (`$HOME`) becomes `~`, and the hostname (`hostname`) becomes `<host>`
  (`&lt;host&gt;` in XML, so the file stays well-formed). Use the script in
  `evidence/README.md`, driven by `$HOME` and `hostname`. Never type personal
  values in, and never hand-edit an evidence file: delete it and regenerate.
  Afterwards, confirm that `grep -nE "$HOME|$(hostname)" evidence/...` returns
  nothing and that the test counts are unchanged.
- Keys found in evidence are never redacted. They mean the file must not be
  committed at all: stop and tell the user.

## Secrets: check before every commit

Before every commit, run:

```bash
git diff --cached | grep -nE "sk-[A-Za-z0-9_-]{10,}|hf_[A-Za-z0-9]{10,}|api[_-]?key\s*=\s*\S{8,}"
```

If it matches anything, **stop**: do not commit, and tell the user. Also:

- Stage files by name. Do not use `git add -A`, `git add .` or `git commit -a`.
- `.env.example` must only ever contain placeholder values. Real keys belong
  in `.env`, which is git-ignored. Never print, open or quote `.env`.
- Never commit `.env`, keys, or anything from `reports/` directly. Copy
  selected outputs into `evidence/` and run the credential check in
  `evidence/README.md`.

## Names of people

Never write the real names of group members or other people into repository
files, commit messages or pull request text. Refer to the user as "the
repository owner" and to others by role (for example "another group member").
Existing git author metadata is left as it is: history is never rewritten.
Exemption: published authors in research data (for example `evaluation/data/`)
and in cited references.

## Do not touch

- Never edit code under `archive/`. It is kept for reference only.

## Cost

Live API runs (OpenAI, OpenAlex) cost money. Never start one, including
`agent.main`, `agent.baseline`, `evaluation/run_comparison.py` or an
evaluation script that calls a model, without asking the user first. The
offline test suite (`tests/`) makes no API calls: `tests/conftest.py` blocks
network access and replaces the real keys.
