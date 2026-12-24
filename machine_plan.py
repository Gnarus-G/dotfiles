"""Preview intended dotfile links without reading or changing a machine.

The caller supplies a proposed inventory, observed targets (omitted means
absent), and optionally the sources known to exist. Managed observations mean
links owned by this installer; Unmanaged observations are obstacles that must
not be replaced. Link and Remove carry the previously observed source as an
execution precondition. Conflicts suppress all effects for that plan.

PROPOSED is a machine-specific inventory; the existing dev script remains
unchanged until the new installer has been exercised separately.
"""

import os
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from machine_bundle import bundle_source

MACHINES = frozenset({"remote", "home", "work"})


@dataclass(frozen=True)
class Spec:
    source: str
    target: str
    machines: frozenset[str]


@dataclass(frozen=True)
class Managed:
    source: str


@dataclass(frozen=True)
class Unmanaged:
    description: str


@dataclass(frozen=True)
class Remove:
    target: str
    previous: str


@dataclass(frozen=True)
class Link:
    target: str
    source: str
    previous: str | None = None


@dataclass(frozen=True)
class Conflict:
    target: str
    found: str


@dataclass(frozen=True)
class Resolve:
    target: str
    source: str
    choice: str


def color_enabled(stream) -> bool:
    return (
        stream.isatty()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    )


def paint(text: str, code: str, color: bool = False) -> str:
    return f"\033[{code}m{text}\033[0m" if color else text


EFFECT_CODES = {
    "BUILD": "1;35",
    "LINK": "1;32",
    "REMOVE": "1;31",
    "MERGE": "1;33",
    "REPLACE": "1;33",
    "RESTORED": "1;36",
}


def paint_effect(line: str, color: bool) -> str:
    """Color the verb of a BUILD/LINK/REMOVE/MERGE/RESTORED output line."""
    verb, _, rest = line.partition(" ")
    code = EFFECT_CODES.get(verb)
    return paint(verb, code, color) + " " + rest if code else line


def _explain(reason: str, children: int) -> tuple[str, str]:
    """Describe a conflict reason in plain language and give one next step."""
    if reason == "existing file":
        return "A local file already exists here.", "Move it aside before retrying."
    if reason == "existing directory":
        return (
            "A local directory already exists here.",
            "Move it aside before retrying.",
        )
    if reason == "symlink outside dotfiles":
        return (
            "This link points outside the dotfiles repo.",
            "Move or remove it before retrying.",
        )
    if reason.startswith("missing source: "):
        source = reason.removeprefix("missing source: ")
        return (
            f"The source {source} is missing.",
            "Add it to the repo before retrying.",
        )
    files = "1 file goes" if children == 1 else f"{children} files go"
    if reason.startswith("unmanaged parent "):
        found = reason.split(": ", 1)[1]
        return (
            f"This is not a plain directory ({found}); {files} inside it.",
            "Move it aside before retrying.",
        )
    if reason.startswith("managed parent link "):
        return (
            f"This is a link into the repo; {files} inside it.",
            "Remove the link before retrying.",
        )
    return reason, ""


def _group_by_parent(conflicts: Iterable[Conflict]) -> dict[str, tuple[str, int]]:
    """Report a blocking parent once, with how many paths it blocks."""
    groups = {}
    for conflict in conflicts:
        target = conflict.target
        for prefix in ("unmanaged parent ", "managed parent link "):
            if conflict.found.startswith(prefix):
                target = conflict.found.removeprefix(prefix).split(": ", 1)[0]
        reason, count = groups.get(target, (conflict.found, 0))
        groups[target] = (reason, count + 1)
    return groups


def format_conflicts(
    conflicts: Iterable[Conflict],
    home: Path,
    color: bool = False,
    closing: str = "Nothing changed.",
) -> str:
    groups = _group_by_parent(conflicts)
    count = len(groups)
    noun = "issue" if count == 1 else "issues"
    verb = "needs" if count == 1 else "need"
    lines = [paint(f"Can't install: {count} {noun} {verb} attention.", "1;31", color)]
    for target, (reason, children) in groups.items():
        lines.append("")
        lines.append(
            f"  {paint('●', '31', color)} {paint(str(home / target), '1;36', color)}"
        )
        description, step = _explain(reason, children)
        lines.append(f"    {description}")
        if step:
            lines.append(f"    {paint('Next step:', '1;33', color)} {step}")
    lines.extend(("", closing))
    return "\n".join(lines)


