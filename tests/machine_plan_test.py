import json
import os
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

import machine_history
import mcp_servers
from machine_bundle import Build, bundle_source, merge, render
from machine_install import _describe, install
from machine_plan import (
    CLAUDE_SKILLS,
    PROPOSED,
    SHARED_SKILLS,
    Conflict,
    Link,
    Managed,
    Remove,
    Spec,
    Unmanaged,
    color_enabled,
    format_conflicts,
    paint_effect,
    plan,
)


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_retires_redundant_opencode_commit_plugin(machine):
    target = ".config/opencode/plugins/commit-model.ts"
    assert Remove(target, target) in plan(machine, PROPOSED, {target: Managed(target)})


def test_remote_removes_managed_speech_without_touching_shared_instructions():
    inventory = (
        Spec(
            "shared/CLAUDE.md",
            ".claude/CLAUDE.md",
            frozenset({"remote", "home", "work"}),
        ),
        Spec("features/speech/tts", ".agents/skills/tts", frozenset({"home", "work"})),
    )
    observed = {
        ".claude/CLAUDE.md": Managed("shared/CLAUDE.md"),
        ".agents/skills/tts": Managed("features/speech/tts"),
    }

    result = plan("remote", inventory, observed)

    assert result == (Remove(".agents/skills/tts", "features/speech/tts"),)


def test_home_links_desktop_and_speech_from_an_empty_inventory():
    inventory = (
        Spec(
            "features/desktop/screenshot.ts",
            ".config/opencode/tools/screenshot.ts",
            frozenset({"home", "work"}),
        ),
        Spec("features/speech/tts", ".agents/skills/tts", frozenset({"home", "work"})),
    )

    assert plan("home", inventory, {}) == (
        Link(".config/opencode/tools/screenshot.ts", "features/desktop/screenshot.ts"),
        Link(".agents/skills/tts", "features/speech/tts"),
    )


def test_foreign_file_causes_conflict_instead_of_overwrite():
    inventory = (Spec("shared/CLAUDE.md", ".claude/CLAUDE.md", frozenset({"remote"})),)

    assert plan(
        "remote", inventory, {".claude/CLAUDE.md": Unmanaged("regular file")}
    ) == (Conflict(".claude/CLAUDE.md", "regular file"),)


def test_unrecognized_machine_cannot_receive_any_links():
    with pytest.raises(ValueError, match="unknown machine"):
        plan("unconfigured", (), {})


def test_reconciliation_leaves_unlisted_managed_links_alone():
    assert plan("remote", (), {".config/custom": Managed("another/repo/file")}) == ()


def test_two_active_sources_for_one_target_are_rejected():
    inventory = (
        Spec("common/prompt.md", ".claude/CLAUDE.md", frozenset({"work"})),
        Spec("work/prompt.md", ".claude/CLAUDE.md", frozenset({"work"})),
    )

    with pytest.raises(ValueError, match="duplicate target"):
        plan("work", inventory, {})


