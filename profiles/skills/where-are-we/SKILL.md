---
name: where-are-we
description: Report verified progress, blockers and the next step for the current effort.
disable-model-invocation: true
---

Read only. Check progress against the active goal and its success criteria when available.
If the user names a different effort or no goal is available, use the named effort or current task.
Verify relevant code, PRs, reviews, CI and running versions. Never edit or start the next task.

Use exactly this Markdown layout, in order, with no preamble or closing remarks:

**Goal:** <one sentence>

**Status:** <Done | In progress | Blocked | Unknown> — <decisive fact>

### Progress
- <milestone>: <implemented, merged, deployed or verified> — <link or evidence>

### Remaining
- <unfinished work, highest priority first>

### Blockers
- <blocker> — <who or what can unblock it>

**Next:** <one concrete action>

Keep every section. Use one short bullet per item, `- None` for empty lists and `- Unknown` for missing evidence.
Use `Done` only when all success criteria are verified. If done, write `**Next:** None`.
