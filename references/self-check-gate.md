# Self-Check Gate

Run this gate before showing findings.

## Candidate Triage

For each candidate concern, decide only one outcome:

- `Finding` when the concern is evidence-backed, material, stage-relevant, and not already sufficiently handled
- `Plausible risk` or `Open question` only when uncertainty still materially limits confidence after the checked scope
- `Suppress` when the concern is already sufficiently handled in the current scope, insufficiently supported, non-material, duplicated, or outside the current stage

## Keep a Finding Only If All Checks Pass

1. Coverage
   The minimum stage-relevant surfaces were inspected, or the remaining gap is stated explicitly before drawing conclusions.
2. Evidence
   The finding is backed by repo files, tool output, current code, or verified docs.
3. Materiality
   The finding affects correctness, intended behavior, implementation clarity, maintainability, validation, or repo rules.
4. Stage fit
   The finding matters for the current stage instead of a later hypothetical stage.
5. Root cause
   The finding is a root cause or a high-signal consequence, not a minor symptom.
6. Novelty
   The finding is not already settled and verified, clearly out of scope, or a duplicate of another finding.
7. Practical value
   The finding helps the user avoid real drift, rework, or confusion.

If any check fails, suppress the finding.

## Anti-Overthinking Rules

Suppress findings that are only:

- a different design preference
- a hypothetical future concern with no current evidence
- a style opinion dressed up as a risk
- a weaker restatement of a stronger finding
- a demand for detail that the current stage does not need

Also suppress:

- a new report that ignores a settled prior decision without contradictory evidence
- a new report that treats a verified settled issue as open again without contradictory evidence
- a concern that is already sufficiently handled within the current scope and does not need another decision
- a late symptom that is already explained by an earlier root-cause finding
- a fresh-session rerun that lacks the findings file needed to preserve settled issues

## Final Review Before Responding

Ask:

- Did I inspect the minimum surfaces for this stage, or explicitly say what is still missing?
- Is this a real problem or just another possible approach?
- Would this change what gets built, how safely it gets built, or how easily it can be reviewed?
- Did I already cover this under a stronger root-cause finding?
- Did the user already settle this in the current session?
- Is this rerun trying to relitigate something that should have been carried forward from a findings file?
- Is this issue actually verified-fixed, or only settled pending a narrow rerun?
- Is this concern already sufficiently handled in the current scope?

If the answer is no, leave it out.

## Stop Rule

After the initial findings pass:

- if every candidate concern was suppressed, conclude `No material issues found` and stop
- allow one narrow scope expansion when concrete evidence points to a broader root cause
- state why the expansion is needed
- stop after that expansion unless the user changes scope

Do not keep widening the investigation just because more hypothetical issues might exist.
