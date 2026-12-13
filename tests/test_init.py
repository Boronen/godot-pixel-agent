import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from godot_pixel_agent.initializer import init_project

SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"


@pytest.mark.parametrize("client", ["claude", "codex"])
def test_init_cli_detects_client(tmp_path, client):
    project = tmp_path / "sample project"
    (project / f".{client}").mkdir(parents=True)
    result = subprocess.run(
        [sys.executable, "-m", "godot_pixel_agent.server", "init", project],
        capture_output=True,
        text=True,
        check=True,
    )
    target = project / f".{client}/skills/godot-pixel-agent/SKILL.md"
    assert target.read_text(encoding="utf-8") == SKILL.read_text(encoding="utf-8")
    if client == "codex":
        snippet = result.stdout.split("Merge into .codex/config.toml\n")[1]
        entry = tomllib.loads(snippet)["mcp_servers"]["godot_pixel_agent"]
    else:
        snippet = result.stdout.split("Merge into .mcp.json\n")[1]
        entry = json.loads(snippet)["mcpServers"]["godot-pixel-agent"]
    assert entry["command"] in {"uvx", "godot-pixel-agent"}
    assert entry["args"][-2:] == ["--project-root", str(project.resolve())]


def test_empty_project_override_and_customized_skill(tmp_path):
    init_project(tmp_path)
    target = tmp_path / ".codex/skills/godot-pixel-agent/SKILL.md"
    assert target.is_file()
    target.write_text("custom")
    init_project(tmp_path, "both")
    assert target.read_text() == "custom"
    assert (tmp_path / ".claude/skills/godot-pixel-agent/SKILL.md").is_file()
    init_project(tmp_path, force=True)
    assert target.read_text(encoding="utf-8") == SKILL.read_text(encoding="utf-8")
