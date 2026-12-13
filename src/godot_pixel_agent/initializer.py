"""Install the agent skill and print configuration without rewriting user config."""

import json
from pathlib import Path


def init_project(directory: Path, agent: str | None = None, *, force: bool = False) -> None:
    root = directory.resolve()
    clients = ("codex", "claude")
    if agent is None:
        selected = [client for client in clients if (root / f".{client}").is_dir()]
        if not selected:
            selected = ["codex"]
            print(
                "No client directory found. Defaulting to Codex. Use --agent claude for Claude Code."
            )
    else:
        selected = clients if agent == "both" else [agent]

    # Wheels include the root skill via Hatch's force-include. Editable installs
    # read it directly from the checkout.
    source = Path(__file__).with_name("SKILL.md")
    checkout = Path(__file__).resolve().parents[2]
    if not source.is_file():
        source = checkout / "SKILL.md"
    content = source.read_text(encoding="utf-8")
    entry = {"command": "godot-pixel-agent", "args": ["--project-root", str(root)]}
    for path in (Path.cwd(), checkout):
        if (path / "src/godot_pixel_agent/server.py").is_file() and (
            path / "pyproject.toml"
        ).is_file():
            entry = {
                "command": "uvx",
                "args": ["--from", str(path), "godot-pixel-agent", *entry["args"]],
            }
            break

    for client in selected:
        target = root / f".{client}" / "skills/godot-pixel-agent/SKILL.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and not force and target.read_text(encoding="utf-8") != content:
            print(f"Kept customized {target}. Use --force to replace it.")
        else:
            target.write_text(content, encoding="utf-8")
            print(f"Installed {target}")
        if client == "codex":
            print("Merge into .codex/config.toml\n[mcp_servers.godot_pixel_agent]")
            for key, value in entry.items():
                print(f"{key} = {json.dumps(value, ensure_ascii=False)}")
        else:
            print("Merge into .mcp.json")
            print(
                json.dumps(
                    {"mcpServers": {"godot-pixel-agent": entry}}, indent=2, ensure_ascii=False
                )
            )
