# Stage Playbook

Match the investigation depth to the current stage. Do not load everything by default.

## 1. Pre-Spec

Use when there is a brief, bug report, or user request but no formal spec yet.

Inspect:
- repo rules
- nearby code
- current behavior
- existing docs and planning notes

Look for:
- hidden scope
- assumptions not supported by code or docs
- missing success criteria
- missing constraints
- likely drift between user intent and what a model would guess

Minimum coverage:
- governance docs
- the user request or brief
- the most relevant nearby code or docs if current behavior matters

## 2. Post-Spec / Pre-Plan (`post-spec`)

Use when `spec.md` or an equivalent feature spec exists.

Inspect:
- brief
- spec
- repo rules
- relevant current code

Look for:
- ambiguity
- contradictions
- missing edge cases
- vague requirements
- behavior that will force implementation guesswork

Minimum coverage:
- governance docs
- the brief
- `spec.md`
- relevant current code when the spec claims behavior that may already exist

## 3. Post-Plan / Pre-Tasks (`post-plan`)

Use when a plan exists but tasks do not yet fully pin execution.

Inspect:
- spec
- plan
- repo rules
- relevant interfaces and code

Look for:
- hidden implementation decisions
- missing interfaces or contracts
- vague sequencing
- missing validation or rollout thinking
- overengineering risk

Minimum coverage:
- governance docs
- `spec.md`
- `plan.md`
- relevant interfaces or code touched by the plan

## 4. Post-Tasks / Pre-Implementation (`post-tasks`)

Use when task breakdown exists and implementation is about to begin.

Inspect:
- spec
- plan
- tasks
- contracts
- current code

Look for:
- task drift
- missing traceability
- unsupported tasks
- tasks that imply behavior absent from the plan
- tasks that leave critical work unspecified

Minimum coverage:
- governance docs
- `spec.md`
- `plan.md`
- `tasks.md`
- contracts or code when tasks depend on existing interfaces

## 5. Implementation-Readiness

Use when the user wants to know whether the current planning package is safe to execute.

Inspect:
- full artifact set
- current repo structure
- relevant code and tests

Look for:
- unresolved blockers
- missing contracts or migrations
- missing test strategy
- repo-rule conflicts
- likely rework loops

Minimum coverage:
- governance docs
- the full planning artifact set
- relevant code, contracts, and tests
- any deployment or validation docs the plan depends on

## 6. Implementation-Review

Use when code exists and may already have drifted from intent.

Inspect:
- approved artifacts
- code
- tests
- docs

Look for:
- intent mismatch
- unplanned complexity
- repo-rule violations
- weak validation
- UI or API behavior that exceeds or contradicts the approved direction

Minimum coverage:
- governance docs
- approved artifacts, including the scoped artifact under review when that is the approved doc
- code
- tests
- any docs or contracts the implementation claims to satisfy

## Escalation Rule

Escalate to a broader pass when:
- multiple artifacts disagree
- the same issue appears in several places
- code reality invalidates a planning assumption
- framework behavior is unclear and depends on external docs

Stop after one evidence-backed widening unless the user changes scope or the new evidence clearly redefines the root cause.
