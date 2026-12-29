# ADR-001: Change tracking and development records

## Status

Accepted

## Date

2026-12-17

## Context

This repository began as the Group B group submission and is now being
developed individually for a new assignment. The assignment requires evidence
of development progress, documented remediation of issues found in testing,
evidence of execution and testing, a README, and acknowledgement of sources.
The group work and the individual work therefore have to be clearly
separable, and each change has to be traceable to its reason and its test
evidence. Run and comparison outputs were previously written only to the
git-ignored `reports/` folder, so they were not kept as evidence (R-003).

## Decision

- Tag the submitted group code as `group-submission` (commit `32caa6e`).
  Everything after the tag is individual development.
- Make every change on its own branch (`feature/`, `fix/`, `docs/`) and merge
  it into `main` through a pull request with a merge commit, using
  `.github/pull_request_template.md`.
- Record every change in `CHANGELOG.md` (Keep a Changelog format).
- Record significant design decisions as ADRs in `docs/decisions/`.
- Record issues found in testing, review or feedback, with their cause, fix
  and verification, in `docs/remediation_log.md`.
- Commit selected test, run and comparison outputs to `evidence/`, named
  `<YYYY-MM-DD>_<short-sha>_<kind>`, after checking them for credentials.

## Alternatives considered

- **A single history section in the README.** *Rejected because* it would mix
  design reasoning, issue tracking and test results in one growing section, it
  could not link each change to its commit and evidence, and the README would
  become hard to use as a guide to running the code.
- **Separate repositories for the group and individual work.** *Rejected
  because* it breaks the shared git history that shows how the individual work
  builds on the group code, and it duplicates the code. A tag marks the same
  boundary within one history.

## Consequences

**Positive**

- The group and individual contributions can be told apart with
  `git log group-submission..main` and the compare link in the changelog.
- Each change links to its reason (ADR or remediation entry) and its test
  evidence.
- Evidence is version-controlled and tied to the commit that produced it.

**Negative**

- Each change needs more documentation work: a branch, a pull request, a
  changelog entry and sometimes an ADR.
- Committed evidence can leak credentials or personal details, so it needs a
  check before every commit (see `evidence/README.md`).

## Validation

- Tag `group-submission` points to `32caa6e`.
- `evidence/tests/2026-12-17_32caa6e_pytest.txt` and `.xml`: 325 passed at the
  tagged state.
- Remediation entry R-003 is fixed by the `evidence/` folder.

## References

Lacan, O. (no date) *Keep a Changelog 1.1.0*. Available at:
https://keepachangelog.com/en/1.1.0/ (Accessed: 17 December 2026).

Nygard, M. (2011) *Documenting architecture decisions*. Available at:
https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
(Accessed: 17 December 2026).

🤖 The above documentation was generated with Claude Code with the repository owner's input, review and edits