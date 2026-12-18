# Changelog

All notable changes to this project are recorded in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Entries under **Unreleased** are individual development after the Group B
submission; see the [README](README.md#provenance-and-individual-development)
for provenance.

## [Unreleased]

### Added

- Added group-phase human annotations (created before `group-submission`) that
  were previously missing from the repository: anonymised screening and planner
  workbooks in `evaluation/data/human_annotations/`, with a
  README covering provenance, rubrics and protocol (R-013). `.gitignore` excludes
  the raw exports in `annotations_inbox/`. ([PR #4](https://github.com/natinat/ia_individual_submission/pull/4))
- Change-tracking and development records: this changelog, Architecture
  Decision Records in `docs/decisions/` (ADR-001), a remediation log in
  `docs/remediation_log.md`, a committed `evidence/` folder with baseline test
  output for the `group-submission` tag (325 passed), a pull request template,
  `CLAUDE.md` working conventions, and README sections on provenance and
  development records.

### Changed

- R-013 remediation entry marked Fixed, with post-merge test evidence
  (`evidence/tests/2026-12-18_06f3638_pytest.txt`, 330 passed).
  ([PR #5](https://github.com/natinat/ia_individual_submission/pull/5))
- `.gitignore` keeps log files under `evidence/` tracked
  (`!evidence/**/*.log`), so that test and run outputs can be cited. The
  `reports/` folder and `.env*` files stay ignored.
- `.env.example` now states that it must only contain placeholder values.
- `CLAUDE.md`: pull request conventions (PR number recorded before handing a PR over
  for merging), and the R-008 and R-010 remediation entries marked Fixed.
  ([PR #3](https://github.com/natinat/ia_individual_submission/pull/3))

### Fixed

- R-008: `requirements.txt` now lists pytest and bounds the OpenAI SDK to the
  tested major version (`openai>=3.0,<4`), and `requirements-lock.txt`
  records the exact package versions from a passing test run (Python 3.12.16,
  macOS arm64) for exact reproduction. ([PR #2](https://github.com/natinat/ia_individual_submission/pull/2))
- R-010: the Python version requirement is stated consistently (3.10+
  required, 3.12 tested) and enforced: `agent/__init__.py` raises a clear
  error on Python older than 3.10, `.python-version` names 3.12, and the
  README setup creates the environment with `python3.12`. ([PR #2](https://github.com/natinat/ia_individual_submission/pull/2))

## [group-submission]

Group B baseline: the code as submitted for the group assignment, and the
starting point of individual development
([tag `group-submission`](https://github.com/natinat/ia_individual_submission/tree/group-submission)).

[Unreleased]: https://github.com/natinat/ia_individual_submission/compare/group-submission...main
[group-submission]: https://github.com/natinat/ia_individual_submission/tree/group-submission
