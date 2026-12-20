# Experiment analysis

**DRY RUN: not experiment data.** A pipeline check only.

**Outcome: not determined.**

## Primary measure: citation recall (human, pooled)

| System | Full | Reviewed | Citation recall | 95% Wilson interval |
|---|---|---|---|---|
| adaptive | 5 | 5 | 100.0% | 56.6% to 100.0% |
| baseline | 5 | 5 | 100.0% | 56.6% to 100.0% |

Difference (adaptive minus baseline): 0.0 percentage points; 95% Newcombe interval -43.4 to 43.4.

## Decision rule

| Condition | Value | Met |
|---|---|---|
| Recall at least 5 points higher | 0.0 points | False |
| Citation precision not lower (LLM judge) | adaptive n/a, baseline n/a | None |
| No integrity failures | 0 failure(s) | True |
| Higher on at least 3 questions | 0 | False |

## Per question

| Question | Adaptive | Baseline | Adaptive higher |
|---|---|---|---|
| Q1 | 5/5 | 5/5 | False |

Missing statement types (recorded, not substituted): contradictions 2.

## LLM judge against the human labels

- Claim support: agreement 70.0% on 10 statements; Cohen's kappa 0.00
- Sufficiency: agreement 0.0% on 2 decisions
- Citation relevance: 1 single-citation statements; 9 multi-citation statements unvalidated
