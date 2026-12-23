import json
from pathlib import Path

from machine_bundle import bundle_source, render

ROOT = Path(__file__).resolve().parents[1]


def test_where_are_we_report_layout():
    skill = (ROOT / "profiles/skills/where-are-we/SKILL.md").read_text()
    labels = [
        line.split("** ", 1)[0] if line.startswith("**") else line
        for line in skill.splitlines()
        if line.startswith(("**", "#"))
    ]
    assert labels == ["**Goal:", "**Status:", "### Progress", "### Remaining", "### Blockers", "**Next:"]


def test_opencode_uses_only_explicitly_composed_skills():
    assert (
        "export OPENCODE_DISABLE_CLAUDE_CODE_SKILLS=true"
        in (ROOT / ".zshrc").read_text()
    )


def test_commit_skills_reach_subscription_fallback_without_model_wrapper():
    for source in (
        "profiles/disabled-skills/commit/SKILL.md",
        ".claude.only/skills/commit/SKILL.md",
    ):
        skill = (ROOT / source).read_text()
        assert "git-ac -y -- <paths>" in skill
        assert "Codex subscription" in skill
        assert "Ollama" in skill
        assert "context: fork" not in skill
        assert "delegate to" not in skill


def test_opencode_explicit_commit_agent_uses_openai():
    agent = (ROOT / ".config/opencode/agent/commit.md").read_text()
    assert "model: openai/gpt-6-luna" in agent


def test_minimal_prompt_reaches_every_harness():
    expected = (
        "Never read, display, or hardcode secrets.\n\n"
        "Always squash-merge branches and pull requests.\n\n"
        "Use `git wt` to create and remove worktrees.\n"
    )
    for machine in ("remote", "home", "work"):
        bundle = render(ROOT, machine)
        for name in ("antigravity.md", "claude.md", "codex.md", "pi.md"):
            assert bundle[bundle_source(machine, name)].decode() == expected
        opencode = json.loads(bundle[bundle_source(machine, "opencode.json")])
        assert opencode["instructions"] == ["~/.pi/agent/APPEND_SYSTEM.md"]
        claude = json.loads(bundle[bundle_source(machine, "claude-settings.json")])
        assert claude["syncClaudeAiSkills"] is False
        assert claude["env"]["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
        assert "outputStyle" not in claude
        assert "output-style.sh" not in json.dumps(claude["hooks"])
