# Architecture Decision Records

An Architecture Decision Record (ADR) is a short document that records one
significant design decision: the situation that required it, the option chosen,
the alternatives that were rejected and why, and the consequences that follow.
ADRs are kept with the code so that the reasoning behind the design survives
later changes, and so that a reader can see when and why the design changed
(Nygard, 2011).

## When to write one

Write an ADR for a significant design decision: one that changes the agent's
architecture, its control flow, an interface between components, the
evaluation method, or how the project is developed and evidenced. Routine
changes such as bug fixes, refactoring and test additions do not need an ADR;
record them in [CHANGELOG.md](../../CHANGELOG.md) and, where relevant, in the
[remediation log](../remediation_log.md).

An accepted ADR is not edited to reverse its decision. Write a new ADR and mark
the old one "Superseded by ADR-NNN".

Any other change to an accepted ADR is recorded in its "Amendment history"
section at the end: the date, what changed, why, and the pull request.

## Naming

`ADR-NNN-short-title.md`, numbered in sequence with three digits and a short
hyphenated title, for example `ADR-002-assessment-budget-reserve.md`. Start
from [template.md](template.md).

## Index

| ID | Title | Status | Date |
|----|-------|--------|------|
| [ADR-001](ADR-001-change-tracking.md) | Change tracking and development records | Accepted | 2026-12-17 |
| [ADR-002](ADR-002-assessment-budget-reserve.md) | Reserve budget for the final assessment | Accepted | 2026-12-18 |
| [ADR-003](ADR-003-experiment-plan.md) | Experiment plan for comparing the adaptive agent with the fixed-search baseline | Accepted | 2026-12-19 |
| [ADR-004](ADR-004-report-verifier.md) | Deterministic report verifier and HTML report for both systems | Accepted | 2026-12-19 |
| [ADR-005](ADR-005-model-change.md) | Replace the deprecated gpt-4o-mini with gpt-6-luna | Accepted | 2026-12-19 |
| [ADR-006](ADR-006-three-level-sufficiency.md) | Three-level evidence sufficiency for both systems | Accepted | 2026-12-19 |

## References

Nygard, M. (2011) *Documenting architecture decisions*. Available at:
https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
(Accessed: 17 December 2026).
