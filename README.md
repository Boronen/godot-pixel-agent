# godot-pixel-agent [![CI](https://github.com/Boronen/godot-pixel-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Boronen/godot-pixel-agent/actions/workflows/ci.yml)

## Visual showcase

| Fire Explosion | Arcane Slash | Hit Sparks |
| :---: | :---: | :---: |
| ![Fireball erupting into a smoke ring](assets/showcase/fire_explosion.gif) | ![Violet and cyan arc trail](assets/showcase/arcane_slash.gif) | ![White and yellow impact burst](assets/showcase/hit_sparks.gif) |
| **Plasma Fireball** | **Knight Walk Cycle** | **Quantized Retro Sprite** |
| ![Blue plasma projectile](assets/showcase/plasma_fireball.gif) | ![Walking knight with a red plume](assets/showcase/knight_walk.gif) | ![Floating four-color crystal](assets/showcase/quantized_retro_sprite.gif) |

Draw transparent sprites, generate effects, and export a PNG plus a Godot 4.3+ [SpriteFrames](https://docs.godotengine.org/en/4.3/classes/class_spriteframes.html) resource. Use Python or connect Codex, Claude Code or Cursor to five local MCP tools. No API key is required.

The gallery uses 4× nearest-neighbor scaling. [View still frames](docs/examples.png) or regenerate all six GIFs with `uv run examples/generate_showcase.py`.

## Quick start

Install [uv](https://docs.astral.sh/uv/) and use Python 3.11 or newer. From this checkout, replace `/games/my-game` with the directory containing your `project.godot`.

```sh
uvx --from . godot-pixel-agent init "/games/my-game"
```

`init` detects `.claude/` and `.codex/`, copies [SKILL.md](SKILL.md) into each detected client's `skills/godot-pixel-agent/` folder and prints the matching MCP configuration. Merge the snippet into the indicated file and restart the client. Existing configurations stay untouched. Use `--force` to replace a customized skill.

If neither directory exists, the default is Codex. Override detection with `--agent claude`, `--agent codex` or `--agent both`. To install the CLI permanently, run `uv tool install .` and use `godot-pixel-agent init` from your game directory.

To start the stdio server directly against the included demo, run

```sh
uvx --from . godot-pixel-agent --project-root examples/demo
```

It waits for MCP messages on standard input. Press Ctrl+C to stop it. These commands use the local checkout, so no PyPI release is required.

## Live browser preview

```sh
uvx --from . godot-pixel-agent --preview examples/demo/pixel/explosion.png
```

Open the printed `preview.html` path in a browser. The file embeds its PNG, CSS and JavaScript and works offline. Inspect frames at 1×, 2×, 4× or 8×, toggle the pixel grid, change the background and adjust FPS. Click a thumbnail or scrub to pause. Space toggles playback and the arrow keys step between frames when focus is outside the controls.

The player reads frame count and speed from the matching exported `.tres`. For another horizontal PNG, pass `--frames 6 --fps 20`. Preview playback repeats for inspection without changing Godot's loop flag. Choose `--output fx/slash.html` to keep multiple previews in the same folder. The default `preview.html` is replaced on each run.

## Godot demo

Open [examples/demo/project.godot](examples/demo/project.godot) in Godot and press **F5**. A timer replays the two one-shots after they finish.

To regenerate the examples from the repository root, run these scripts.

```sh
uv run examples/knight_walk.py
uv run examples/vfx_pack.py
```

Each script accepts an optional path to the folder containing your `project.godot`, for example `uv run examples/vfx_pack.py "/games/My Project"`. The scripts replace matching files under `res://pixel/`.

| Files under `pixel/` | Animation | Cell | Frames | FPS | Loop |
| --- | --- | --- | --- | --- | --- |
| [knight_walk.tres](examples/demo/pixel/knight_walk.tres) · [PNG](examples/demo/pixel/knight_walk.png) | `walk` | 24×24 | 4 | 8 | Yes |
| [explosion.tres](examples/demo/pixel/explosion.tres) · [PNG](examples/demo/pixel/explosion.png) | `explosion` | 48×48 | 6 | 20 | No |
| [slash.tres](examples/demo/pixel/slash.tres) · [PNG](examples/demo/pixel/slash.png) | `slash` | 48×48 | 6 | 20 | No |

## Connect an agent

Replace `/code/godot-pixel-agent` with the absolute checkout path and `/games/my-game` with the Godot project root. On Windows, forward slashes work in both configuration formats, for example `C:/games/my-game`. Make sure the client can find `uvx` on its PATH.

### [Codex](https://developers.openai.com/codex/mcp/)

Add this table to `~/.codex/config.toml`.

```toml
[mcp_servers.godot_pixel_agent]
command = "uvx"
args = ["--from", "/code/godot-pixel-agent", "godot-pixel-agent", "--project-root", "/games/my-game"]
```

### [Claude Code](https://code.claude.com/docs/en/mcp) and Cursor

Merge this server into the project's `.mcp.json` for Claude Code or `.cursor/mcp.json` for Cursor.

```json
{
  "mcpServers": {
    "godot-pixel-agent": {
      "command": "uvx",
      "args": ["--from", "/code/godot-pixel-agent", "godot-pixel-agent", "--project-root", "/games/my-game"]
    }
  }
}
```

Restart the client and check that all five tools appear. The [agent guide](SKILL.md) covers grid discipline, timing and Godot integration.

Try asking the agent to do either of the following.

> Create a 24×24 knight with a red plume using Endesga-32. Draw four walking poses, keep both boots on the same baseline, then export a looping walk at 8 FPS to art/knight.

> Generate a six-frame arcane slash and fire explosion under fx/. Use 48×48 cells, 20 FPS and loop=false. Return both resource paths.

## MCP tools

All file arguments are project-relative or `res://` paths. The project root defaults to the server's working directory. Existing output files are replaced. Each sheet contains a single animation, with equal-sized frames ordered left to right.

| Tool | Required arguments | Result |
| --- | --- | --- |
| `create_pixel_sprite` | `grid`, `output` ending in `.png` | `image` URI |
| `quantize_image_to_palette` | `input_path`, `output` ending in `.png` | `image` URI |
| `build_spritesheet_and_tres` | ordered `frame_paths`, extensionless `output` | `sheet` and `resource` URIs, defaults to 10 FPS and looping |
| `generate_pixel_vfx` | `effect`, extensionless `output` | `sheet` and `resource` URIs plus the selected `seed`, defaults to 20 FPS and one-shot |
| `preview_animation` | `sheet` PNG, `frame_count` if no companion resource exists | `preview` URI for an offline player, optional `fps` and `output` |

Pass `preview: true` to either sheet-producing tool to generate a sibling `preview.html` in the same call. The Python exporter accepts `preview=True`.

Sprite grids accept character rows or integer rows. Palette indices start at zero. Use `.` or a space for transparency in strings and `-1` in integer grids. Symbols `0–9` and `A–V` address indices 0–31. Supply a `legend` to override symbols and an integer `scale` for nearest-neighbor enlargement.

Example arguments for `generate_pixel_vfx`

```json
{
  "effect": "explosion",
  "output": "fx/poison_pop",
  "animation": "pop",
  "palette": "poison",
  "size": 48,
  "frame_count": 6,
  "fps": 20,
  "loop": false,
  "seed": 7,
  "intensity": 1.4,
  "preview": true
}
```

Use `explosion`, `slash` or `hit_spark` for one-shots. For `projectile` and `fireball`, set `loop=true` to animate a centered projectile moving toward the right. Move the node in Godot. VFX support 3–120 frames and 16–512 pixels per side. The MCP generator limits sheet width to 16,384 pixels.

## Python API

Run Python scripts from this checkout with `uv run path/to/script.py`. The rendering modules work independently of the MCP server.

### Character sprite

```python
from godot_pixel_agent.sprite_builder import render_sprite

helmet = render_sprite(
    ["..####..", ".#wwmm#.", "#wmmmm#.", "#mm####.", "#ms#cc#.", ".#ssmm#.", "..####.."],
    palette="endesga32",
    legend={"#": 25, "w": 19, "m": 20, "s": 22, "c": 18},
)
helmet.save("helmet.png")
```

For a complete walk cycle, see [knight_walk.py](examples/knight_walk.py). Use `stitch_frames(frames)` for a sheet alone or `export_animation` for the PNG and resource together.

### Pixel VFX

```python
from godot_pixel_agent.godot_exporter import export_animation
from godot_pixel_agent.vfx_generator import generate_vfx

frames = generate_vfx("hit_spark", frame_count=6, size=48, seed=7, intensity=1.4)
paths = export_animation(
    frames, "examples/demo", "pixel/impact", animation="impact", fps=20, loop=False, preview=True
)
print(paths["resource"])  # res://pixel/impact.tres
```

Omitting `seed` selects a new variation for the entire sequence. Reuse an integer seed with the same settings for consistent motion. Use `seed=0` for the v0.1.0 defaults. Positive `intensity` controls particle density and the size of painted clusters or trails. Try 0.5 for a lighter effect, 1.0 for the default and 2.0 for a stronger effect.

### Palettes

Use `pico8`, [`endesga32`](https://lospec.com/palette-list/endesga-32) by ENDESGA, or `gameboy` for retro sprites. Effect ramps include `fire` (lava), `arcane` (plasma), `poison` (slime) and `hit_spark` (red to white). See [palettes.py](src/godot_pixel_agent/palettes.py) for exact index order.

`quantize_image(image, "pico8", alpha_threshold=128)` returns a new RGBA image at the original size. It uses exact nearest RGB distance without dithering. Pixels below the threshold become transparent, and the rest become fully opaque.

## Use in Godot

1. Generate assets directly in your project or copy the example `pixel/` directory intact. The resource points to the PNG through its `res://` path.
2. Wait for Godot to import the PNG. Drag the `.tres` onto **Sprite Frames** on an `AnimatedSprite2D` node. Set **Texture Filter** to **Nearest** and use integer scaling.
3. Choose the animation name or call `play("walk")`. One-shots hold their last frame. Hide or free a finished effect, as in this script for a disposable `AnimatedSprite2D`.

```gdscript
extends AnimatedSprite2D

func _ready() -> void:
    animation_finished.connect(queue_free)
    play("explosion")
```

## Development

```sh
uv sync
uv run pytest
uv run ruff check
uv build
```

The tests cover palette snapping, grids, effects, stitching, resource serialization, examples and a real MCP stdio round trip. Set the `GODOT` environment variable to a Godot 4.3+ executable or put `godot4` or `godot` on PATH for the optional headless import and playback test. It runs in a temporary project.

[MIT license](LICENSE)
