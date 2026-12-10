#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pyyaml"]
# ///
"""Checks that every agent can install the skill: `uv run tests/test_package.py`.

Codex and the Agent Plugins standard only find skills in skills/<name>/. The installers copy that folder and nothing
else, so it has to work on its own.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[1]
SKILL = ROOT / "skills/banana-audio"


def test_manifests():
    portable, claude, market = (
        json.loads((ROOT / name).read_text(encoding="utf-8"))
        for name in ("plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json")
    )
    (entry,) = market["plugins"]
    assert portable["name"] == claude["name"] == entry["name"] == SKILL.name
    assert portable["description"] == claude["description"] == entry["description"]
    assert (ROOT / entry["source"]).samefile(ROOT)
    # Claude Code keeps its users on a version until that string changes. Without one, every push reaches them.
    assert re.fullmatch(r"\d+\.\d+\.\d+", portable["version"]) and "version" not in claude and "version" not in entry
    print("  the manifests agree")
    return portable


def test_skill(license):
    assert [path.parent for path in ROOT.glob("**/SKILL.md")] == [SKILL], "one skill, in the standard place"
    _, header, body = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
    header = yaml.safe_load(header)
    assert header["name"] == SKILL.name and header["license"] == license
    assert len(header["description"]) <= 1024 and len(header["compatibility"]) <= 500, "the limits of the standard"
    assert len(body.encode()) <= 24000, "Antigravity loads no more than that"
    for link in re.findall(r"\]\(([^)]+)\)", body):
        assert link.startswith("https://"), f"{link}: an installed skill does not bring other files along"
    for path in set(re.findall(r"\bscripts/[\w.]+", body)):
        assert (SKILL / path).is_file(), path
    print("  SKILL.md keeps to the standard's limits and refers to nothing that is not installed with it")


def test_alone():
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(shutil.copytree(SKILL, Path(folder) / "copy", ignore=shutil.ignore_patterns("__pycache__")))
        assert sorted(str(p.relative_to(copy)) for p in copy.rglob("*") if p.is_file()) == [
            "SKILL.md",
            "scripts/banana_audio.py",
        ]
        done = subprocess.run(
            [sys.executable, copy / "scripts/banana_audio.py", "--help"], capture_output=True, text=True
        )
        assert done.returncode == 0 and "erase" in done.stdout, done.stderr
    print("  the folder works on its own")


if __name__ == "__main__":
    test_skill(test_manifests()["license"])
    test_alone()
    print("all good")
