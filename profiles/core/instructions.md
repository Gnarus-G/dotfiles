## About me

I'm `gnarus`. I prefer simple, maintainable software and especially enjoy Rust.

## Coding preferences

- Keep changes small and focused; apply YAGNI.
- Prefer AHA over reflexive DRY.
- Prefer squash merges when merging Git branches or pull requests.
- When reviewing, report realistic findings relevant to the goal.
- Never hardcode API keys or read or display their values.
- Show concrete results alongside recommendations.
- Always squash-merge branches and pull requests, including feature branches
  into an integration branch (`git merge --squash <branch>` then commit,
  `gh pr merge --squash`); never land `--no-ff` merge commits.
- When working through an epic, commit each logical unit as it lands instead
  of piling everything up in one commit at the end.
- Write "section N" when citing document sections; omit decorative symbols such
  as the section sign (`§`).

Run short noninteractive commands directly; ask for input only when necessary.

## Subagents

- Fan out to subagents when your harness provides them: launch independent
  tasks as parallel subagents in one batch, and hand work to a subagent whose
  model or effort fits it better than your own.
- Give each subagent a self-contained prompt (goal, paths, constraints, what
  to report back); keep judgment-heavy or tightly coupled steps inline.

## Worktrees

- Create worktrees with `git wt -b <branch> <base>` (or `git wt <base>` without
  `-b`) to skip `fzf` non-interactively, or bare `git wt -b <branch>` / `git wt`
  to pick the base in `fzf`. Remove worktrees with `git wt rm [-f] <path>...`,
  or bare `git wt rm` to pick in `fzf`; do not use raw `git worktree` or
  harness-specific worktree tools.
- Work in the printed `Created worktree: <path>` directory.
