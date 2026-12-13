from pathlib import Path

import pytest
from PIL import Image, ImageSequence


@pytest.mark.parametrize(
    "name",
    [
        "fire_explosion",
        "arcane_slash",
        "hit_sparks",
        "plasma_fireball",
        "knight_walk",
        "quantized_retro_sprite",
    ],
)
def test_showcase_gif(name):
    path = Path(__file__).resolve().parents[1] / "assets/showcase" / f"{name}.gif"
    assert path.stat().st_size > 0
    with Image.open(path) as gif:
        assert gif.format == "GIF" and gif.n_frames > 1 and gif.info["loop"] == 0
        unique = set()
        for frame in ImageSequence.Iterator(gif):
            assert frame.size == (192, 192)
            rgb = frame.convert("RGB")
            native = rgb.resize((48, 48), Image.Resampling.NEAREST)
            assert native.resize(rgb.size, Image.Resampling.NEAREST).tobytes() == rgb.tobytes()
            unique.add(native.tobytes())
        assert len(unique) > 1
