# Repo Inspection

Inspect repo truth before deciding what is wrong.

## Check Order

1. Constitution or equivalent principles
2. `AGENTS.md` and scoped guides
3. README and setup docs
4. Workflow folders and planning systems
5. Relevant feature artifacts
6. Relevant code, contracts, and tests

When the requested scope is a single file or artifact, do not treat that item as self-sufficient by default. Still surface the top-level governance docs and any sibling planning artifacts needed to interpret it.
If that scoped file is itself the approved artifact under review, count it as artifact coverage instead of pretending the artifact is missing.

## Signals to Look For

| Signal | Why it matters |
| --- | --- |
| constitution or standards docs | Defines non-negotiable rules |
| `AGENTS.md` or scoped guides | Defines repo-specific workflow and guardrails |
| `.specify/`, `specs/` | Indicates a spec-driven workflow |
| `agent-os/` | Indicates a lightweight shaping/context workflow |
| `bmad/` or similar | Indicates another structured planning system |
| CI, lint, test, build commands | Defines real validation expectations |
| migrations, contracts, monorepo layout | Increases blast radius and analysis depth |

## Workflow Adaptation

- If the repo uses `.specify`, read the relevant feature artifacts and templates.
- If the repo uses AgentOS, inspect the standards and planning structure before drawing conclusions.
- If the repo uses another formal workflow, respect that system instead of forcing Speckit assumptions.
- If the repo has no formal workflow system, fall back to generic artifact categories.

## When to Inspect Code

Inspect code when:
- current behavior could invalidate a planning assumption
- the issue mentions drift, weak implementation, or hallucinated behavior
- the stage is `implementation-readiness` or `implementation-review`
- an artifact claims behavior that may already exist or already be contradicted

## When to Use Context7

Use Context7 when:
- library or framework behavior materially affects the analysis
- repo evidence is not enough to resolve the question safely
- the issue involves dependency usage, APIs, framework conventions, or external tool behavior

Do not use Context7 as a default substitute for repo inspection.
