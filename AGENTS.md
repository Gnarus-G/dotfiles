# Agent Configuration

Configuration for AI coding assistants (OpenCode, Claude Code, etc). The `dev` script symlinks these files to your home directory for automatic discovery.

## Quick Start

```bash
python3 -B machine_preview.py work  # Preview machine-specific changes
./dev --machine work                  # Install after reviewing the preview
./dev undo --machine work             # Revert the last install
```

Choose `remote`, `home`, or `work` for the machine; see `MACHINE_PLAN.md` for
the migration details. `./dev` requires `--machine`. Installs print each
applied effect and journal its inverse to
`~/.local/state/dotfiles/history.jsonl` for `undo`.

## Symlinked Configuration

| Source                                       | Target                                           | Description                         |
| -------------------------------------------- | ------------------------------------------------ | ----------------------------------- |
| `.config/nvim/`                              | `~/.config/nvim`                                 | Neovim config                       |
| `.machine-generated/<machine>/mcp.json`      | `~/.config/mcp/mcp.json`, `~/.pi/agent/mcp.json` | Machine-scoped MCP server list for Pi and OpenCode |
| `.machine-generated/<machine>/antigravity.md`| `~/.gemini/GEMINI.md`                            | Antigravity global instructions     |
| `.machine-generated/<machine>/opencode.json` | `~/.config/opencode/opencode.json`               | OpenCode settings                   |
| `.config/awesome/`                           | `~/.config/awesome`                              | Awesome WM theme                    |
| `.config/hypr/`                              | `~/.config/hypr`                                 | Hyprland config                     |
| `.config/waybar/`                            | `~/.config/waybar`                               | Waybar config                       |
| `.config/dunst/`                             | `~/.config/dunst`                                | Notifications                       |
| `.config/wayscriber/config.toml`             | `~/.config/wayscriber/config.toml`               | Wayscriber keybindings              |
| `.config/ghostty/config`                     | `~/.config/ghostty/config`                       | Ghostty terminal                    |
| `.zshrc`                                     | `~/.zshrc`                                       | Shell configuration                 |

On home, the [OpenCode overlay](profiles/home/.config/opencode/opencode.json)
sets `general` to `openai/gpt-6.2-sol#medium` and `explore` to `openai/gpt-6.2-sol#low`.
On work, the [OpenCode overlay](profiles/work/.config/opencode/opencode.json)
sets `general` to `openai/gpt-6.2-sol#medium` and `explore` to `openai/gpt-6.2-sol#low`.

