import pytest
from PIL import Image

from godot_pixel_agent.palettes import PALETTES, PICO_8, get_palette, quantize_image
from godot_pixel_agent.sprite_builder import render_sprite, stitch_frames


@pytest.mark.parametrize(
    "name,key,count",
    [
        ("PICO-8", "pico8", 16),
        ("Endesga-32", "endesga32", 32),
        ("GameBoy Classic", "gameboy", 4),
        ("lava", "fire", 7),
        ("plasma", "arcane", 7),
        ("slime", "poison", 7),
        ("Hit-Spark", "hit_spark", 7),
    ],
)
def test_palette_names(name, key, count):
    assert get_palette(name) == PALETTES[key]
    assert len(set(get_palette(name))) == count


def test_quantize_exact_nearest_rgb_and_hard_alpha():
    image = Image.new("RGBA", (4, 1))
    image.putdata([(250, 1, 76, 128), (250, 1, 76, 127), (1, 1, 2, 255), (1, 1, 2, 0)])
    result = quantize_image(image)
    assert result.tobytes() == bytes([255, 0, 77, 255, 0, 0, 0, 0, 0, 0, 0, 255, 0, 0, 0, 0])
    assert image.getpixel((0, 0)) == (250, 1, 76, 128)
    assert quantize_image(image, alpha_threshold=1).getpixel((1, 0))[-1] == 255


@pytest.mark.parametrize("mode", ["L", "RGB", "P", "RGBA"])
def test_snap_idempotent(mode):
    source = Image.new("RGB", (4, 3), (30, 43, 82)).convert(mode)
    result = quantize_image(source)
    assert result.mode == "RGBA" and result.size == (4, 3)
    assert result.getpixel((0, 0))[:3] in PICO_8
    assert quantize_image(result).tobytes() == result.tobytes()


def test_character_map_matches_indices_and_integer_scale():
    image = render_sprite([".X", "0A"], legend={"X": 8}, scale=3)
    expected = render_sprite([[-1, 8], [0, 10]])
    assert image.size == (6, 6)
    for x in range(6):
        for y in range(6):
            assert image.getpixel((x, y)) == expected.getpixel((x // 3, y // 3))
    assert image.getpixel((0, 0)) == (0, 0, 0, 0)
    assert image.getpixel((0, 3)) == (0, 0, 0, 255)


@pytest.mark.parametrize(
    "grid", [[], [""], [[], []], ["XX", "X"], ["Z"], [[16]], [[-2]], [[True]], ["0", [1]]]
)
def test_invalid_grids(grid):
    with pytest.raises(ValueError):
        render_sprite(grid)


@pytest.mark.parametrize("bad", [0, -1, 1.5, True])
def test_invalid_scale_and_threshold(bad):
    with pytest.raises(ValueError):
        render_sprite(["0"], scale=bad)
    with pytest.raises(ValueError):
        quantize_image(Image.new("L", (1, 1)), alpha_threshold=bad)


def test_unknown_palette():
    with pytest.raises(ValueError, match="Unknown palette"):
        get_palette("mystery")


def test_stitch_preserves_alpha_and_order():
    frames = [Image.new("RGBA", (3, 5), (1, 2, 3, 99)), Image.new("RGB", (3, 5), "blue")]
    sheet = stitch_frames(frames)
    assert sheet.size == (6, 5)
    assert sheet.getpixel((2, 4)) == (1, 2, 3, 99)
    assert sheet.getpixel((3, 0)) == (0, 0, 255, 255)
    with pytest.raises(ValueError):
        stitch_frames([])
    with pytest.raises(ValueError):
        stitch_frames([*frames, Image.new("RGB", (5, 3))])
