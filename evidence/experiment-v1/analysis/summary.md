# Experiment analysis

**Outcome: no demonstrated benefit.**

## Primary measure: citation recall (human, pooled)

| System | Full | Reviewed | Citation recall | 95% Wilson interval |
|---|---|---|---|---|
| adaptive | 12 | 20 | 60.0% | 38.7% to 78.1% |
| baseline | 18 | 20 | 90.0% | 69.9% to 97.2% |

Difference (adaptive minus baseline): -30.0 percentage points; 95% Newcombe interval -52.5 to -2.9.

## Decision rule

| Condition | Value | Met |
|---|---|---|
| Recall at least 5 points higher | -30.0 points | False |
| Citation precision not lower (LLM judge) | adaptive 99.7%, baseline 99.5% | True |
| No integrity failures | 0 failure(s) | True |
| Higher on at least 3 questions | 0 | False |

## Per question

| Question | Adaptive | Baseline | Adaptive higher |
|---|---|---|---|
| Q1 | 2/5 | 4/5 | False |
| Q2 | 3/5 | 4/5 | False |
| Q3 | 3/5 | 5/5 | False |
| Q4 | 4/5 | 5/5 | False |

Missing statement types (recorded, not substituted): contradictions 8.

## LLM judge against the human labels

- Claim support: agreement 80.0% on 40 statements; Cohen's kappa 0.37
- Sufficiency: agreement 100.0% on 8 decisions
- Citation relevance: 11 single-citation statements; 28 multi-citation statements unvalidated
