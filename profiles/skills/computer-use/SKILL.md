---
name: computer-use
description: Operate a desktop application through screenshots, clicks and typing.
disable-model-invocation: true
---

Confirm the application, window and target before acting. Respect GUI-only requests.
Prefer native desktop tools. For Linux fallbacks, read `~/.claude/skills/computer-use/wayland.md`.

Never capture secrets or private input. If unsure what's visible, ask the user to prepare the screen.
Pause for authentication and wait for the user to confirm it's safe to resume.

Inspect the screen, take one small action and verify the result. Stop if focus or layout changes unexpectedly.
For saved edits, reopen the affected record and verify the requested changes.
