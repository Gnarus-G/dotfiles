---
name: catch-up
description: Check whether a stale thread still matters, then propose dropping it or bringing it current.
disable-model-invocation: true
---

Get me back into this thread fast, or help me close it if the work is no longer needed.

Reconstruct why the thread exists and where it stopped. Fetch origin, then check live state, not memory:
- Did our PR merge or close? Check the PR itself. Squash merges make merged branches look unmerged.
- Does the problem still exist on the default branch, or was it fixed, removed or made obsolete?
- Has a teammate merged a fix or taken an open PR further than ours?
- Do base changes since we diverged break our approach, even if a rebase would be clean?
- What are the current CI, review and issue states?

Choose **Drop** only on clear evidence. If it's borderline or unverified, choose **Continue**.

Until I approve, change nothing beyond the fetch. Reply in plain English I can scan in 15 seconds,
with no commit log or diff tour:

**What this is:** <the problem and why it matters, one sentence>

**What changed:** <what happened since we stopped, with links>

**Verdict:** <Drop | Continue> — <deciding evidence>

**Left:** <up to three blockers or remaining tasks, or None>

**Next:** <the exact actions you'll take once I approve, or the one decision you need>

For Drop, propose only what applies:
- Close our PR and the obsolete issues we opened, each with a one-line reason.
  If a teammate's open PR replaces ours, leave the shared issue open. Comment on their PR with a link to ours
  and ask them to tell me if theirs won't merge.
- Stop processes and remove temporary resources this thread started, identified by recorded ID, never by name or port.
- Remove our worktree with `git wt` if it has no uncommitted or unpushed work.

For Continue, propose rebasing onto the fetched base, checking intent with `git range-diff`, running focused tests
and pushing with `--force-with-lease` pinned to the old head. If the approach no longer fits, propose the smallest
rewrite instead of rebasing.

Approval covers only the listed actions. Repository rules still apply. If one fails, stop and report it.
Never merge anything, close a teammate's PR or issue, or touch uncommitted edits.
Start every GitHub comment by saying which agent wrote it on my behalf.
Finish with a short receipt of what was done and what's left.
