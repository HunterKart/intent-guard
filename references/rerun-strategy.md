# Rerun Strategy

Reruns should be incremental by default.

## Context Reuse Order

Use this order on rerun:

1. current chat or session context, if the rerun stays in the same session
2. prior findings file, when the rerun is in a fresh session or settled decisions already exist
3. user-provided files, directories, or changed scope
4. targeted repo inspection for changed or directly impacted surfaces

Do not restart with a full repo sweep unless the user asks or new evidence forces it.

## Scope Rule

Start from the last known scope and keep the rerun narrow.

Only widen scope when:

- a changed file affects another artifact or contract
- a prior accepted decision is contradicted
- a newly found issue points to a broader root cause
- the requested fix changed a shared dependency or interface

Allow one evidence-backed scope widening per rerun. If another widening seems necessary, stop and explain the new open question instead of continuing the loop.

## Rerun Output Buckets

Use these buckets when reporting rerun results:

- `Still open`
- `New issues`
- `Re-opened issues`
- `Pending verification`
- `No material changes detected`

If nothing material changed, say so directly instead of rebuilding the earlier report.

## Findings Memory Rule

Within the same session, prefer session memory first.

Use a findings file when either condition is true:

- the rerun happens in a fresh session
- any issue has already been settled as `accepted-default`, `resolved`, `deferred`, or `wont-fix`

If those conditions apply and no findings file exists yet, create or request one before broad re-analysis.

On rerun:

- keep unresolved issues visible
- keep settled but unverified issues visible as pending verification
- suppress only verified settled issues unless contradictory evidence reopens them
