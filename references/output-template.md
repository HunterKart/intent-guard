# Output Template

Keep the first report short, plain, and easy to scan.
Use this as a formatting reference inside `intent-guard`, not as a separate workflow boundary.

## Default Report Shape

Choose one first-pass outcome:
- surviving findings
- `No material issues found`

### Investigation summary

Start with 1 or 2 lines that state:
- stage
- scope
- inspected surfaces
- any remaining coverage gap that still limits confidence

### Findings

List the highest-signal findings first. Keep each one short.

Recommended pattern:
- `High` — short problem statement
- what this means in practice

### What needs to be fixed

Summarize the concrete areas that need to change.

Use direct wording such as:
- define update behavior clearly
- remove the conflicting rule
- add missing task coverage
- verify the framework behavior before deciding

### Decision needed

After the findings, ask the user how to proceed:

- approve the recommended defaults
- resolve the findings interactively
- defer for later

Skip this section when the first pass concludes `No material issues found`.

### Open questions

Only include questions that materially block safe execution.

For each question:
- state the uncertainty
- give the recommended default option

### Suggested next step

Tell the user the best immediate move:
- clarify
- revise artifacts
- run a deeper pass
- inspect code
- verify external docs
- create or update the findings file when cross-session continuity is now required
- run the narrow verification rerun before treating a settled issue as fully suppressed

### No material issues found

Use this when every candidate concern was suppressed by the self-check gate.

Recommended pattern:
- `No material issues found`
- any remaining coverage gap that still limits confidence, if one exists
- the best immediate next step, usually to proceed without moving into issue-management

## Resolution Mode

When the user wants to resolve a finding, always show the options clearly:

### Issue

State the finding in simple terms.

### Simple explanation

Explain why it matters in practice.

### Option 1

### Option 2

### Option 3

Show 3 real options when the issue honestly supports them.
If only 2 distinct options exist, say that plainly instead of padding the list.

### Recommended option

State the best default.

### Why this is the best default

Keep this practical and short.

### Tradeoff to know

Call out the main downside or constraint.

## Rerun Report Shape

On rerun, do not restate the whole earlier report unless the user asks.

If the rerun is in a fresh session, say which findings file you used. If a fresh-session rerun has no findings file and settled decisions exist, stop and say that the rerun needs the findings file first.

Use these buckets:

### Still open

### New issues

### Re-opened issues

### Pending verification

### No material changes detected

When nothing material changed, say so directly instead of rebuilding the earlier report.

## Plain-Language Rule

Prefer:
- “this leaves the implementation open to guessing”
- “these two documents disagree”
- “the plan still hides a key decision”
- “the code already behaves differently from the plan”

Avoid:
- dense jargon
- abstract architecture language
- unexplained acronyms
- long paragraphs full of caveats

## Brevity Rule

Default to the smallest useful report:
- a few strong findings
- not every possible nit
- no research dump unless the user asks
- no duplicate findings that restate the same root cause
- no rebuilt "fresh" report when a rerun can stay narrow
