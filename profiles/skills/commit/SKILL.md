---
name: commit
description: Commit only the requested changes and verify the resulting commit.
disable-model-invocation: true
---

Identify the intended files and check their staged and unstaged changes.
`git-ac` stages whole files. If a file mixes unrelated edits, stop and ask how to split it.
Exclude sensitive files and preserve unrelated work, including the user's staging choices.

Run `git-ac -y -- <paths>` directly with each intended file quoted separately.
It uses the Codex subscription with Ollama fallback. Stop if it fails.
Verify the commit and remaining worktree. Report the hash and subject. Never push unless requested.
