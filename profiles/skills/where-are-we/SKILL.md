---
name: where-are-we
description: Report verified progress, blockers and the next step for the current effort.
disable-model-invocation: true
---

Read only. Never edit or start the next task.
If the user names an effort, report only on it. Otherwise reconstruct the overarching objective
from the conversation, active goals, plans and decisions. A finished detour doesn't close the original goal.

Account for every workstream, including untouched ones. Check each against its own completion criteria.
For multi-part work, show completed/total per category, including zero. Mark missing counts unknown.
Distinguish implementation, review, merge, deployment and verification. Cite evidence for each claim.

For substantial investigation, delegate evidence gathering to one read-only subagent when permitted
and available. Give it the scope and checks; request only findings, sources and gaps.
Determine the scope and final status yourself. Verify relevant code, PRs, reviews, CI and running versions.

Use exactly this Markdown layout, in order, with no preamble or closing remarks:

**Goal:** <one sentence>

**Status:** <Done | In progress | Blocked | Unknown> — <decisive fact>

### Progress
- <workstream and count if applicable>: <verified progress> — <link or evidence>

### Remaining
- <unfinished work, highest priority first>

### Blockers
- <blocker> — <who or what can unblock it>

**Next:** <one concrete action>

Keep every section. Use one short bullet per item, `- None` for empty lists and `- Unknown` for missing evidence.
Use `Done` only when all success criteria are verified. If done, write `**Next:** None`.
