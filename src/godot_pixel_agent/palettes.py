"""RGB palettes and exact, non-dithered pixel quantization."""

from functools import lru_cache

from PIL import Image

RGB = tuple[int, int, int]


def _colors(hexes: str) -> tuple[RGB, ...]:
    return tuple(tuple(bytes.fromhex(code)) for code in hexes.split())


PICO_8 = _colors("""
    000000 1d2b53 7e2553 008751 ab5236 5f574f c2c3c7 fff1e8
    ff004d ffa300 ffec27 00e436 29adff 83769c ff77a8 ffccaa
""")
ENDESGA_32 = _colors("""
    be4a2f d77643 ead4aa e4a672 b86f50 733e39 3e2731 a22633
    e43b44 f77622 feae34 fee761 63c74d 3e8948 265c42 193c3e
    124e89 0099db 2ce8f5 ffffff c0cbdc 8b9bb4 5a6988 3a4466
    262b44 181425 ff0044 68386c b55088 f6757a e8b796 c28569
""")
GAMEBOY_CLASSIC = _colors("0f380f 306230 8bac0f 9bbc0f")

# VFX ramps progress from spent particles and shadows to a near-white core.
FIRE = _colors("33243b 654053 a7383c e74222 ff8226 ffdb46 fffbd2")
ARCANE = _colors("29144f 512689 803cf2 476aff 1accef 94fffe f8ffff")
POISON = _colors("16293b 18534e 21864b 54ce32 a8fa28 e6ff73 fffff2")
HIT_SPARK = _colors("5b1739 b91b35 ff3421 ff8120 ffd326 fff99a ffffff")

PALETTES = {
    "pico8": PICO_8,
    "endesga32": ENDESGA_32,
    "gameboy": GAMEBOY_CLASSIC,
    "fire": FIRE,
    "arcane": ARCANE,
    "poison": POISON,
    "hit_spark": HIT_SPARK,
}
_ALIASES = {
    "gameboyclassic": "gameboy",
    "lava": "fire",
    "plasma": "arcane",
    "slime": "poison",
    "hitspark": "hit_spark",
}


def get_palette(name: str) -> tuple[RGB, ...]:
    key = name.lower().replace("-", "").replace("_", "").replace(" ", "")
    try:
        return PALETTES[_ALIASES.get(key, key)]
    except KeyError:
        raise ValueError(f"Unknown palette {name!r}. Choose from {', '.join(PALETTES)}") from None


def quantize_image(
    image: Image.Image, palette: str = "pico8", *, alpha_threshold: int = 128
) -> Image.Image:
    """Snap opaque pixels by squared RGB distance. Ties use the first palette entry."""
    if type(alpha_threshold) is not int or not 1 <= alpha_threshold <= 255:
        raise ValueError("alpha_threshold must be an integer from 1 to 255")
    colors = get_palette(palette)

    @lru_cache(maxsize=16384)
    def nearest(r: int, g: int, b: int):
        def distance(c: RGB):
            return (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2

        return (*min(colors, key=distance), 255)

    result = image.convert("RGBA")
    pixels = result.load()
    for y in range(result.height):
        for x in range(result.width):
            r, g, b, a = pixels[x, y]
            pixels[x, y] = nearest(r, g, b) if a >= alpha_threshold else (0, 0, 0, 0)
    return result
