"""Merge tracked Antigravity CLI settings into its locally writable file."""

import json
from pathlib import Path

from machine_bundle import MACHINES, merge
from mcp_servers import Merge

CONFIG = ".gemini/antigravity-cli/settings.json"


def desired(root: Path, machine: str) -> dict:
    """Compose the tracked Antigravity CLI settings for a machine."""
    if machine not in MACHINES:
        raise ValueError(f"unknown machine: {machine}")
    layers = [root / "profiles/core" / CONFIG]
    if machine != "remote":
        layers.append(root / "profiles/desktop" / CONFIG)
    layers.append(root / f"profiles/{machine}" / CONFIG)
    settings: dict = {}
    for layer in layers:
        if layer.exists():
            settings = merge(settings, json.loads(layer.read_text()))
    return settings


def pending(root: Path, home: Path, machine: str) -> tuple[Merge, ...]:
    settings = desired(root, machine)
    if not settings:
        return ()
    target = home / CONFIG
    if target.is_symlink():
        raise ValueError(f"antigravity requires a regular settings file: {target}")
    previous = target.read_text() if target.exists() else None
    current = json.loads(previous) if previous and previous.strip() else {}
    updated = merge(current, settings)
    if updated == current:
        return ()
    return (
        Merge(
            CONFIG,
            tuple(sorted(settings)),
            previous,
            json.dumps(updated, indent=2) + "\n",
        ),
    )


def apply(root: Path, home: Path, machine: str) -> tuple[Merge, ...]:
    effects = pending(root, home, machine)
    for effect in effects:
        target = home / effect.target
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(effect.updated)
        target.chmod(0o600)
    return effects
