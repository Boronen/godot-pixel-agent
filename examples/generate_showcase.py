"""Rebuild the six README animations from the package's native pixel grids."""

from pathlib import Path

from knight_walk import knight_frame
from PIL import Image, ImageDraw

from godot_pixel_agent.palettes import quantize_image
from godot_pixel_agent.sprite_builder import render_sprite
from godot_pixel_agent.vfx_generator import generate_vfx

DEST = Path(__file__).resolve().parents[1] / "assets/showcase"
BACKGROUND = "#171527"


def retro_sprite(i: int) -> Image.Image:
    """A floating, faceted gem with a moving glint, reduced to four Game Boy colors."""
    crystal = render_sprite(
        [
            ".......###.......",
            "......#7A9#......",
            ".....#77AA9#.....",
            "....#77AA999#....",
            "...#77AAA9994#...",
            "..#77AAAA99944#..",
            ".#77AAAAA999444#.",
            "#777AAAAA9994444#",
            "#77AA777AAA99444#",
            "#7A7766666555944#",
            ".#7666666555594#.",
            "..#66666555554#..",
            "...#666655554#...",
            "....#6665554#....",
            ".....#66554#.....",
            "......#655#......",
            ".......#5#.......",
            "........#........",
        ],
        legend={"#": 0, "A": 8, "9": 2, "4": 0, "6": 4, "5": 1},
    )
    image = Image.new("RGBA", (48, 48))
    lift = [0, 1, 2, 3, 3, 2, 1, 0][i]
    image.alpha_composite(crystal, (16, 13 - lift))
    draw = ImageDraw.Draw(image)
    draw.ellipse((14 + lift, 35, 34 - lift, 37), fill="#123121")
    for x, y, delay in [(12, 19, 0), (34, 11, 3), (33, 28, 6)]:
        radius = [0, 1, 3, 2, 1, 0, 0, 0][(i + delay) % 8]
        if radius:
            draw.line((x - radius, y, x + radius, y), fill="white")
            draw.line((x, y - radius, x, y + radius), fill="white")
    return quantize_image(image, "gameboy")


def save(name: str, frames: list[Image.Image], duration: int, pause: int = 0):
    cells = []
    for frame in frames:
        cell = Image.new("RGB", (48, 48), BACKGROUND)
        cell.paste(frame, ((48 - frame.width) // 2, (48 - frame.height) // 2), frame)
        cells.append(cell.resize((192, 192), Image.Resampling.NEAREST))
    timings = [duration] * len(cells)
    if pause:
        cells.append(Image.new("RGB", (192, 192), BACKGROUND))
        timings.append(pause)
    path = DEST / f"{name}.gif"
    cells[0].save(path, save_all=True, append_images=cells[1:], loop=0, duration=timings)
    print(path)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    save("fire_explosion", generate_vfx("explosion", frame_count=10, seed=17), 70, 260)
    save("arcane_slash", generate_vfx("slash", frame_count=9, seed=5), 60, 300)
    save("hit_sparks", generate_vfx("hit_spark", frame_count=8, seed=22, intensity=1.6), 60, 260)
    save("plasma_fireball", generate_vfx("fireball", frame_count=12, palette="plasma", seed=3), 70)
    save("knight_walk", [knight_frame(i) for i in range(4)], 130)
    save("quantized_retro_sprite", [retro_sprite(i) for i in range(8)], 110)


if __name__ == "__main__":
    main()