def _beneath(target: str, parents: Collection[str]) -> bool:
    return any(target.startswith(parent + "/") for parent in parents)


# Machine-specific sources live alongside the existing shared sources.
DESKTOP = frozenset({"home", "work"})
CORE = MACHINES
WORK = frozenset({"work"})
NOT_WORK = MACHINES - WORK
PROPOSED = (
    Spec(".config/nvim", ".config/nvim", CORE),
    Spec(".claude/hooks", ".claude/hooks", CORE),
    Spec(".claude/statusline-command.sh", ".claude/statusline-command.sh", CORE),
    # Retired: kept so installs remove the old managed link.
    Spec(".claude/output-styles", ".claude/output-styles", frozenset()),
    Spec(
        "profiles/core/.claude/agents/Explore.md",
        ".claude/agents/Explore.md",
        frozenset({"remote", "work"}),
    ),
    Spec(
        "profiles/core/.claude/agents/council-reviewer.md",
        ".claude/agents/council-reviewer.md",
        CORE,
    ),
    Spec(
        "profiles/core/.codex/review.config.toml",
        ".codex/review.config.toml",
        CORE,
    ),
    Spec(".codex/agents/commit.toml", ".codex/agents/commit.toml", CORE),
    Spec(".fx/agents/commit", ".fx/agents/commit", CORE),
    Spec(".pi/agent/extensions/commit.ts", ".pi/agent/extensions/commit.ts", CORE),
    Spec(
        ".pi/agent/extensions/ollama-websearch.ts",
        ".pi/agent/extensions/ollama-websearch.ts",
        CORE,
    ),
    Spec(
        ".pi/agent/extensions/tmux-panes.ts",
        ".pi/agent/extensions/tmux-panes.ts",
        DESKTOP,
    ),
    Spec(
        ".pi/agent/extensions/tmux-panes-lib.mjs",
        ".pi/agent/extensions/tmux-panes-lib.mjs",
        DESKTOP,
    ),
    Spec(".pi/agent/models.json", ".pi/agent/models.json", CORE),
    Spec("profiles/skills/fc/SKILL.md", ".pi/agent/prompts/fc.md", CORE),
    Spec(
        ".config/opencode/command/fact-check.md",
        ".pi/agent/prompts/fact-check.md",
        frozenset(),
    ),
    Spec(".zshrc", ".zshrc", CORE),
    Spec(".local/bin/git-ac", ".local/bin/git-ac", CORE),
    Spec(
        ".local/bin/git-prune-old-branches", ".local/bin/git-prune-old-branches", CORE
    ),
    Spec(".local/bin/git-wt", ".local/bin/git-wt", CORE),
    Spec(
        ".local/bin/ollama-websearch-mcp.py", ".local/bin/ollama-websearch-mcp.py", CORE
    ),
    Spec(
        ".config/systemd/user/ollama.service",
        ".config/systemd/user/ollama.service",
        DESKTOP,
    ),
    Spec(
        ".config/systemd/user/hyprland-session.target",
        ".config/systemd/user/hyprland-session.target",
        DESKTOP,
    ),
    Spec(".config/herdr/config.toml", ".config/herdr/config.toml", DESKTOP),
    Spec(".tmux.conf.local", ".tmux.conf.local", DESKTOP),
    Spec(".local/bin/clip", ".local/bin/clip", DESKTOP),
    Spec(".local/bin/atw", ".local/bin/atw", DESKTOP),
    Spec(
        ".config/systemd/user/athousandwords.service",
        ".config/systemd/user/athousandwords.service",
        DESKTOP,
    ),
    Spec(
        ".local/share/applications/athousandwords.desktop",
        ".local/share/applications/athousandwords.desktop",
        DESKTOP,
    ),
    Spec(
        ".config/systemd/user/atw-forward@.service",
        ".config/systemd/user/atw-forward@.service",
        DESKTOP,
    ),
    Spec(".local/bin/getfonts.sh", ".local/bin/getfonts.sh", DESKTOP),
    Spec(".config/opencode/.gitignore", ".config/opencode/.gitignore", CORE),
    Spec(".config/opencode/agent", ".config/opencode/agent", CORE),
    Spec(".config/opencode/command", ".config/opencode/command", CORE),
    Spec(
        ".config/opencode/plugins/commit-model.ts",
        ".config/opencode/plugins/commit-model.ts",
        frozenset(),  # Retired: the commit agent declares its model directly.
    ),
    Spec(
        ".config/opencode/plugins/worktree.ts",
        ".config/opencode/plugins/worktree.ts",
        DESKTOP,
    ),
    Spec(
        ".config/opencode/plugins/worktree",
        ".config/opencode/plugins/worktree",
        DESKTOP,
    ),
    Spec(
        ".config/opencode/plugins/herdr-agent-state.js",
        ".config/opencode/plugins/herdr-agent-state.js",
        DESKTOP,
    ),
    Spec(
        ".config/opencode/plugins/tmux.ts", ".config/opencode/plugins/tmux.ts", DESKTOP
    ),
    Spec(".config/opencode/herdr-opencode", ".config/opencode/herdr-opencode", DESKTOP),
    Spec(
        ".config/opencode/herdr-tui-session.js",
        ".config/opencode/herdr-tui-session.js",
        DESKTOP,
    ),
    Spec(".config/opencode/tui.jsonc", ".config/opencode/tui.jsonc", DESKTOP),
    Spec(".config/opencode/tui.json", ".config/opencode/tui.json", CORE),
    Spec(
        ".config/opencode/browser-plugin-setup.md",
        ".config/opencode/browser-plugin-setup.md",
        DESKTOP,
    ),
    Spec(
        ".config/opencode/skills/.gitignore", ".config/opencode/skills/.gitignore", CORE
    ),
    # Work machines get agent-skills' full-send, which builds on its /work.
    Spec(".agents/skills/full-send", ".agents/skills/full-send", NOT_WORK),
    Spec(".agents/skills/full-send", ".claude/skills/full-send", NOT_WORK),
    Spec(".agents/skills/full-send", ".config/opencode/skills/full-send", NOT_WORK),
    Spec(".agents/skills/full-send", ".gemini/config/skills/full-send", NOT_WORK),
    Spec(".agents/skills/tts", ".agents/skills/tts", DESKTOP),
    Spec(".agents/skills/tts", ".claude/skills/tts", DESKTOP),
    Spec(".agents/skills/tts", ".config/opencode/skills/tts", DESKTOP),
    Spec(".agents/skills/tts", ".gemini/config/skills/tts", DESKTOP),
    Spec(".agents/skills/computer-use", ".agents/skills/computer-use", DESKTOP),
    Spec(".agents/skills/computer-use", ".claude/skills/computer-use", DESKTOP),
    Spec(
        ".agents/skills/computer-use", ".config/opencode/skills/computer-use", DESKTOP
    ),
    Spec(".agents/skills/computer-use", ".gemini/config/skills/computer-use", DESKTOP),
    Spec(".config/himither", ".config/himither", DESKTOP),
    Spec(
        ".agents/skills/tmux-processes",
        ".agents/skills/tmux-processes",
        DESKTOP,
    ),
    Spec(
        ".agents/skills/tmux-processes",
        ".claude/skills/tmux-processes",
        DESKTOP,
    ),
    Spec(
        ".agents/skills/tmux-processes",
        ".gemini/config/skills/tmux-processes",
        DESKTOP,
    ),
    Spec(
        ".config/opencode/skills/tmux-plugin",
        ".config/opencode/skills/tmux-plugin",
        frozenset(),
    ),
    Spec(
        ".config/opencode/tools/screenshot.ts",
        ".config/opencode/tools/screenshot.ts",
        DESKTOP,
    ),
    Spec(".config/hypr", ".config/hypr", DESKTOP),
    Spec(".config/waybar", ".config/waybar", DESKTOP),
    Spec(".config/awesome", ".config/awesome", DESKTOP),
    Spec(".config/dunst", ".config/dunst", DESKTOP),
    Spec(".config/wayscriber/config.toml", ".config/wayscriber/config.toml", DESKTOP),
    Spec(".config/gtk-3.0", ".config/gtk-3.0", DESKTOP),
    Spec(".config/gtk-4.0/settings.ini", ".config/gtk-4.0/settings.ini", DESKTOP),
    Spec(".config/fontconfig/fonts.conf", ".config/fontconfig/fonts.conf", DESKTOP),
    Spec(
        ".config/ghostty/config",
        ".config/ghostty/config",
        DESKTOP,
    ),
    Spec(".config/maccel", ".config/maccel", DESKTOP),
    Spec(".local/bin/maccel-profile", ".local/bin/maccel-profile", DESKTOP),
    Spec(".local/bin/tmux-center-toggle", ".local/bin/tmux-center-toggle", DESKTOP),
    Spec(".local/bin/ghostty", ".local/bin/ghostty", WORK),
    Spec(
        ".local/share/applications/com.mitchellh.ghostty.desktop",
        ".local/share/applications/com.mitchellh.ghostty.desktop",
        WORK,
    ),
)

