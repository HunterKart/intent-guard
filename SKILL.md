---
name: intent-guard
description: Investigate a task, feature, bug fix, spec, plan, task list, contract, or implementation for gaps, ambiguity, contradictions, hidden assumptions, repo-rule violations, likely hallucinations, unintended implementation paths, and rework risks before or during execution. Use when Codex needs a stronger, repo-aware analysis pass than ad-hoc prompting or `/speckit.analyze`, when a user asks to research before planning, when a plan may be underspecified, when implementation may drift from intent, or when findings need to be clarified, resolved interactively, and rechecked without redoing the full analysis from scratch.
---

# Intent Guard

Investigate first. Report only high-signal problems. Explain them in plain language. Help resolve them only after the findings are understood.

Use this skill in Plan Mode when available. In non-plan execution modes, still start with the same investigation pass before changing code.

## Reliability Contract

The goal is stable root-cause findings, not endless serial rediscovery.

Always:

- keep the first pass bounded
- treat `No material issues found` as a valid first-pass outcome when no candidate concern survives the self-check gate
- collapse symptom clusters into the smallest honest set of root-cause findings
- record settled decisions so fresh-session reruns do not relitigate them
- require a narrow verification rerun before a settled issue is treated as safely suppressed
- label rerun results as `Still open`, `New issues`, `Re-opened issues`, `Pending verification`, or `No material changes detected`
- keep clarification and resolution inside this same skill instead of handing findings off to another skill by default
- stop reruns when the durable findings file is malformed instead of guessing what it meant

Do not restart from scratch on rerun unless new evidence forces a broader pass.

## Operating Modes

Use one skill, four modes:

1. `Investigation`
   - Inspect repo truth, workflow artifacts, code, tests, and docs.
   - Use Context7 only when library or framework behavior materially affects the conclusion.
2. `Findings`
   - Report a short, ranked set of high-signal issues.
   - Consolidate symptoms into root causes.
3. `Clarification`
   - Explain selected findings in simpler terms.
   - List open questions if certainty is still missing.
4. `Resolution`
   - Propose up to 3 fix paths for chosen findings.
   - Recommend 1 and explain why it is the safest or simplest path.

Do not mix all four modes together by default. Start with `Investigation` and `Findings`.
Use `Clarification` and `Resolution` as optional follow-on modes inside the same skill, not as a separate skill boundary.
Do not move into `Clarification`, `Resolution`, or findings-file management during the first pass unless surviving findings or the rerun workflow actually require it.

## Default Flow

Follow this order:

1. Inspect repository truth first.
2. Detect the current stage of work.
3. Define the scope you are checking and the minimum surfaces that must be inspected for that stage.
4. Run the helper script if structural context collection will reduce guesswork.
5. Load only the references needed for that stage.
6. Investigate artifacts, implementation reality, and repo rules together.
7. Before reporting findings, state:
   - the stage
   - the scope
   - the surfaces you inspected
   - any remaining coverage gap that still blocks confidence
8. Apply the self-check gate to every candidate concern before deciding whether it is a finding, a plausible risk or open question, or a suppressed non-issue.
9. If one or more candidate findings survive the gate, report them in plain language.
10. If no candidate findings survive the gate, conclude `No material issues found` and stop the first pass instead of searching for more issues.
11. Only when findings remain, ask the user how to proceed:
   - approve recommended defaults
   - resolve issues interactively
   - defer for later
12. If the user chooses resolution, stay in this skill and move into `Clarification` or `Resolution`.
13. When any issue is settled, capture the decision before ending the session.
14. After decisions are made, advise a focused rerun that verifies the changed scope before treating the issue as fully suppressed.
15. On rerun, reuse current chat or session context first. If the rerun is in a fresh session or settled decisions already exist, use a findings file before widening repo inspection.

If a material ambiguity remains after investigation, do not guess. State the open question and recommend the best default option.

## Coverage and Stop Rule

Use [references/stage-playbook.md](references/stage-playbook.md) and [references/self-check-gate.md](references/self-check-gate.md).

Before the first findings pass, confirm that the minimum stage-relevant surfaces were inspected or explicitly call out the remaining gap.

After the first pass:

- if every candidate concern was suppressed by the self-check gate, conclude `No material issues found` and stop
- allow one scope expansion when concrete new evidence points to a broader root cause
- keep that expansion narrow and justified
- do not keep widening scope just because another possible concern exists

If the wider pass still leaves a material ambiguity, stop and report the open question instead of continuing to hunt for more issues.

## Stage Detection

Use [references/stage-playbook.md](references/stage-playbook.md).

Prefer these stages:

- `pre-spec`
- `post-spec` for `post-spec / pre-plan`
- `post-plan` for `post-plan / pre-tasks`
- `post-tasks` for `post-tasks / pre-implementation`
- `implementation-readiness`
- `implementation-review`

Infer the stage from repo state when possible instead of asking immediately.

## Repo Inspection

Use [references/repo-inspection.md](references/repo-inspection.md).

