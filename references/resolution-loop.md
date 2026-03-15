# Resolution Loop

Use this after the initial findings pass.
Use it only when that first pass produced surviving findings.

This is a continuation reference for `intent-guard`, not a separate helper-skill workflow.
Do not use it for a clean first pass that already concluded `No material issues found`.

## Default Next Question

Ask the user to choose one path:

- approve the recommended defaults
- resolve the findings interactively
- defer for later

Do not silently move from findings into fixes.

## Approve Defaults Path

Use this when the findings are clear and the recommended options are low-risk.

1. List the findings that need a decision.
2. Show the recommended option for each one.
3. Ask for approval of those defaults as a set when that is practical.
4. Record approved items as `accepted-default`.
5. If the session may end or a fresh-session rerun is likely, write or update the findings file immediately.
6. Mark the issue as pending verification until a focused rerun confirms the changed scope.
7. Recommend that focused rerun after the changes or brief updates are made.

## Interactive Path

Use this when the user wants to shape decisions directly or when one decision affects several downstream artifacts.

Work one finding at a time:

1. Restate the issue in simple terms.
2. Explain why it matters.
3. Show 3 clearly separated options when the issue honestly supports 3 distinct choices.
4. Recommend 1 option.
5. Capture the user's choice and short decision note.
6. When the choice settles the issue, persist it before moving on if cross-session continuity may be needed.
7. Keep the issue pending verification until a narrow rerun confirms the changed scope.
8. Move to the next finding only after the current one is settled or deferred.

If only 2 honest options exist, say so plainly instead of inventing a fake third path.

## Decision Capture Rule

When a decision is made, capture:

- issue ID
- chosen option
- status
- short note
- scope

Use the findings file format whenever the decision should survive beyond the current chat.
If any issue becomes `accepted-default`, `resolved`, `deferred`, or `wont-fix`, treat that decision as durable and persist it before a fresh-session rerun.
Do not treat the issue as fully suppressed until the findings file shows successful verification.

## After Decisions

Do not rerun the full analysis by default.

Instead:

1. summarize what was accepted, resolved, or deferred
2. identify the changed files or artifacts
3. state whether the next rerun can stay in-session or now requires a findings file
4. identify which settled items are still pending verification
5. recommend a narrow rerun against that scope

Use [rerun-strategy.md](rerun-strategy.md) for the next pass.