Review roles use separate managed configuration: the Codex
[review profile](profiles/core/.codex/review.config.toml) and Claude
[council reviewer](profiles/core/.claude/agents/council-reviewer.md) are linked
on every machine ([installation check](<code:tests/machine_plan_test.py#def test_review_models_are_installed_as_explicit_role_configs(machine, tmp_path):>)).

On work and remote, Claude's native `general-purpose` defaults to Opus through
`CLAUDE_CODE_SUBAGENT_MODEL`; a user-level `Explore` override selects Sonnet
([scope test](<code:tests/machine_plan_test.py#def test_claude_subagent_models_on_work_and_remote(machine, tmp_path):>)).
The main model is selected independently, including Fable with `/model fable`;
an explicit model on a delegation takes precedence over these defaults.

fx rejects symlinked settings, so `./dev` merges `.fx/settings.json` into
`~/.fx/settings.json` on every machine, preserving unrelated local settings;
Ollama Cloud authentication uses `OLLAMA_API_KEY`.
Antigravity CLI atomically rewrites `~/.gemini/antigravity-cli/settings.json`
with local state (`gcp`, `model`, `trustedWorkspaces`), so `./dev` merges
`profiles/core/.gemini/antigravity-cli/settings.json` (plus desktop/machine
overlays) into that regular file on every machine
([settings test](<code:tests/machine_plan_test.py#def test_antigravity_settings_are_repository_managed_on_every_machine(machine, tmp_path):>)).
The shared fx `commit` profile lives in `.fx/agents/commit/` and is linked to
`~/.fx/agents/commit` on every machine; saved profiles require an fx version
that supports agent profiles (the installed 0.0.16 does not).
The commit skills in every harness run `git-ac` directly: message generation
uses the Codex subscription first and falls back to Ollama, without requiring
another model-backed agent to launch; Pi's `commit` tool uses the same command.

## Skills

Skills are specialized instructions loaded by AI assistants for specific tasks.

### Skill Source Sets

| Source                 | Consumers                                  |
| ---------------------- | ------------------------------------------ |
| `.agents/skills/`      | Antigravity, Claude, Codex, and OpenCode   |
| `.claude.only/skills/` | Claude only                                |
| `.codex.only/skills/`  | Codex-compatible agents only               |

OpenCode disables automatic `.claude`/`.agents` discovery and receives a
reconciled projection of shared skills under `~/.config/opencode/skills`;
Antigravity receives the same machine-scoped projection under
`~/.gemini/config/skills`.

### MCP Servers

Core MCP servers live in `profiles/core/.config/mcp/mcp.json` (all machines)
and desktop-only servers live in `profiles/desktop/.config/mcp/mcp.json`
(`home` and `work`). Pi and OpenCode read the rendered
`.machine-generated/<machine>/mcp.json` file; Claude Code, Codex, and
Antigravity own their config files, so the same machine-scoped entries are
merged into `~/.claude.json`, `~/.codex/config.toml`, and
`~/.gemini/config/mcp_config.json` on every install. Add a server once, in the
core or desktop layer.

### Adding Shared Skills

1. Create directory: `.agents/skills/<skill-name>/`
2. Add `SKILL.md` with YAML frontmatter:

   ```yaml
   ---
   name: my-skill
   description: Short description shown in skill list
   ---
   # Skill instructions here
   ```

3. Run `./dev --machine home` (or the appropriate machine) to sync
4. Skill auto-discovered on next session

## Files

| File                               | Purpose                                               |
| ---------------------------------- | ----------------------------------------------------- |
| `AGENTS.md`                        | Project instructions for AI assistants                |
| `profiles/core/instructions.md`    | Base instructions for Antigravity, Claude, Codex, OpenCode, and Pi |
| `profiles/core/evidence-first.md`  | Evidence-first response format for every harness but Antigravity |
| `profiles/desktop/instructions.md` | Home and work additions to the base instructions      |
| `profiles/desktop/codex.md`        | Codex-only home and work instructions                 |
| `dev`                              | Symlink and skill composition script                  |

## Evidence-first responses

All responses, including updates, read top-down under only two headings,
**Conclusions** and **Questions**, with short, unbolded C1/Q1 bullets. Under
each C or Q nest the F1 facts and P1 premises that found it; state each once,
under the first item it founds, and cite its ID after that.
Omit empty sections; restart IDs per response. One item may use one labeled line.
Premises are statements offered to support a conclusion, not just assumptions;
conditionals are optional.
Facts cite evidence; premises state origin, evidential status, and uncertainty; conclusions
qualify certainty. Memory and prior assertions are not proof.
Use plain words; omit filler and repetition, not evidence or qualifications.
Update only for decisions, blockers, or meaningful findings; summarize completion once.
Nest verbatim artifacts under an item. Check sources, counterexamples, hidden
assumptions, and inference strength. These rules override other prose formats.
`/fc [IDs]` or `/fact-check [IDs]` audits the last response using `fact-check`;
no IDs means all facts and premises. Codex uses `$fc` or `$fact-check`.

## Guidelines

- Make minimal, targeted changes
- Treat code the current goal does not need as a cost and a smell; apply YAGNI and do not overshoot
- Always prefer AHA (Avoid Hasty Abstractions) over reflexive DRY: tolerate duplication until a clear, stable abstraction emerges
- Keep review findings relevant to the goal and realistic scenarios; omit speculative corrections and hypothetical findings
- Run available linters/typecheckers after edits
- Research unfamiliar tools before implementing
- Show the consequence, not the idea: a recommendation ships with its concrete result in the same message — the sample payload before and after a schema change, the topic line for a feed name, the `--help` line for a CLI change, a small table for numbers, a web artifact for anything two-dimensional. Prose that describes a shape without showing it is a wasted round trip.