def test_proposed_machine_policy_exposes_only_available_capabilities():
    remote = {action.target for action in plan("remote", PROPOSED, {})}
    home = {action.target for action in plan("home", PROPOSED, {})}
    work = {action.target for action in plan("work", PROPOSED, {})}

    assert ".claude/CLAUDE.md" in remote
    assert ".gemini/GEMINI.md" in remote
    assert ".agents/skills/tts" not in remote
    assert ".gemini/config/skills/tts" not in remote
    assert ".config/opencode/tools/screenshot.ts" not in remote
    assert ".config/opencode/opencode.json" in remote
    assert ".config/opencode/tools/screenshot.ts" in home & work
    assert ".claude/rules/jbcontext.md" not in remote | home | work
    assert ".local/bin/ghostty" in work
    assert ".local/bin/ghostty" not in remote | home


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_manual_commands_and_herdr_are_installed(machine, tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    specs = tuple(s for s in PROPOSED if "/skills/" in s.target or "/commands/" in s.target)
    shared = {
        "draft-msg", "where-are-we", "fc", "verify", "delegate-implementation",
        "ui-review", "simple", "gnarus-review", "frontend-design", "fsm",
    }
    if machine in ("home", "work"):
        shared.update({"computer-use", "tts"})
    if machine != "work":
        shared.add("full-send")
    claude = shared | {"commit", "council-review", "codex-review", "second-opinion"}
    effects = install(root, home, machine, specs)
    assert {effect.target for effect in effects if isinstance(effect, Link)} == {
        ".claude/skills/herdr",
        ".config/opencode/skills/herdr",
        *(f".claude/skills/{name}" for name in claude),
        *(f".config/opencode/commands/{name}.md" for name in shared),
    }
    for directory in (".claude/skills", ".config/opencode/skills"):
        skill = home / directory / "herdr/SKILL.md"
        assert skill.samefile(root / "profiles/skills/herdr/SKILL.md")
        assert "disable-model-invocation: true" not in skill.read_text()
    for name in claude:
        skill = home / f".claude/skills/{name}/SKILL.md"
        metadata = skill.read_text().split("---", 2)[1].splitlines()
        assert f"name: {name}" in metadata
        assert "disable-model-invocation: true" in metadata
        if name in shared:
            assert skill.samefile(home / f".config/opencode/commands/{name}.md")


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_trial_removes_managed_skills(machine, tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    directories = (
        ".agents/skills",
        ".claude/skills",
        ".config/opencode/skills",
        ".gemini/config/skills",
    )
    for directory in directories:
        target = home / directory / "prompt-correction"
        target.parent.mkdir(parents=True)
        target.symlink_to(root / ".agents/skills/prompt-correction")
        (target.parent / "revise-prompts").symlink_to(root / ".agents/skills/revise-prompts")
    targets = {
        f"{directory}/{name}"
        for directory in directories
        for name in ("prompt-correction", "revise-prompts")
    }
    specs = tuple(item for item in PROPOSED if item.target in targets)

    effects = install(root, home, machine, specs)

    for directory in directories:
        assert (
            Remove(f"{directory}/prompt-correction", ".agents/skills/prompt-correction")
            in effects
        )
        assert not (home / directory / "prompt-correction").is_symlink()
        assert not (home / directory / "revise-prompts").is_symlink()
    assert install(root, home, machine, specs) == ()


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_review_models_are_installed_as_explicit_role_configs(machine, tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    targets = {".codex/review.config.toml", ".claude/agents/council-reviewer.md"}
    specs = tuple(item for item in PROPOSED if item.target in targets)

    install(root, home, machine, specs)

    profile = tomllib.loads((home / ".codex/review.config.toml").read_text())
    assert profile["model"] == "gpt-6.3-astra"
    assert profile["model_reasoning_effort"] == "high"
    reviewer = (home / ".claude/agents/council-reviewer.md").read_text()
    assert "name: council-reviewer\n" in reviewer
    assert "model: fable\n" in reviewer
    assert "effort: high\n" in reviewer
    for name in ("council-review", "codex-review", "second-opinion"):
        skill = (root / f".claude.only/skills/{name}/SKILL.md").read_text()
        assert "codex exec --profile review" in skill
        assert "danger-full-access" not in skill
        assert 'model_reasoning_effort="high"' not in skill
    assert install(root, home, machine, specs) == ()


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_fx_commit_profile_is_shared_on_every_machine(machine, tmp_path):
    root = Path(__file__).resolve().parents[1]
    target = ".fx/agents/commit"
    specs = tuple(item for item in PROPOSED if item.target == target)
    assert specs, "The fx commit profile must be installed on every machine"
    home = tmp_path / "home"
    home.mkdir()
    assert Link(target, target) in install(root, home, machine, specs)
    profile = json.loads((home / target / "profile.json").read_text())
    assert profile["description"]
    assert profile["tools"] == ["shell"]
    assert profile["mcp_servers"] == []
    assert "permission_mode" not in profile
    prompt = (home / target / "prompt.md").read_text()
    assert "git-ac -y -- <paths>" in prompt
    assert "only" in prompt
    assert "do not inspect the repository or run any other command" in prompt


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_fx_settings_are_repository_managed_on_every_machine(machine, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    root = tmp_path / "repo"
    (root / ".fx").mkdir(parents=True)
    (root / ".fx/settings.json").write_bytes((repo / ".fx/settings.json").read_bytes())
    home = tmp_path / "home"
    (home / ".fx").mkdir(parents=True)
    target = home / ".fx/settings.json"
    original = '{"effort":"high","models":{"codex":"existing-model"}}\n'
    target.write_text(original)
    effects = install(root, home, machine, ())
    assert effects, (
        "fx settings must be installed even without symlink inventory entries"
    )
    assert target.is_file() and not target.is_symlink()
    config = json.loads(target.read_text())
    assert config["effort"] == "high"
    assert config["models"]["codex"] == "existing-model"
    pi = json.loads((repo / ".pi/agent/models.json").read_text())["providers"][
        "ollama-cloud"
    ]
    provider = config["providers"]["ollama-cloud"]
    assert provider["base_url"] == pi["baseUrl"]
    assert provider["auth"] == {"type": "bearer", "env": "OLLAMA_API_KEY"}
    assert config["provider"] == "ollama-cloud"
    assert config["models"]["ollama-cloud"] in provider["model_metadata"]
    assert provider["model_metadata"] == {
        model["id"]: {
            "context_window": model["contextWindow"],
            "max_output_tokens": model["maxTokens"],
            "supports_vision": "image" in model["input"],
        }
        for model in pi["models"]
    }
    assert install(root, home, machine, ()) == ()
    machine_history.undo(root, home, machine)
    assert target.read_text() == original


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_antigravity_settings_are_repository_managed_on_every_machine(machine, tmp_path):
    repo = Path(__file__).resolve().parents[1]
    root = tmp_path / "repo"
    for layer in ("profiles/core", "profiles/desktop"):
        src = repo / layer / ".gemini/antigravity-cli/settings.json"
        dst = root / layer / ".gemini/antigravity-cli/settings.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    home = tmp_path / "home"
    target = home / ".gemini/antigravity-cli/settings.json"
    target.parent.mkdir(parents=True)
    original = (
        json.dumps(
            {
                "gcp": {"project": "ramp-495720", "location": "us"},
                "model": "Gemini 4 Neon (High)",
                "trustedWorkspaces": ["/tmp/work"],
            },
            indent=2,
        )
        + "\n"
    )
    target.write_text(original)

    effects = install(root, home, machine, ())

    assert effects
    assert target.is_file() and not target.is_symlink()
    assert target.stat().st_mode & 0o777 == 0o600
    config = json.loads(target.read_text())
    assert config["gcp"] == {"project": "ramp-495720", "location": "us"}
    assert config["model"] == "Gemini 4 Neon (High)"
    assert config["trustedWorkspaces"] == ["/tmp/work"]
    assert config["allowNonWorkspaceAccess"] is True
    assert config["colorScheme"] == "tokyo night"
    assert config["editorMode"] == "vim"
    assert config["statusLine"] == {
        "type": "command",
        "command": "bash $HOME/.claude/statusline-command.sh",
    }
    if machine == "remote":
        assert "notifications" not in config
    else:
        assert config["notifications"] is True
    assert install(root, home, machine, ()) == ()
    machine_history.undo(root, home, machine)
    assert target.read_text() == original


def test_antigravity_settings_refuse_symlinked_file(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    target = home / ".gemini/antigravity-cli/settings.json"
    target.parent.mkdir(parents=True)
    external = tmp_path / "external.json"
    external.write_text("{}\n")
    target.symlink_to(external)

    with pytest.raises(ValueError, match="regular settings file"):
        install(root, home, "remote", ())
    assert target.is_symlink()


@pytest.mark.parametrize("machine", ["remote", "home", "work"])
def test_claude_subagent_models_on_work_and_remote(machine, tmp_path):
    root = Path(__file__).resolve().parents[1]
    settings = json.loads(
        render(root, machine)[bundle_source(machine, "claude-settings.json")]
    )
    env = settings.get("env", {})
    target = ".claude/agents/Explore.md"
    specs = tuple(item for item in PROPOSED if item.target == target)
    assert specs, "Explore's model override must be managed by the installer"
    home = tmp_path / "home"
    home.mkdir()
    install(root, home, machine, specs)
    if machine == "home":
        assert "CLAUDE_CODE_SUBAGENT_MODEL" not in env
        assert not (home / target).exists()
    else:
        assert env["CLAUDE_CODE_SUBAGENT_MODEL"] == "opus"
        assert "CLAUDE_CODE_SUBAGENT_MODEL_FORCE" not in env
        agent = (home / target).read_text()
        assert "name: Explore\n" in agent
        assert "model: sonnet\n" in agent
        assert "tools: Read, Glob, Grep, Bash, WebFetch, WebSearch\n" in agent


def test_instruction_fragments_and_json_overlays_are_machine_scoped():
    root = Path(__file__).resolve().parents[1]
    remote = render(root, "remote")
    home = render(root, "home")
    work = render(root, "work")
    assert b'"context7-mcp"' in remote[bundle_source("remote", "opencode.json")]
    assert b'"convex"' not in remote[bundle_source("remote", "opencode.json")]
    assert b'"convex"' in work[bundle_source("work", "opencode.json")]
    home_agents = json.loads(home[bundle_source("home", "opencode.json")])["agents"]
    assert home_agents["general"]["model"] == "openai/gpt-6.2-sol#medium"
    assert home_agents["explore"]["model"] == "openai/gpt-6.2-sol#low"
    work_agents = json.loads(work[bundle_source("work", "opencode.json")])["agents"]
    assert work_agents["general"]["model"] == "openai/gpt-6.2-sol#medium"
    assert work_agents["explore"]["model"] == "openai/gpt-6.2-sol#low"
    remote_agents = json.loads(remote[bundle_source("remote", "opencode.json")]).get(
        "agents", {}
    )
    assert "general" not in remote_agents
    assert "explore" not in remote_agents
    assert (
        b'"SessionStart"' not in remote[bundle_source("remote", "claude-settings.json")]
    )
    assert b'"SessionStart"' in work[bundle_source("work", "claude-settings.json")]
    assert merge(
        {"mcp": {"a": 1}, "plugin": ["old"]}, {"mcp": {"b": 2}, "plugin": ["new"]}
    ) == {
        "mcp": {"a": 1, "b": 2},
        "plugin": ["new"],
    }


def test_changing_a_desktop_fragment_rebuilds_linked_prompt(tmp_path):
    root = tmp_path / "repo"
    home = tmp_path / "home"
    home.mkdir()
    core = root / "profiles/core"
    desktop = root / "profiles/desktop"
    (core / ".config/opencode").mkdir(parents=True)
    (desktop / ".config/opencode").mkdir(parents=True)
    (core / ".claude").mkdir()
    (root / ".claude").mkdir()
    (core / "instructions.md").write_text("Common instruction\n")
    fragment = desktop / "instructions.md"
    fragment.write_text("Desktop instruction\n")
    (desktop / "codex.md").write_text("Codex instruction\n")
    (core / ".config/opencode/opencode.json").write_text('{"mcp":{"base":{}}}')
    (desktop / ".config/opencode/opencode.json").write_text('{"mcp":{"desktop":{}}}')
    (core / ".claude/settings.json").write_text("{}")
    (root / ".claude/settings.json").write_text("{}")
    inventory = (
        Spec(
            bundle_source("home", "claude.md"), ".claude/CLAUDE.md", frozenset({"home"})
        ),
    )
    assert Build(bundle_source("home", "claude.md"), None) in install(
        root, home, "home", inventory
    )
    target = home / ".claude/CLAUDE.md"
    assert target.read_text() == "Common instruction\n\nDesktop instruction\n"

    fragment.write_text("Updated desktop instruction\n")
    assert Build(
        bundle_source("home", "claude.md"),
        "Common instruction\n\nDesktop instruction\n",
    ) in install(root, home, "home", inventory)
    assert target.read_text() == "Common instruction\n\nUpdated desktop instruction\n"
    assert install(root, home, "home", inventory) == ()

    machine_history.undo(root, home, "home")
    assert target.read_text() == "Common instruction\n\nDesktop instruction\n"
    assert (root / bundle_source("home", "claude.md")).read_text() == (
        "Common instruction\n\nDesktop instruction\n"
    )

    machine_history.undo(root, home, "home")
    assert not (home / ".claude/CLAUDE.md").exists()
    assert not (root / bundle_source("home", "claude.md")).exists()

    work = root / "profiles/work"
    (work / ".config/opencode").mkdir(parents=True)
    (work / "instructions.md").write_text("Work-only instruction\n")
    (work / "codex.md").write_text("Work-only Codex instruction\n")
    (work / ".claude").mkdir()
    (work / ".claude/settings.json").write_text('{"model":"work-only"}')
    (work / ".config/opencode/opencode.json").write_text(
        '{"mcp":{"work":{"type":"local"}}}'
    )
    work_bundle = render(root, "work")
    assert b"Work-only instruction" in work_bundle[bundle_source("work", "claude.md")]
    assert (
        b"Work-only Codex instruction" in work_bundle[bundle_source("work", "codex.md")]
    )
    assert b'"work"' in work_bundle[bundle_source("work", "opencode.json")]
    assert b'"work-only"' in work_bundle[bundle_source("work", "claude-settings.json")]
    assert (
        b"Work-only instruction"
        not in render(root, "home")[bundle_source("home", "claude.md")]
    )


def test_missing_source_blocks_a_link_before_installation():
    inventory = (
        Spec("profiles/core/CLAUDE.md", ".claude/CLAUDE.md", frozenset({"remote"})),
    )

    assert plan("remote", inventory, {}, available_sources=frozenset()) == (
        Conflict(".claude/CLAUDE.md", "missing source: profiles/core/CLAUDE.md"),
    )


def test_unmanaged_parent_link_blocks_child_installation():
    inventory = (
        Spec(
            "new/config.json", ".config/opencode/opencode.json", frozenset({"remote"})
        ),
    )

    assert plan(
        "remote", inventory, {".config/opencode": Unmanaged("symlink to elsewhere")}
    ) == (
        Conflict(
            ".config/opencode/opencode.json",
            "unmanaged parent .config/opencode: symlink to elsewhere",
        ),
    )


def test_managed_parent_link_blocks_child_installation():
    inventory = (Spec("new/skill", ".agents/skills/commit", frozenset({"remote"})),)

    assert plan("remote", inventory, {".agents/skills": Managed(".agents/skills")}) == (
        Conflict(
            ".agents/skills/commit",
            "managed parent link .agents/skills",
        ),
    )


def test_switch_and_interrupted_relink_are_replanned_from_observation():
    inventory = (
        Spec(
            "core/settings.json", ".claude/settings.json", frozenset({"remote", "home"})
        ),
        Spec("work/settings.json", ".claude/settings.json", frozenset({"work"})),
    )
    old = {".claude/settings.json": Managed("core/settings.json")}

    assert plan("work", inventory, old) == (
        Link(".claude/settings.json", "work/settings.json", "core/settings.json"),
    )
    assert plan("work", inventory, {}) == (
        Link(".claude/settings.json", "work/settings.json"),
    )
    installed = {".claude/settings.json": Managed("work/settings.json")}
    assert plan("work", inventory, installed) == ()
    assert plan("remote", inventory, installed) == (
        Link(".claude/settings.json", "core/settings.json", "work/settings.json"),
    )


def test_skill_inventory_covers_each_source_set():
    root = Path(__file__).resolve().parents[1]
    shared = {
        p.name
        for p in (root / "profiles/disabled-skills").iterdir()
        if (p / "SKILL.md").is_file() and not p.is_symlink()
    }
    active = {p.name for p in (root / "profiles/skills").iterdir() if p.is_dir()}
    assert active == {
        "where-are-we", "draft-msg", "full-send", "fc", "verify", "ui-review", "simple", "gnarus-review",
        "delegate-implementation", "herdr", "computer-use", "tts", "commit", "frontend-design", "fsm",
    }
    assert active.isdisjoint(shared)
    claude = {p.name for p in (root / ".claude.only/skills").iterdir() if p.is_dir()}
    # Keep land in the cleanup inventory after removing its archived source.
    assert "land" in SHARED_SKILLS
    assert shared | active == (set(SHARED_SKILLS) - {"land"}) | {
        "tts",
        "herdr",
        "full-send",
        "delegate-implementation",
        "verify",
        "computer-use",
    }
    assert claude == set(CLAUDE_SKILLS)
    assert {item.target for item in PROPOSED} >= {
        f".config/opencode/skills/{name}" for name in shared
    }
    assert {item.target for item in PROPOSED} >= {
        f".gemini/config/skills/{name}" for name in shared
    }


def test_opencode_migration_accounts_for_all_top_level_entries():
    root = Path(__file__).resolve().parents[1] / ".config/opencode"
    targets = {item.target for item in PROPOSED}
    # Runtime/package-manager state stays local to each machine.
    runtime = {"node_modules", "package.json", "package-lock.json", "bun.lock"}
    for child in root.iterdir():
        if child.name in runtime:
            continue
        if child.name in {"plugins", "skills", "tools"}:
            assert any(
                target.startswith(f".config/opencode/{child.name}/")
                for target in targets
            )
        else:
            assert f".config/opencode/{child.name}" in targets
    for directory in ("plugins", "skills", "tools"):
        for child in (root / directory).iterdir():
            # Installed skill links are local runtime state, not migration sources.
            if directory == "skills" and child.is_symlink():
                continue
            assert f".config/opencode/{directory}/{child.name}" in targets


def test_install_in_empty_home_is_idempotent_and_remote_excludes_desktop(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    effects = install(root, home, "remote")

    assert effects
    assert (home / ".claude/CLAUDE.md").resolve() == root / bundle_source(
        "remote", "claude.md"
    )
    assert (home / ".gemini/GEMINI.md").resolve() == root / bundle_source(
        "remote", "antigravity.md"
    )
    assert (home / ".config/opencode/opencode.json").resolve() == root / bundle_source(
        "remote", "opencode.json"
    )
    assert not (home / ".agents/skills/tts").exists()
    assert not (home / ".agents/skills/computer-use").exists()
    assert not (home / ".claude/skills/computer-use").exists()
    assert not (home / ".config/opencode/skills/computer-use").exists()
    assert not (home / ".gemini/config/skills/computer-use").exists()
    assert not (home / ".config/opencode/tools/screenshot.ts").exists()
    assert not (home / ".pi/agent/extensions/tmux-panes.ts").exists()
    assert install(root, home, "remote") == ()


@pytest.mark.parametrize("machine", ["home", "work"])
def test_install_desktop_in_empty_home_is_idempotent(tmp_path, machine):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    assert install(root, home, machine)
    assert (home / ".claude/CLAUDE.md").resolve() == root / bundle_source(
        machine, "claude.md"
    )
    assert (home / ".gemini/GEMINI.md").resolve() == root / bundle_source(
        machine, "antigravity.md"
    )
    assert not (home / ".agents/skills/tts").is_symlink()
    assert (home / ".claude/skills/computer-use/wayland.md").samefile(
        root / "profiles/skills/computer-use/wayland.md"
    )
    for target in (
        ".agents/skills/computer-use",
        ".config/opencode/skills/computer-use",
        ".gemini/config/skills/computer-use",
    ):
        assert not (home / target).is_symlink()
    assert (
        home / ".config/opencode/tools/screenshot.ts"
    ).resolve() == root / ".config/opencode/tools/screenshot.ts"
    assert (
        home / ".pi/agent/extensions/tmux-panes.ts"
    ).resolve() == root / ".pi/agent/extensions/tmux-panes.ts"
    assert (home / ".local/bin/ghostty").exists() == (machine == "work")
    assert install(root, home, machine) == ()


def test_switching_work_to_remote_removes_desktop_capabilities(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    install(root, home, "work")

    assert install(root, home, "remote")
    assert not (home / ".claude/skills/computer-use").is_symlink()
    assert not (home / ".config/opencode/commands/computer-use.md").is_symlink()
    assert not (home / ".claude/skills/tts").is_symlink()
    assert not (home / ".config/opencode/commands/tts.md").is_symlink()
    assert (home / ".claude/CLAUDE.md").resolve() == root / bundle_source(
        "remote", "claude.md"
    )
    assert not (home / ".agents/skills/tts").exists()
    assert not (home / ".config/opencode/tools/screenshot.ts").exists()
    assert not (home / ".config/opencode/plugins/tmux.ts").exists()
    assert not (home / ".pi/agent/extensions/tmux-panes.ts").exists()
    assert not (home / ".config/hypr").exists()
    assert install(root, home, "remote") == ()

    assert install(root, home, "home")
    assert not (home / ".agents/skills/tts").is_symlink()
    assert (home / ".config/opencode/tools/screenshot.ts").exists()
    assert not (home / ".local/bin/ghostty").exists()


def test_canonical_mcp_servers_reach_every_desktop_harness(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    install(root, home, "home")
    canonical = mcp_servers.servers(root, "home")
    assert set(canonical) == {"context7-mcp", "convex", "playwright"}

    expected_bundle = root / bundle_source("home", "mcp.json")
    assert (home / ".config/mcp/mcp.json").resolve() == expected_bundle
    assert (home / ".pi/agent/mcp.json").resolve() == expected_bundle
    assert json.loads((home / ".pi/agent/mcp.json").read_text())["mcpServers"] == canonical
    claude = json.loads((home / ".claude.json").read_text())
    assert claude["mcpServers"]["context7-mcp"] == canonical["context7-mcp"]
    assert claude["mcpServers"]["playwright"] == canonical["playwright"]
    antigravity = json.loads((home / ".gemini/config/mcp_config.json").read_text())
    assert antigravity["mcpServers"]["context7-mcp"] == canonical["context7-mcp"]
    assert antigravity["mcpServers"]["playwright"] == canonical["playwright"]
    codex = (home / ".codex/config.toml").read_text()
    assert "[mcp_servers.context7-mcp]" in codex
    assert "[mcp_servers.playwright]" in codex
    opencode = json.loads((home / ".config/opencode/opencode.json").read_text())
    playwright = canonical["playwright"]
    assert opencode["mcp"]["playwright"]["command"] == [
        playwright["command"],
        *playwright["args"],
    ]
    assert "context7-mcp" in opencode["mcp"]


def test_remote_machine_adds_visuals_only_to_opencode(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    install(root, home, "remote")
    canonical = mcp_servers.servers(root, "remote")
    assert set(canonical) == {"context7-mcp"}

    expected_bundle = root / bundle_source("remote", "mcp.json")
    assert (home / ".config/mcp/mcp.json").resolve() == expected_bundle
    assert (home / ".pi/agent/mcp.json").resolve() == expected_bundle
    pi_mcp = json.loads((home / ".pi/agent/mcp.json").read_text())["mcpServers"]
    assert set(pi_mcp) == {"context7-mcp"}
    claude = json.loads((home / ".claude.json").read_text())["mcpServers"]
    assert set(claude) == {"context7-mcp"}
    antigravity = json.loads((home / ".gemini/config/mcp_config.json").read_text())[
        "mcpServers"
    ]
    assert set(antigravity) == {"context7-mcp"}
    codex = (home / ".codex/config.toml").read_text()
    assert "[mcp_servers.context7-mcp]" in codex
    assert "[mcp_servers.playwright]" not in codex
    assert "[mcp_servers.convex]" not in codex
    opencode = json.loads((home / ".config/opencode/opencode.json").read_text())["mcp"]
    assert set(opencode) == {"context7-mcp", "visuals"}
    assert opencode["visuals"]["type"] == "local"
    assert "http://127.0.0.1:17331" in opencode["visuals"]["command"][-1]


def test_merging_keeps_the_harness_own_state():
    entries = {"playwright": {"command": "npx", "args": ["-y", "@playwright/mcp"]}}
    claude = json.loads(mcp_servers.claude_state('{"projects": {"/tmp": {}}}', entries))
    antigravity = json.loads(
        mcp_servers.antigravity_state(
            '{"mcpServers": {"local-tool": {"command": "local"}}}', entries
        )
    )
    codex = mcp_servers.codex_state(
        'model = "x"\n[projects."/tmp"]\ntrust_level = "trusted"\n', entries
    )

    assert claude["projects"] == {"/tmp": {}}
    assert claude["mcpServers"] == entries
    assert antigravity["mcpServers"]["local-tool"] == {"command": "local"}
    assert antigravity["mcpServers"]["playwright"] == entries["playwright"]
    assert 'model = "x"' in codex
    assert 'trust_level = "trusted"' in codex
    assert "[mcp_servers.playwright]" in codex


def test_merging_twice_changes_nothing():
    entries = {"playwright": {"command": "npx", "args": ["-y", "@playwright/mcp"]}}
    claude = mcp_servers.claude_state("", entries)
    antigravity = mcp_servers.antigravity_state("", entries)
    codex = mcp_servers.codex_state("", entries)

    assert mcp_servers.claude_state(claude, entries) == claude
    assert mcp_servers.antigravity_state(antigravity, entries) == antigravity
    assert mcp_servers.codex_state(codex, entries) == codex


def test_dev_machine_option_installs_into_sandbox_home(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    completed = subprocess.run(
        [str(root / "dev"), "--machine", "remote"],
        env={**os.environ, "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"},
        check=True,
        capture_output=True,
        text=True,
    )

    assert f"effects to {home}" in completed.stdout
    assert (home / ".claude/CLAUDE.md").resolve() == root / bundle_source(
        "remote", "claude.md"
    )
    assert not (home / ".config/opencode/tools/screenshot.ts").exists()


def test_install_conflict_leaves_sandbox_untouched(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    own = home / ".claude/CLAUDE.md"
    own.write_text("local instructions")

    with pytest.raises(ValueError, match="Can't install: 1 issue"):
        install(root, home, "remote")

    assert own.read_text() == "local instructions"
    assert not (home / ".config/opencode").exists()


def test_dev_explains_conflict_without_traceback(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude/CLAUDE.md").write_text("local instructions")

    completed = subprocess.run(
        [str(root / "dev"), "--machine", "home", "--home", str(home)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "Traceback" not in completed.stderr
    assert "Nothing changed." in completed.stderr
    assert str(home / ".claude/CLAUDE.md") in completed.stderr
    assert "A local file already exists here." in completed.stderr
    assert (home / ".claude/CLAUDE.md").read_text() == "local instructions"


def test_conflict_display_highlights_the_problem_and_next_step(tmp_path):
    conflict = Conflict(".config/opencode/opencode.json", "existing file")

    plain = format_conflicts((conflict,), tmp_path)
    colored = format_conflicts((conflict,), tmp_path, color=True)

    assert "\033[" not in plain
    assert "Can't install: 1 issue needs attention." in plain
    assert str(tmp_path / ".config/opencode/opencode.json") in plain
    assert "A local file already exists here." in plain
    assert "Next step: Move it aside before retrying." in plain
    assert "Nothing changed." in plain
    assert "\033[" in colored
    assert re.sub(r"\033\[[0-9;]*m", "", colored) == plain


def test_parent_conflicts_are_reported_once_per_parent(tmp_path):
    conflicts = (
        Conflict(".agents/skills/tdd", "managed parent link .agents/skills"),
        Conflict(".agents/skills/simple", "managed parent link .agents/skills"),
        Conflict(
            ".config/opencode/opencode.json",
            "unmanaged parent .config/opencode: symlink outside dotfiles",
        ),
    )

    text = format_conflicts(conflicts, tmp_path)

    assert "Can't install: 2 issues need attention." in text
    assert f"● {tmp_path / '.agents/skills'}\n" in text
    assert "This is a link into the repo; 2 files go inside it." in text
    assert "Next step: Remove the link before retrying." in text
    assert f"● {tmp_path / '.config/opencode'}\n" in text
    assert "(symlink outside dotfiles); 1 file goes inside it." in text
    assert "tdd" not in text


def test_preview_of_blocked_plan_exits_nonzero(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude/CLAUDE.md").write_text("local")

    completed = subprocess.run(
        ["python3", "-B", str(root / "machine_preview.py"), "remote"],
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "Preview only; nothing was installed." in completed.stdout
    assert "Nothing changed." not in completed.stdout


def test_effect_lines_color_verbs_when_requested():
    assert paint_effect("LINK   ~/.zshrc <- .zshrc", color=False) == (
        "LINK   ~/.zshrc <- .zshrc"
    )
    assert paint_effect("LINK   ~/.zshrc <- .zshrc", color=True) == (
        "\033[1;32mLINK\033[0m   ~/.zshrc <- .zshrc"
    )
    assert paint_effect("REMOVE   ~/.claude.json", color=True) == (
        "\033[1;31mREMOVE\033[0m   ~/.claude.json"
    )
    assert paint_effect("UNKNOWN   something", color=True) == "UNKNOWN   something"


def test_terminal_colors_respect_no_color_and_dumb_term(monkeypatch):
    class Terminal:
        def isatty(self):
            return True

    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    assert color_enabled(Terminal())
    monkeypatch.setenv("NO_COLOR", "")
    assert not color_enabled(Terminal())
    monkeypatch.delenv("NO_COLOR")
    monkeypatch.setenv("TERM", "dumb")
    assert not color_enabled(Terminal())


def test_install_summary_lists_each_effect(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    completed = subprocess.run(
        [str(root / "dev"), "--machine", "home", "--home", str(home)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )

    lines = completed.stdout.splitlines()
    count = int(re.findall(r"Applied (\d+) effects", lines[0])[0])
    assert len(lines) - 1 == count
    assert "  LINK   ~/.zshrc <- .zshrc" in lines
    assert any(line.startswith("  MERGE  ~/.claude.json (") for line in lines)


def test_effect_descriptions_show_each_effect_kind():
    build = Build(".machine-generated/home/claude.md", None)
    rebuilt = Build(bundle_source("work", "claude.md"), "old instructions\n")
    switch = Link(".claude/CLAUDE.md", "sources/claude.md", "other/claude.md")
    fresh = Link(".zshrc", ".zshrc", None)
    retired = Remove(".agents/skills/tts", "features/tts")

    assert _describe(build) == "BUILD  .machine-generated/home/claude.md"
    assert _describe(rebuilt) == "BUILD  .machine-generated/work/claude.md"
    assert _describe(switch) == (
        "LINK   ~/.claude/CLAUDE.md <- sources/claude.md (was -> other/claude.md)"
    )
    assert _describe(fresh) == "LINK   ~/.zshrc <- .zshrc"
    assert _describe(retired) == "REMOVE ~/.agents/skills/tts (was -> features/tts)"
    assert (
        _describe(mcp_servers.Merge(".claude.json", ("context7", "playwright")))
        == "MERGE  ~/.claude.json (context7, playwright)"
    )


def test_undo_restores_the_last_installed_machine(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    install(root, home, "work")
    install(root, home, "remote")

    when, restored = machine_history.undo(root, home, "remote")

    assert isinstance(when, str) and when
    assert restored
    assert (home / ".claude/CLAUDE.md").resolve() == root / bundle_source(
        "work", "claude.md"
    )
    assert not (home / ".agents/skills/tts").is_symlink()
    assert (
        home / ".config/opencode/tools/screenshot.ts"
    ).resolve() == root / ".config/opencode/tools/screenshot.ts"
    with pytest.raises(machine_history.NothingToUndo):
        machine_history.undo(root, home, "remote")


def test_undo_clears_the_run_from_the_journal(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    install(root, home, "home")

    when, restored = machine_history.undo(root, home, "home")
    assert when and restored
    assert not (home / ".claude/CLAUDE.md").exists()
    assert not (home / ".zshrc").exists()
    assert not (home / machine_history.HISTORY).read_text()

    with pytest.raises(machine_history.NothingToUndo):
        machine_history.undo(root, home, "home")


def test_undo_refuses_paths_changed_behind_the_installer(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()
    install(root, home, "remote")
    target = home / ".claude/CLAUDE.md"
    target.unlink()
    target.symlink_to("/nowhere")

    with pytest.raises(machine_history.PathChanged):
        machine_history.undo(root, home, "remote")


def test_dev_undo_reports_the_restored_effects(tmp_path):
    root = Path(__file__).resolve().parents[1]
    home = tmp_path / "home"
    home.mkdir()

    first = subprocess.run(
        [str(root / "dev"), "--machine", "home", "--home", str(home)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )
    applied = int(re.findall(r"Applied (\d+) effects", first.stdout)[0])

    undo = subprocess.run(
        [str(root / "dev"), "undo", "--machine", "home", "--home", str(home)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=True,
    )
    lines = undo.stdout.splitlines()

    assert f"Undid {applied} effects on {home}" in lines[0]
    assert "install was" in lines[0]
    assert len(lines) - 1 == applied
    assert "  REMOVE   ~/.zshrc" in lines
    assert not (home / ".claude/CLAUDE.md").exists()
    assert not (home / ".zshrc").exists()

    again = subprocess.run(
        [str(root / "dev"), "undo", "--machine", "home", "--home", str(home)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )

    assert again.returncode == 1
    assert "Nothing to undo for home." in again.stderr
