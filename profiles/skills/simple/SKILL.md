---
name: simple
description: Simplify code while preserving the behavior the task requires.
disable-model-invocation: true
license: MIT
---

What can be removed without losing required behavior?
What must you understand together to change this code safely?

Separate concerns that change independently.
Keep decisions and side effects distinct where helpful.
Make invalid states difficult to represent.
Prefer duplication until shared behavior is clear.

Preserve unrelated behavior.
If the code is already simple enough, leave it alone.
