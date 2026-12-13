"""Build RGBA sprites and horizontal atlases at integer pixel coordinates."""

from collections.abc import Sequence

from PIL import Image

from .palettes import get_palette

Grid = list[str] | list[list[int]]


def render_sprite(
    grid: Grid, palette: str = "pico8", legend: dict[str, int] | None = None, scale: int = 1
) -> Image.Image:
    """Render a rectangular grid. Use -1 for transparency, or '.' in character rows."""
    if not grid or not grid[0] or any(len(row) != len(grid[0]) for row in grid):
        raise ValueError("Expected a non-empty rectangular grid")
    if type(scale) is not int or scale < 1:
        raise ValueError("scale must be a positive integer")
    colors = get_palette(palette)
    symbols = {char: i for i, char in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUV")}
    symbols.update({".": -1, " ": -1})
    symbols.update(legend or {})
    characters = isinstance(grid[0], str)
    if not characters and legend:
        raise ValueError("legend applies only to character maps")
    width, height = len(grid[0]), len(grid)
    result = Image.new("RGBA", (width, height))
    pixels = result.load()
    for y, row in enumerate(grid):
        if isinstance(row, str) != characters:
            raise ValueError("Use either character rows or index rows throughout")
        for x, cell in enumerate(row):
            index = symbols.get(cell) if characters else cell
            if type(index) is not int or not -1 <= index < len(colors):
                raise ValueError(f"Invalid symbol or palette index {cell!r} at ({x}, {y})")
            if index != -1:
                pixels[x, y] = (*colors[index], 255)
    if scale == 1:
        return result
    return result.resize((width * scale, height * scale), Image.Resampling.NEAREST)


def stitch_frames(frames: Sequence[Image.Image]) -> Image.Image:
    """Place equal-sized frames left to right with no padding or alpha blending."""
    if not frames:
        raise ValueError("At least one frame is required")
    width, height = frames[0].size
    if not width or not height or any(frame.size != (width, height) for frame in frames):
        raise ValueError("All frames must have the same non-zero dimensions")
    sheet = Image.new("RGBA", (width * len(frames), height))
    for i, frame in enumerate(frames):
        sheet.paste(frame.convert("RGBA"), (i * width, 0))
    return sheet
