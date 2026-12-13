"""Local FastMCP server. All tool paths are relative to one project root."""

import argparse
from pathlib import Path

from fastmcp import FastMCP
from PIL import Image

from .godot_exporter import export_animation, project_path
from .initializer import init_project
from .palettes import PALETTES, quantize_image
from .previewer import preview_animation as write_preview
from .sprite_builder import Grid, render_sprite
from .vfx_generator import Effect, generate_vfx, resolve_seed

_MAX_PIXELS = 16_777_216


def create_server(project_root: str | Path = ".") -> FastMCP:
    root = Path(project_root).resolve()
    if not root.is_dir():
        raise ValueError(f"Project root must be an existing directory: {root}")
    mcp = FastMCP(
        "godot-pixel-agent",
        instructions="Use project-relative or res:// paths. Outputs replace existing files. "
        f"Palettes: {', '.join(PALETTES)}.",
    )

    def save(image: Image.Image, output: str) -> dict[str, str]:
        target = project_path(root, output)
        if target.suffix.lower() != ".png":
            raise ValueError("output must end in .png")
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, format="PNG")
        return {"image": "res://" + target.relative_to(root).as_posix()}

    @mcp.tool
    def create_pixel_sprite(
        grid: Grid,
        output: str,
        palette: str = "pico8",
        legend: dict[str, int] | None = None,
        scale: int = 1,
    ) -> dict[str, str]:
        """Draw a PNG from rectangular character strings or integer rows.
        Characters 0-9,A-V index the palette. Dot, space or index -1 is transparent.
        Supply a legend mapping custom characters to indices. Scale is a positive integer.
        """
        if grid and len(grid) * len(grid[0]) * scale**2 > _MAX_PIXELS:
            raise ValueError("Sprite exceeds 16 megapixels")
        return save(render_sprite(grid, palette, legend, scale), output)

    @mcp.tool
    def generate_pixel_vfx(
        effect: Effect,
        output: str,
        size: int = 48,
        frame_count: int = 6,
        palette: str | None = None,
        seed: int | None = None,
        intensity: float = 1.0,
        animation: str | None = None,
        fps: float = 20,
        loop: bool = False,
        preview: bool = False,
    ) -> dict[str, str | int]:
        """Generate a horizontal PNG and SpriteFrames .tres using an extensionless output path.
        Size 16-512, frames 3-120. Defaults to a one-shot named after the effect.
        Set loop=true for continuous projectile or fireball flight.
        Set preview=true for a sibling preview.html. Positive intensity controls mass
        and debris. Reuse the returned seed to reproduce the same variation.
        """
        if size * frame_count > 16384:
            raise ValueError("Reduce size or frame_count to keep the sheet within 16384 pixels")
        seed = resolve_seed(seed)
        frames = generate_vfx(
            effect,
            size=size,
            frame_count=frame_count,
            palette=palette,
            seed=seed,
            intensity=intensity,
        )
        files = export_animation(
            frames,
            root,
            output,
            animation=effect if animation is None else animation,
            fps=fps,
            loop=loop,
            preview=preview,
        )
        return {**files, "seed": seed}

    @mcp.tool
    def build_spritesheet_and_tres(
        frame_paths: list[str],
        output: str,
        animation: str = "default",
        fps: float = 10,
        loop: bool = True,
        preview: bool = False,
    ) -> dict[str, str]:
        """Pack equal-sized frames in playback order into a PNG and .tres.
        Use an extensionless output path. Set loop=false for one-shot effects.
        Set preview=true to also save a sibling preview.html.
        """
        frames = []
        for path in frame_paths:
            with Image.open(project_path(root, path)) as image:
                if frames and image.size != frames[0].size:
                    raise ValueError("All frames must have the same dimensions")
                if image.width * image.height * len(frame_paths) > _MAX_PIXELS:
                    raise ValueError("Sheet exceeds 16 megapixels")
                frames.append(image.convert("RGBA"))
        return export_animation(
            frames, root, output, animation=animation, fps=fps, loop=loop, preview=preview
        )

    @mcp.tool
    def preview_animation(
        sheet: str,
        frame_count: int | None = None,
        fps: float | None = None,
        output: str | None = None,
    ) -> dict[str, str]:
        """Create a self-contained HTML player for a horizontal PNG. Defaults to preview.html
        alongside the PNG. Supply frame_count if no exported .tres accompanies the sheet.
        """
        source = project_path(root, sheet)
        if output is None:
            output = source.with_name("preview.html").relative_to(root).as_posix()
        target = write_preview(source, frame_count, fps, project_path(root, output))
        return {"preview": "res://" + target.relative_to(root).as_posix()}

    @mcp.tool
    def quantize_image_to_palette(
        input_path: str,
        output: str,
        palette: str = "pico8",
        alpha_threshold: int = 128,
    ) -> dict[str, str]:
        """Snap an image to exact palette colors and save as PNG. Alpha below threshold becomes clear."""
        with Image.open(project_path(root, input_path)) as image:
            if image.width * image.height > _MAX_PIXELS:
                raise ValueError("Image exceeds 16 megapixels")
            result = quantize_image(image, palette, alpha_threshold=alpha_threshold)
        return save(result, output)

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Godot pixel art MCP server over stdio.")
    init = parser.add_subparsers(dest="command").add_parser("init", help="Install the agent skill")
    init.add_argument("directory", nargs="?", type=Path, default=Path.cwd())
    init.add_argument("--agent", choices=["claude", "codex", "both"], help="Override detection")
    init.add_argument("--force", action="store_true", help="Replace a customized SKILL.md")
    parser.add_argument(
        "--preview", type=Path, metavar="SHEET", help="Generate offline HTML for a PNG and exit"
    )
    parser.add_argument("--frames", type=int, help="Frame count when previewing a standalone PNG")
    parser.add_argument("--fps", type=float, help="Override preview playback speed")
    parser.add_argument(
        "--output", type=Path, help="Preview HTML path (default: adjacent preview.html)"
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Directory corresponding to res:// (default: current directory)",
    )
    args = parser.parse_args()
    try:
        if args.command == "init":
            init_project(args.directory, args.agent, force=args.force)
            return
        if args.preview:
            print(write_preview(args.preview, args.frames, args.fps, args.output).resolve())
            return
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if any(value is not None for value in (args.frames, args.fps, args.output)):
        parser.error("--frames, --fps and --output require --preview")
    if not args.project_root.is_dir():
        parser.error("--project-root must point to an existing directory")
    create_server(args.project_root).run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