Inspect in this order:

- constitution or equivalent repo principles
- `AGENTS.md` and scoped guides
- README and setup docs
- workflow folders such as `.specify/`, `specs/`, `agent-os/`, `bmad/`
- relevant planning docs and feature artifacts
- code, tests, and contracts only where they materially affect the current stage

Prefer the repo's current truth over generic workflow advice.
If the scope is a single artifact or file, still include the top-level governance docs and any sibling planning artifacts needed to make that file interpretable.

## Context7 Rule

Use Context7 when both conditions are true:

- the issue depends on current library, framework, tool, or dependency behavior
- local repo evidence is not enough to resolve it safely

Do not call Context7 for issues that are fully answerable from repo files, existing code, or the approved plan.

## Findings Rule

Use [references/finding-taxonomy.md](references/finding-taxonomy.md).
Apply the self-check gate in [references/self-check-gate.md](references/self-check-gate.md) before showing findings.

Report only issues that materially affect:

- correctness
- intended behavior
- implementation clarity
- maintainability
- repo-rule compliance
- testability
- rework risk

Avoid low-value advice, speculative optimization, or repeated restatements of the same root problem.
Treat already-handled or insufficiently supported concerns as suppressed non-findings rather than reportable issues.
Suppress issues that are already settled and verified, or clearly out of scope, unless new evidence reopens them.
Treat settled-but-unverified issues as pending verification rather than fully suppressed.

## Output Rule

Use [references/output-template.md](references/output-template.md).
Use [references/resolution-loop.md](references/resolution-loop.md) only when the user wants to move from surviving findings into decisions.
Use [references/rerun-strategy.md](references/rerun-strategy.md) when rechecking after fixes or approved defaults.
Use [references/findings-file-format.md](references/findings-file-format.md) when decisions need cross-session memory.

The default report must be:

- short
- findings-first
- plain language
- easy to scan
- easy to act on
- explicit about stage, scope, inspected surfaces, and any remaining coverage gap

Do not write a research dump unless the user explicitly asks for one.
Do not hide fix options inside prose. If resolution is requested, always show 3 numbered options when the issue can reasonably support them.

## Helper Script

Use `scripts/collect_analysis_context.py` when you need deterministic structural context such as:

- detected workflow systems
- artifact inventory
- section heading presence
- requirement or task identifier extraction
- obvious missing artifacts for the current stage
- a shortlist of files worth reading

The script gathers structure. It does not perform semantic reasoning.
Use its coverage output to decide whether the first pass is complete enough to stop.
The CLI accepts the verbose stage aliases above, but normalizes them to the canonical stage tokens in its output.
When the scope is outside the active repo, the helper should use the scope's own git root when present, or standalone directory mode when no git root exists.
For `implementation-review`, treat the scoped artifact itself as valid artifact coverage when it is the approved doc under review, even if it is not named `spec.md` or `plan.md`.

Use `scripts/compare_findings_state.py` when you need to:

- compare current findings to a prior findings file
- reuse prior decisions on rerun without redoing the full analysis
- suppress already resolved issues on rerun
- detect genuinely new issues
- detect issues that were previously resolved but are now re-opened
- keep reruns narrow and context-aware
- avoid relitigating settled issues in a fresh session
- distinguish pending-verification issues from verified-fixed issues

If the findings file is malformed, duplicated, or missing required durable fields, stop and fix the file before trusting the rerun result.

## Clarification and Resolution

Only enter these modes after the initial findings pass or when the user explicitly asks.

Treat them as continuation modes of the same investigation, not a handoff.
Keep the first findings pass short, then use [references/resolution-loop.md](references/resolution-loop.md) and [references/output-template.md](references/output-template.md) for the detailed decision and option structure.

When the user approves defaults, record that as an accepted decision rather than leaving the issue open.

For persisted cross-session memory, use the findings file format in [references/findings-file-format.md](references/findings-file-format.md).
Prefer current chat or session context as the first rerun memory source inside the same session.
When a rerun happens in a fresh session, or when any issue has already been settled, a findings file becomes required rather than optional.
Do not treat a settled issue as safely suppressed until the findings file records a successful narrow verification rerun.

## SpecKit Fit

This skill is a companion to `/speckit.analyze`, not a hard wrapper.

Use it:

- before `/speckit.specify`
- after `spec.md`
- after `plan.md`
- after `tasks.md`
- instead of `/speckit.analyze` when a broader repo-aware pass is needed
- after `/speckit.analyze` when a second, more holistic pass is needed

Do not assume the command and the skill are automatically coupled.

On reruns, do not redo the entire investigation by default. Reuse the current chat or session context first, then any provided findings file, then expand scope only if new evidence requires it.

## Examples

Use [references/scenario-examples.md](references/scenario-examples.md) for representative cases:

- brief-only feature analysis
- ambiguity after spec writing
- hidden decisions after planning
- task drift before implementation
- implementation-readiness review
- lightweight bug-fix investigation

Load only the examples that match the current task.
