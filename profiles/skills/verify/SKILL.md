---
name: verify
description: Have an independent agent verify a running user flow and report evidence.
disable-model-invocation: true
---

Delegate to one independent agent. Give it the goal, authorized environment and expected observable behavior.
Ask it to exercise the actual flow without changing the implementation or bypassing permissions.
Keep screenshots and verbose logs in the agent's session.
Return only what passed, what failed and what remains unverified, with concise evidence.
If delegation or access is blocked, report the blocker.
