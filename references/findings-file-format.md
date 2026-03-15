# Findings File Format

Use this format when either condition is true:

- a rerun must work across sessions
- any issue has been settled as `accepted-default`, `resolved`, `deferred`, or `wont-fix`

Preferred base path:

1. `docs/temp/intent-guard/`
2. `docs/intent-guard/`
3. a user-specified path

## File Shape

Use one Markdown file per investigation or feature area.

Example:

```md
# Intent Guard Findings

- Scope: docs/planning/plans/evaluation-assignment-module-feature-brief.md
- Stage: pre-spec
- Last Reviewed: 2026-03-14

### IG-001 - Lifecycle rules disagree
- Severity: High
- Status: open
- Recommended Option: 2
- Scope: docs/planning/plans/evaluation-assignment-module-feature-brief.md, apps/backend/app/models/evaluations.py
- Last Reviewed: 2026-03-14

### IG-002 - Template eligibility is unclear
- Severity: Medium
- Status: accepted-default
- Recommended Option: 1
- Chosen Option: 1
- Decision Note: New assignments use active templates only.
- Verification State: verified
- Verification Note: Narrow rerun confirmed the updated brief and linked tasks align.
- Scope: docs/planning/plans/evaluation-assignment-module-feature-brief.md
- Last Reviewed: 2026-03-14
```

## Required Fields Per Finding

Always required:

- header in the form `### IG-001 - Title`
- `Severity`
- `Status`
- `Recommended Option`
- `Scope`
- `Last Reviewed`

Required when `Status` is `accepted-default`, `resolved`, `deferred`, or `wont-fix`:

- `Chosen Option`
- `Decision Note`
- `Verification State`
- `Verification Note`

Optional when `Status` is `open`:

- `Chosen Option`
- `Decision Note`
- `Verification State`
- `Verification Note`

## Allowed Status Values

- `open`
- `accepted-default`
- `resolved`
- `deferred`
- `wont-fix`

## Allowed Verification States

- `pending`
- `verified`

## Parser Contract

`compare_findings_state.py` stops with an error when the durable findings file is not trustworthy.

It rejects:

- duplicate issue IDs
- malformed issue headers
- unknown `Status` values
- unknown `Verification State` values
- missing always-required fields
- settled findings that omit the durable decision fields above

Keep the wording simple and stable so `compare_findings_state.py` can parse it reliably.

## Persistence Rule

- Update the findings file before ending the session if any issue is settled.
- Mark settled issues as `Verification State: pending` until a targeted rerun confirms the changed scope.
- Promote a settled issue to `Verification State: verified` only after that rerun succeeds.
- Reuse the same file on fresh-session reruns instead of creating a new report from scratch.
- Keep settled issues in the file even when they are no longer reported as open findings. That is what prevents relitigation.
- If a fix removed files or artifacts, capture that in `Verification Note` so a later rerun does not resurrect the issue just because the original surface disappeared.
