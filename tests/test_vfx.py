import pytest

from godot_pixel_agent.palettes import get_palette
from godot_pixel_agent.vfx_generator import generate_vfx


@pytest.mark.parametrize("effect", ["explosion", "slash", "hit_spark", "fireball", "projectile"])
@pytest.mark.parametrize("size,count", [(16, 3), (48, 6), (65, 9)])
def test_vfx_frames(effect, size, count):
    frames = generate_vfx(effect, size=size, frame_count=count, palette="poison", seed=21)
    assert len(frames) == count
    allowed = {(*color, 255) for color in get_palette("poison")} | {(0, 0, 0, 0)}
    for frame in frames:
        assert frame.mode == "RGBA" and frame.size == (size, size)
        assert frame.getbbox() and frame.getchannel("A").getextrema() == (0, 255)
        assert all(color in allowed for _, color in frame.getcolors())
    assert len({frame.tobytes() for frame in frames}) >= 3


@pytest.mark.parametrize("effect", ["explosion", "slash", "hit_spark", "projectile", "fireball"])
def test_reproducible_trajectories(effect):
    def sequence(seed, intensity=1.0):
        return [image.tobytes() for image in generate_vfx(effect, seed=seed, intensity=intensity)]

    assert sequence(42) == sequence(42)
    assert sequence(42) != sequence(43)
    assert sequence(0, 0.5) != sequence(0, 2.0)


def test_fireball_seed_changes_flame_even_with_a_fixed_mote_pattern(monkeypatch):
    monkeypatch.setattr("random.Random.choice", lambda self, options: options[0])
    a = generate_vfx("fireball", seed=1)
    b = generate_vfx("fireball", seed=2)
    assert any(frame.tobytes() != other.tobytes() for frame, other in zip(a, b))


def test_one_fresh_seed_per_sequence(monkeypatch):
    seeds = iter([24, 31])
    monkeypatch.setattr("godot_pixel_agent.vfx_generator.secrets.randbits", lambda _: next(seeds))
    for seed in [24, 31]:
        fresh = generate_vfx("explosion")
        known = generate_vfx("explosion", seed=seed)
        assert [f.tobytes() for f in fresh] == [f.tobytes() for f in known]


@pytest.mark.parametrize("intensity", [float("inf"), float("nan"), -1, 0, True])
def test_invalid_intensity(intensity):
    with pytest.raises(ValueError, match="intensity"):
        generate_vfx("slash", intensity=intensity)


def test_explosion_expands_then_erodes_into_ring():
    frames = generate_vfx("explosion", seed=0)
    areas = [f.getchannel("A").histogram()[255] for f in frames]
    assert areas[0] < areas[1] < areas[2]
    assert areas[3] > areas[4] > areas[5] > 0
    assert frames[1].getpixel((24, 24)) == (*get_palette("fire")[-1], 255)
    assert frames[3].getpixel((24, 24))[-1] == 0


@pytest.mark.parametrize(
    "kwargs",
    [{"size": 0}, {"size": 513}, {"frame_count": 2}, {"frame_count": 121}, {"palette": "unknown"}],
)
def test_bad_options(kwargs):
    with pytest.raises(ValueError):
        generate_vfx("slash", **kwargs)


def test_bad_effect():
    with pytest.raises(ValueError):
        generate_vfx("unknown")
