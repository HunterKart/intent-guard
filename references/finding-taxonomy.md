# Finding Taxonomy

Report the smallest set of findings that explains the real risk.

## Severity

| Severity | Meaning |
| --- | --- |
| High | Likely to cause wrong implementation, broken behavior, major rework, or clear repo-rule violation |
| Medium | Likely to cause confusion, inconsistency, or missed work if left unresolved |
| Low | Useful cleanup or quality improvement, but not likely to break execution |

## Categories

| Category | Use when |
| --- | --- |
| Intent Mismatch | Planned or implemented behavior no longer matches the brief or approved direction |
| Underspecification | Important behavior is missing or too vague to implement safely |
| Ambiguity | Multiple plausible interpretations exist |
| Contradiction | Two artifacts or signals disagree materially |
| Hidden Assumption | A required condition is being assumed but not established |
| Cross-Artifact Drift | Brief, spec, plan, tasks, contracts, code, or tests no longer line up |
| Repo Rule Drift | Constitution, AGENTS, or standards are being violated or ignored |
| Overengineering Risk | The solution path is becoming more complex than the problem requires |
| Weak Validation | Tests, checks, or acceptance coverage are insufficient for the claimed behavior |
| Implementation Drift | Current code or task direction is veering away from approved intent |
| Hallucination Risk | A model is likely to invent missing behavior or structure because guidance is too loose |

## Root Cause Rule

Prefer one root-cause finding over many symptom findings.

Bad:
- missing edge case
- missing validation
- missing task
- wrong contract

Good:
- the spec does not define update semantics clearly, which is causing contract, task, and validation drift

## Novelty and Suppression Rule

Suppress a finding when it is:

- already resolved in the current session
- already accepted as the approved default
- clearly out of scope
- a duplicate of a stronger root-cause finding
- a speculative preference with no evidence-backed risk

Re-open a previously settled and verified finding only when new evidence materially contradicts the earlier decision or implementation.

## Good Findings

Good findings are:
- specific
- evidence-backed
- easy to explain
- materially relevant
- actionable

## Noisy Findings

Avoid:
- stylistic opinions
- speculative optimizations
- duplicate restatements
- vague “consider improving” comments
- fix ideas presented as if they were findings
- requests for detail that the current stage does not need

## Rerun Rule

On rerun:

- keep prior settled and verified findings suppressed unless new evidence reopens them
- keep settled but unverified findings visible until a targeted verification rerun completes
- separate `still open` issues from `new issues`
- treat a reopened issue as distinct from a brand-new issue
- do not relitigate settled decisions without a concrete reason

## Remediation Direction Rule

Each finding may include a short “what needs to change” direction, but do not expand into full fix options unless the user asks for clarification or resolution mode.
