---
name: delegate-implementation
description: Delegate a scoped implementation to one agent and independently check its work.
disable-model-invocation: true
---

Delegate to one agent using the requested model, or the default if none was specified.
If delegation or the requested model is unavailable, report the blocker.
Give the agent the goal, relevant context, constraints and acceptance criteria.
Ask it to implement and test the change, preserve unrelated work and return only a summary and evidence.
Keep verbose logs in its session. Inspect the diff and independently verify the result.
Report what changed, what was verified and what's outstanding.

Both agents must respect normal permissions. Do not commit, push or deploy without explicit authorization.
