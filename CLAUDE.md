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

Everything a PR records is committed before the user merges it, so nothing
needs a commit after the merge. Before handing a PR over:

1. If `origin/main` has moved since the branch was made, merge it into the
   branch (a merge commit, never a rebase).
2. Open the PR, then make the final documentation commit: put the PR number
   into `docs/remediation_log.md` and `CHANGELOG.md`, and set the remediation
   entries the PR fixes to **Fixed** (there is no "Fixed in branch" status).
3. Run the full suite on that commit and save its output as
   `evidence/tests/<YYYY-MM-DD>_<short-sha-of-that-commit>_pytest.txt` and
   `.xml` (see Testing and evidence).
4. Commit the evidence as the last commit of the PR. It adds files under
   `evidence/` only: no code, tests or docs, so the tested tree and the merged
   tree differ only in evidence files. Confirm with
   `git diff --name-only <final-docs-commit> HEAD`, which must list only
   `evidence/` paths.
5. Push, and hand the PR to the user to merge.

If `main` moves after hand-over and before the merge, merge it into the branch
again, rerun the suite on the new merge commit, and replace the evidence (remove
the old files and add the new ones, in a commit under `evidence/` only) before
the user merges. Never leave PR placeholders, status updates or evidence for
after the merge.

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
- `docs/remediation_log.md`: add an entry only for a problem that was found: a
  defect, a gap against the agreed design (ADRs, README), a risk, or output
  that misleads a reader, discovered by testing, review, feedback or a trial.
  Record its cause, fix and evidence. Improvements, renames, tidy-ups and new
  features that fix no found problem go in `CHANGELOG.md` only. If unsure, ask
  the repository owner before adding an entry. Keep IDs permanent and link the
  commit or PR.
- `docs/decisions/`: write an ADR for a significant design decision, not for
  every change, and add it to the index in `docs/decisions/README.md`.
- An accepted ADR that is changed must record the change in its "Amendment
  history" section at the end (date, what changed, why, PR), as well as in a
  dated note under Status when the change matters to a reader.

## Code comments

Comments explain why a decision was made, not what the code does. They may
point to an ADR, e.g. `# See ADR-003`.

## Testing and evidence

- Run `.venv/bin/python -m pytest -q tests` before proposing a commit, and
  report the actual result. The `.venv` must be Python 3.10+ (3.12 tested;
  check with `.venv/bin/python --version`). On macOS, a `.venv` built from
  plain `python3` may be Apple's 3.9, which cannot import the code (R-010).
- Every PR ends with the test evidence for its final documentation commit,
  saved to `evidence/tests/` as `<YYYY-MM-DD>_<short-sha>_pytest.txt` (and
  `.xml` via `--junitxml`) and committed as described under Pull requests.
  Follow `evidence/README.md`.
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

## Prompts and evaluations

- Commit each prompt change together with the evaluation results it
  produced, one change per commit: the prompt, the inputs, the outputs, any
  human labels, and in the commit message what changed and why. Commit a
  prompt version before changing it again, so that no version is lost (R-026).
- Record what each evaluation round showed and what was decided, in the PR
  and, for a design decision, in an ADR.
- Live evaluation runs still need approval first (see Cost), and their
  outputs go into `evidence/` with the checks under Testing and evidence.

## Secrets: check before every commit

Before every commit, run this check as a step of its own:

```bash
if git diff --cached -U0 | grep '^+' | grep -v '^+++' \
    | sed -E "s/(api[_-]?key[[:space:]]*=[[:space:]]*)['\"]offline-test-[A-Za-z0-9_-]*['\"]/\1''/g; s/['\"]offline-test-[A-Za-z0-9_-]*['\"]/''/g" \
    | grep -nE 'sk-[A-Za-z0-9_-]{10,}|hf_[A-Za-z0-9]{10,}|api[_-]?key\s*=\s*\S{8,}'; then
  echo "Secret check matched: do not commit." >&2
  false
fi
```

If it matches anything, **stop**: do not commit, and tell the user.

- **The check must block the commit.** Run it on its own, and commit only if
  it exits with status 0. Never pipe its output through another command
  (`tail`, `head`, `grep -c`) or follow it with `;`, because that hides its
  exit status. That is how a commit once went through despite a match (R-014).
- **Added lines only.** It scans the lines the commit adds. Context lines are
  not part of the commit's changes.
- **Test placeholders.** A fake key in tests must start with `offline-test-`
  (for example `'offline-test-key'`). The check removes quoted values with
  that prefix before matching. Every other match blocks, including a
  real-looking key on the same line as a placeholder.

Also:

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

## References

- Every academic or technical source cited in repository files is listed in
  `docs/references.md`, in UoEO Harvard format (Cite Them Right), with a
  "Cited in" column giving the file and section. The file has no verification
  columns or marks.
- A reference with a DOI gives it as `https://doi.org/<DOI>` and has no access
  date. Only web pages without a DOI end with "(Accessed: <date>)".
- Whenever a reference is added or changed, list it in the summary at the next
  STOP: the full reference, where it is cited, and what was checked (for
  example, the DOI resolves, the title and year match), so that the repository
  owner can review it before it is committed.
- Never invent a source, a page number or a DOI. If a detail cannot be
  confirmed, say so at the STOP and leave it out of the file, rather than
  marking it in the text.

## Reporting

- Keep replies short: at most about 10 lines of summary, then a list of what
  is needed from the repository owner. Put details in files (reports,
  evidence) and give their paths instead of pasting their contents.
- Do not paste large outputs (logs, JSON, test output) into replies; quote
  only the lines that matter.
- When checking large files, read only what is needed (search or read the
  relevant part) rather than the whole file.
- At a STOP, still list every decision or check needed from the repository
  owner, even if that makes the reply longer.
- The repository owner can ask for more detail at any time.

## Do not touch

- Never edit code under `archive/`. It is kept for reference only.

## Cost

Live API runs (OpenAI, OpenAlex) cost money. Never start one, including
`agent.main`, `agent.baseline`, `evaluation/run_comparison.py` or an
evaluation script that calls a model, without asking the user first. The
offline test suite (`tests/`) makes no API calls: `tests/conftest.py` blocks
network access and replaces the real keys.
