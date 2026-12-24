---
name: full-send
description: Take a task through implementation, review, squash merge, deployment and verification.
disable-model-invocation: true
---

Confirm the user has approved the plan, target environment and success criteria for this task.
Ask only for missing decisions. Production requires explicit authorization for this task.
Proceed within that scope unless blocked or a repository gate requires further approval.

Implement and test the change in a fresh worktree. Open a PR.
Give one independent reviewer the diff and goal. Use a council only if requested or required.
Address verified findings and have the reviewer check any revisions.
Squash-merge only when the final diff has passed independent review, CI is green and repository rules permit.

Deploy the merged build to the approved environment following repository procedures.
Have a separate agent confirm the running version and independently test the agreed success criteria there.
If review is unavailable or deployment or verification fails or is inconclusive, stop and report the last verified state and blocker.
On success, report the PR, environment, running version and evidence for the success criteria.
Clean up the worktree.