# Retain the previous skill inventory for cleanup and rollback.
SHARED_SKILLS = (
    "commit",
    "debug",
    "draft-msg",
    "fc",
    "frontend-design",
    "fsm",
    "gnarus-review",
    "land",
    "revise-instructions",
    "simple",
    "tdd",
    "ui-review",
    "where-are-we",
)
CLAUDE_SKILLS = (
    "codex-review",
    "second-opinion",
    "council-review",
)
# Keep retired targets known so installs remove their old managed links.
PROPOSED += tuple(
    Spec(f".agents/skills/{name}", f"{directory}/{name}", frozenset())
    for name in (
        "syllogism", "ship", "prompt-correction", "revise-prompts",
        "gnarus-good-code", "one-sentence", "machine-config", "systematic-debugging", "goal",
        "fact-check", "fix-loop", "ollama-gpu-installation", "fsm-events-actions-style",
    )
    for directory in (
        ".agents/skills",
        ".claude/skills",
        ".config/opencode/skills",
        ".gemini/config/skills",
    )
)
PROPOSED += (
    tuple(
        Spec(f".agents/skills/{name}", f".agents/skills/{name}", CORE)
        for name in SHARED_SKILLS
    )
    + tuple(
        Spec(f".agents/skills/{name}", f".claude/skills/{name}", CORE)
        for name in SHARED_SKILLS
        if name != "commit"
    )
    + tuple(
        Spec(f".agents/skills/{name}", f".config/opencode/skills/{name}", CORE)
        for name in SHARED_SKILLS
    )
    + tuple(
        Spec(f".agents/skills/{name}", f".gemini/config/skills/{name}", CORE)
        for name in SHARED_SKILLS
    )
    + tuple(
        Spec(f".claude.only/skills/{name}", f".claude/skills/{name}", CORE)
        for name in CLAUDE_SKILLS
    )
    + tuple(
        Spec(f".claude.only/skills/{name}", f".claude/skills/{name}", frozenset())
        for name in ("codex-computer-use", "codex-implement", "codex-second-opinion")
    )
    + (
        Spec(
            ".codex.only/skills/claude-implement",
            ".agents/skills/claude-implement",
            frozenset(),
        ),
    )
)
# Keep old link targets for cleanup, replacing only the manual commands below.
MANUAL_COMMANDS = {
    "computer-use": DESKTOP,
    "tts": DESKTOP,
    "delegate-implementation": CORE,
    "fc": CORE,
    "draft-msg": CORE,
    "verify": CORE,
    "simple": CORE,
    "gnarus-review": CORE,
    "frontend-design": CORE,
    "fsm": CORE,
    "ui-review": CORE,
    "where-are-we": CORE,
    "full-send": NOT_WORK,
}
_manual_links = (
    Spec("profiles/skills/commit", ".claude/skills/commit", CORE),
    Spec(".claude.only/skills/second-opinion", ".claude/skills/second-opinion", CORE),
    Spec(".claude.only/skills/codex-review", ".claude/skills/codex-review", CORE),
    Spec(".claude.only/skills/council-review", ".claude/skills/council-review", CORE),
) + tuple(
    link
    for name, machines in MANUAL_COMMANDS.items()
    for link in (
        Spec(f"profiles/skills/{name}", f".claude/skills/{name}", machines),
        Spec(f"profiles/skills/{name}/SKILL.md", f".config/opencode/commands/{name}.md", machines),
    )
)
_manual_targets = {link.target for link in _manual_links}
PROPOSED = tuple(
    Spec(item.source, item.target, frozenset()) if "/skills/" in item.target else item
    for item in PROPOSED
    if item.target not in _manual_targets
) + _manual_links
# Herdr handoffs can also be triggered by commands that require human input.
PROPOSED += tuple(
    Spec("profiles/skills/herdr", f"{directory}/herdr", CORE)
    for directory in (".claude/skills", ".config/opencode/skills")
)
PROPOSED += tuple(
    Spec(bundle_source(machine, name), target, frozenset({machine}))
    for machine in ("remote", "home", "work")
    for name, target in (
        ("antigravity.md", ".gemini/GEMINI.md"),
        ("claude.md", ".claude/CLAUDE.md"),
        ("codex.md", ".codex/AGENTS.md"),
        ("pi.md", ".pi/agent/APPEND_SYSTEM.md"),
        ("claude-settings.json", ".claude/settings.json"),
        ("mcp.json", ".config/mcp/mcp.json"),
        ("mcp.json", ".pi/agent/mcp.json"),
        ("opencode.json", ".config/opencode/opencode.json"),
    )
)


