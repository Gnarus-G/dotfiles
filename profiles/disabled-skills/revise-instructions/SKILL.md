---
name: revise-instructions
description: Diagnose a correction to agent behavior and propose the smallest useful change to managed instructions or skills.
---

# Revise instructions

When delegation is available and authorized, ask one read-only subagent to
diagnose the correction in isolation. Give it the expected behavior, the
observed behavior, and relevant source paths. Ask it to return only the
cause, evidence, and minimal proposed change. Otherwise diagnose locally.

- **Bad instruction:** Find the managed source. Prefer deleting misleading
  guidance. Rewrite only what still needs clarification.
- **Missing knowledge:** Identify the missing fact and its authoritative
  source. Keep task-specific facts in the current task.
- **Isolated mistake:** If the guidance was clear and the facts available,
  correct the behavior without changing instructions.

Add a durable rule only when the evidence shows a recurring problem.
Show the evidence and exact proposed edit, or explain why no edit is needed.
Wait for explicit user approval before applying any change.
