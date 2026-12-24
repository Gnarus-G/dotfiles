---
name: gnarus-review
description: Review a change for correctness, test coverage, and simplicity.
---

State the problem and who it affects. Does the change fix the cause?
Trace realistic failure scenarios and check the repository’s rules.
What behavior must change, and what must remain intact? Check errors, ordering and side effects users rely on.
What incorrect implementation would still pass the tests? [Match each claim to its evidence](references/stability.md).
Challenge complexity the goal doesn’t require.
Verify findings, including review comments, against the code.
Give a verdict. For each material issue, cite the location and show what goes wrong.
Ask before posting.
