---
name: full-send
description: Take a task through implementation, review, squash merge, deployment and verification.
---

Get the user's approval for the plan, target environment and success criteria.
Then proceed without further prompts unless blocked or a repository gate requires approval.
Production deployment requires explicit authorization for this task.

Implement and verify the change in a fresh worktree.
Open a PR, review the final diff and address verified findings.
Squash-merge once CI and review are clean and repository rules permit.
Deploy the merged build to the approved environment following repository procedures.
Confirm the running version and verify the agreed behavior there. Stop and report any failure.
Report the PR, environment, deployed version and evidence of success.
Clean up the worktree.