def _link_effect(
    item: Spec,
    observed: Mapping[str, Managed | Unmanaged],
    available_sources: Collection[str] | None,
    choice: str | None = None,
) -> Link | Resolve | Conflict | None:
    if choice == "skip":
        return None
    if choice not in (None, "overwrite", "absorb"):
        raise ValueError(f"unknown conflict choice: {choice}")
    foreign_parent = next(
        (
            str(parent)
            for parent in PurePosixPath(item.target).parents
            if isinstance(observed.get(str(parent)), (Managed, Unmanaged))
        ),
        None,
    )
    if foreign_parent is not None:
        current_parent = observed[foreign_parent]
        reason = (
            f"unmanaged parent {foreign_parent}: {current_parent.description}"
            if isinstance(current_parent, Unmanaged)
            else f"managed parent link {foreign_parent}"
        )
        return Conflict(item.target, reason)
    if available_sources is not None and item.source not in available_sources:
        return Conflict(item.target, f"missing source: {item.source}")
    current = observed.get(item.target)
    if current is None:
        return Link(item.target, item.source)
    if isinstance(current, Managed) and current.source != item.source:
        return Link(item.target, item.source, current.source)
    if isinstance(current, Unmanaged):
        if choice == "absorb" and item.source.startswith(".machine-generated/"):
            return Conflict(
                item.target, "generated source: edit its profile instead of absorbing"
            )
        if choice in ("overwrite", "absorb"):
            return Resolve(item.target, item.source, choice)
        return Conflict(item.target, current.description)
    return None


