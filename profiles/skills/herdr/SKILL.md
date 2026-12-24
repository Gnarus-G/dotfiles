---
name: herdr
description: Use Herdr automatically when a command needs human input or authentication. Use it for long-running jobs only on request.
---

For an authorized command that needs the user's input, open a named Herdr tab in the current workspace
and working directory. Resolve the workspace from the session's pane, then target only the new pane ID.
If the workspace is unclear or Herdr is unavailable, ask the user to run the command privately.

Tell the user which tab needs attention. Never capture private input or authentication output.
After the user finishes, verify success with a separate, non-sensitive check. Don't repeat an action
that may already have succeeded.

Keep unattended jobs in the usual shell unless the user asks to monitor them in Herdr.
Leave requested long-running processes available to the user.
