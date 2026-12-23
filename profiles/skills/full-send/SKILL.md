---
name: full-send
description: Take a task through implementation, review, squash merge, deployment and verification.
disable-model-invocation: true
---

Confirm the user has approved the plan, target environment and success criteria for this task.
Ask only for missing decisions. Production requires explicit authorization for this task.
Proceed within that scope unless blocked or a repository gate requires further approval.

Implement and verify the change in a fresh worktree.
Open a PR, review the final diff and address verified findings.
Squash-merge once CI and review are clean and repository rules permit.
Deploy the merged build to the approved environment following repository procedures.
Confirm the running version and verify the agreed behavior there.
If deployment or verification fails or cannot be confirmed, stop and report the last verified state and blocker.
On success, report the PR, environment, running version and evidence for the success criteria.
Clean up the worktree.