def plan(
    machine: str,
    inventory: Iterable[Spec],
    observed: Mapping[str, Managed | Unmanaged],
    available_sources: Collection[str] | None = None,
    choices: Mapping[str, str] | None = None,
) -> tuple[Link | Remove | Resolve | Conflict, ...]:
    if machine not in MACHINES:
        raise ValueError(f"unknown machine: {machine}")
    inventory = tuple(inventory)
    known = {item.target for item in inventory}
    wanted = set()
    for item in inventory:
        if machine not in item.machines:
            continue
        if item.target in wanted:
            raise ValueError(f"duplicate target for {machine}: {item.target}")
        wanted.add(item.target)
    retired: dict[str, Managed] = {
        target: current
        for target, current in observed.items()
        if target in known and target not in wanted and isinstance(current, Managed)
    }
    actions = []
    for item in inventory:
        if machine in item.machines:
            effect = _link_effect(
                item, observed, available_sources, (choices or {}).get(item.target)
            )
            if effect is not None:
                actions.append(effect)
    conflicts = tuple(action for action in actions if isinstance(action, Conflict))
    if conflicts:
        return conflicts
    removals = [
        Remove(target, retired[target].source)
        for target in retired
        if not _beneath(target, retired)
    ]
    removals.sort(key=lambda item: item.target)
    return tuple(removals + actions)
