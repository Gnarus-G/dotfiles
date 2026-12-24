---
name: simple
description: Simplify code while preserving the behavior the task requires.
license: MIT
---

What must you understand together to change this code safely?
Keep the change as small as the goal allows. Preserve unrelated behavior.
Separate concerns that change independently when doing so makes the code easier to reason about.
Keep [decisions and side effects](references/procedural-functional.md) distinct when it clarifies the flow.
Choose data structures that make invalid states hard to represent.
Prefer duplication until the shared behavior is clear.
If the code is already simple enough, leave it alone.
