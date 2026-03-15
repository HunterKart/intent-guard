# Scenario Examples

Use only the examples that match the current task and stage.

## 1. Brief-only feature request

| Item | Value |
| --- | --- |
| Stage | `pre-spec` |
| Typical issue | Hidden scope and vague success criteria |
| Good finding | “The request says what to build, but not what success looks like. That leaves too much room for guessing.” |
| Next step | Clarify outcomes before writing the spec |

## 2. Spec exists, but is too vague

| Item | Value |
| --- | --- |
| Stage | `post-spec / pre-plan` |
| Typical issue | Ambiguous behavior and missing edge cases |
| Good finding | “The spec defines the happy path, but update behavior is still open to interpretation.” |
| Next step | Tighten the spec before planning |

## 3. Plan hides key decisions

| Item | Value |
| --- | --- |
| Stage | `post-plan / pre-tasks` |
| Typical issue | The plan names workstreams but leaves contracts or constraints undefined |
| Good finding | “The plan assumes the API shape is obvious, but it never defines it. Tasks will drift if this stays open.” |
| Next step | Resolve the hidden decision before generating tasks |

## 4. Tasks drift from plan

| Item | Value |
| --- | --- |
| Stage | `post-tasks / pre-implementation` |
| Typical issue | Tasks add unplanned behavior or miss required coverage |
| Good finding | “The tasks introduce behavior that is not in the plan, while missing a required validation path.” |
| Next step | Reconcile tasks with the approved plan before implementation |

## 5. Code already drifts from intent

| Item | Value |
| --- | --- |
| Stage | `implementation-review` |
| Typical issue | Code or tests contradict approved artifacts |
| Good finding | “The code now simulates a save, but the plan assumed real persistence. That mismatch will confuse future work.” |
| Next step | Decide whether to update the plan or change the implementation |

## 5b. Scoped artifact review

| Item | Value |
| --- | --- |
| Stage | `implementation-review` |
| Typical issue | The scoped brief, analysis note, or approved doc is the artifact under review, but it is not named `spec.md` or `plan.md` |
| Good follow-up | “The scoped artifact itself counts as approved artifact coverage here, so the review can stay bounded to this doc plus the linked code and tests.” |
| Next step | Keep the pass narrow unless repo evidence shows the artifact is missing a required sibling |

## 6. Small bug fix

| Item | Value |
| --- | --- |
| Stage | `implementation-readiness` |
| Typical issue | Over-analysis for a local change |
| Good finding | “This is a local bug fix with an existing pattern nearby. A lightweight pass is enough.” |
| Next step | Keep the analysis short and move to the fix |

## 7. Rework loop prevention

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | Multiple rounds of finding symptoms instead of root cause |
| Good finding | “Several issues trace back to one unresolved decision about state handling. Fixing that root issue should remove the downstream churn.” |
| Next step | Resolve the root cause before chasing the smaller findings |

## 8. Interactive resolution

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | The user wants to shape the fix instead of accepting defaults silently |
| Good follow-up | “There are 3 honest ways to resolve this. Here is the safest default and the main tradeoff.” |
| Next step | Work the finding one issue at a time and capture the decision |

## 9. Approve-defaults flow

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | Several findings are clear enough to settle quickly |
| Good follow-up | “I recommend accepting the default for IG-001 and IG-003, recording them in the findings file, then rerunning against the updated brief only.” |
| Next step | Mark the approved defaults, persist them if a fresh-session rerun is possible, and run a narrow recheck |

## 10. Narrow rerun

| Item | Value |
| --- | --- |
| Stage | Any rerun |
| Typical issue | The user updated one artifact and does not need a full fresh analysis |
| Good follow-up | “Using the prior findings file, I rechecked the updated brief and its linked analysis doc only. Two issues remain open and no new ones appeared.” |
| Next step | Keep scope limited unless a shared rule or contract was changed |

## 11. Re-opened issue

| Item | Value |
| --- | --- |
| Stage | Any rerun |
| Typical issue | A previously settled issue is contradicted by a later change |
| Good follow-up | “This issue was previously settled, but the new backend rule reintroduces the same conflict, so it needs another decision.” |
| Next step | Treat it as re-opened, not brand new |

## 13. Fresh-session rerun without memory

| Item | Value |
| --- | --- |
| Stage | Any rerun |
| Typical issue | A new session starts re-analyzing without the durable findings record needed to suppress settled issues |
| Good follow-up | “This rerun is in a fresh session and prior decisions exist, so it needs the findings file before broad re-analysis.” |
| Next step | Load or create the findings file, then rerun narrowly |

## 12. Overthinking suppressed

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | The model starts inventing future concerns or style preferences |
| Good follow-up | “That is a possible preference, but it is not a real blocker for this stage, so it should stay out of the report.” |
| Next step | Keep only evidence-backed, stage-relevant findings |

## 14. Clean first pass

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | The checked scope is coherent and no candidate concern survives the self-check gate |
| Good follow-up | “No material issues found. I checked the stage, scope, and required surfaces, and nothing here needs another decision before proceeding.” |
| Next step | Stop the first pass cleanly and proceed without moving into issue-management |

## 15. Already handled concern suppressed

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | A possible concern is already sufficiently handled in the scoped artifact, code, or prior approved decision |
| Good follow-up | “This looked like a missing rule at first, but the scoped plan already defines it clearly, so it should not be re-raised.” |
| Next step | Suppress the concern and keep the report focused on unresolved material issues only |

## 16. Weak concern filtered, then stop

| Item | Value |
| --- | --- |
| Stage | Any |
| Typical issue | A concern sounds plausible but lacks evidence, materiality, or stage fit after inspection |
| Good follow-up | “That is not well-supported by the checked scope, so it should stay out of the report. No material issues found.” |
| Next step | Stop instead of widening scope just to keep looking for issues |
