"""Procedural pixel effects using integer rasterization and a fixed center anchor."""

import math
import random
import secrets
from typing import Literal

from PIL import Image, ImageDraw

from .palettes import RGB, get_palette

Effect = Literal["explosion", "slash", "hit_spark", "projectile", "fireball"]
_DEFAULTS = {
    "explosion": "fire",
    "slash": "arcane",
    "hit_spark": "hit_spark",
    "projectile": "arcane",
    "fireball": "fire",
}


def _polar(angle: float, radius: float) -> tuple[float, float]:
    return math.cos(angle) * radius, math.sin(angle) * radius


class _Canvas:
    """Map a centered 48-unit drawing space onto the requested native grid."""

    def __init__(self, size: int, colors: tuple[RGB, ...]):
        self.image = Image.new("RGBA", (size, size))
        self.draw = ImageDraw.Draw(self.image)
        self.scale = size / 48
        self.center = (size - 1) / 2
        self.ramp = [colors[round(i * (len(colors) - 1) / 6)] for i in range(7)]

    def xy(self, x, y):
        return round(self.center + x * self.scale), round(self.center + y * self.scale)

    def blob(self, x, y, radius, shade):
        if radius <= 0:
            return
        a, b = self.xy(x, y)
        r = round(radius * self.scale)
        if r == 0:
            self.draw.point((a, b), self.ramp[shade])
        else:
            self.draw.ellipse((a - r, b - r, a + r, b + r), self.ramp[shade])

    def polygon(self, points, shade):
        self.draw.polygon([self.xy(x, y) for x, y in points], self.ramp[shade])

    def ray(self, angle, start, end, width, shade):
        x, y = _polar(angle, start + (end - start) * 0.32)
        dx, dy = _polar(angle + math.pi / 2, width)
        self.polygon(
            [_polar(angle, start), (x + dx, y + dy), _polar(angle, end), (x - dx, y - dy)], shade
        )


def _explosion(c: _Canvas, t: float, rng: random.Random, strength: float):
    # Wind-up, flash, then the center opens as the separate billows cool.
    if t < 0.15:
        for i in range(4):
            c.ray(i * math.pi / 2, 0, 7 - t * 20, 1, 4)
        c.blob(0, 0, 3, 5)
        c.blob(0, 0, 2, 6)
        return
    age = (t - 0.15) / 0.85
    spread = 1 - (1 - age) ** 2
    rays = round(13 * strength)
    for i in range(rays):
        angle = i * math.tau / rays + rng.uniform(-0.15, 0.15)
        distance = (16 + 5.5 * spread) * rng.uniform(0.82, 1)
        if age < 0.36:
            c.ray(angle, 4, distance + 2, (2.3 - age * 4) * strength, 5)
        x, y = _polar(angle, distance)
        if age < 0.85 or i % 3 == 0:
            c.blob(x, y + 2 * age**2, 1.4 - age, 5 if i % 2 else 4)
    if age < 0.45:
        c.blob(0, 0, 10 * (1 - (age / 0.45) ** 3), 4)
    puffs = []
    for i in range(11):
        angle = i * math.tau / 11 + rng.uniform(-0.09, 0.09)
        x, y = _polar(angle, (5 + 11 * spread) * rng.uniform(0.8, 1.05))
        radius = (7 + 4 * math.sin(age * math.pi) - 6.4 * age) * rng.uniform(0.72, 1.13)
        if age > 0.7 and i % 3 == 1:
            continue
        puffs.append((x, y - 3 * age, radius * math.sqrt(strength)))
    for x, y, r in puffs:
        c.blob(x, y, r, 2 if age < 0.42 else 0)
    for x, y, r in puffs:
        if r > 1:
            c.blob(x - r * 0.1, y - r * 0.16, r * 0.82, 3 if age < 0.48 else 1)
            c.blob(x - r * 0.16, y - r * 0.32, r * 0.56, 4 if age < 0.57 else 2)
        if age < 0.62:
            c.blob(x * 0.82, y * 0.82, r * (0.85 - age), 5 if age < 0.39 else 4)
    c.blob(0, 0, 11 - 25 * age, 5)
    c.blob(0, 0, 9 - 34 * age, 6)


def _slash(c: _Canvas, t: float, rng: random.Random, strength: float):
    # A tapered crescent built from concentric strips. The tail catches the tip.
    tip = -2.35 + 3.8 * (1 - (1 - t) ** 2)
    span = 0.48 + 2.75 * math.sin(math.pi * t)
    width = (1.2 + 6.8 * math.sin(math.pi * t)) * strength
    for radius, thickness, shade, offset in [
        (17, width * 0.55, 2, -0.36),
        (21, width, 2, 0),
        (21, width * 0.76, 4, 0),
        (20, width * 0.47, 6 if t < 0.8 else 5, 0),
    ]:
        outer, inner = [], []
        for i in range(41):
            u = i / 40
            angle = tip + offset - span * u
            taper = math.sin(math.pi * u) ** 0.65 * (1.3 - u)
            outer.append(_polar(angle, radius))
            inner.append(_polar(angle, radius - thickness * taper))
        c.polygon(outer + inner[::-1], shade)
    for i in range(round(9 * strength)):
        angle = tip - rng.uniform(0.35, 1.25) * span
        if 0.1 < t < 0.9 or i % 4 == 0:
            c.blob(*_polar(angle, rng.choice([12, 23])), 0.65 * (1 - t), 4)


def _hit_spark(c: _Canvas, t: float, rng: random.Random, strength: float):
    spread = math.sqrt(t)
    rays = round(12 * strength)
    for i in range(rays):
        angle = i * math.tau / rays + rng.uniform(-0.14, 0.14)
        length = rng.uniform(18, 22) * (1 if i % 3 == 0 else 0.68)
        tip = length * (0.66 + 0.34 * spread)
        if t > 0.85 and i % 2:
            continue
        for depth, shade in [(1, 3), (0.84, 5), (0.62, 6)]:
            if depth < t:
                continue
            c.ray(
                angle,
                tip * t * 0.94,
                tip * (depth + (1 - depth) * t),
                (2.9 if i % 3 == 0 else 1.6) * (1 - t) * depth * strength,
                shade,
            )
    c.blob(0, 0, 6 - 15 * t, 6)


def _projectile(
    c: _Canvas, phase: float, rng: random.Random, strength: float, *, classic: bool = False
):
    # Keep the head centered while tongues of flame and motes travel left.
    motes = round(7 * strength)
    for i in range(motes):
        u = (phase + i / motes) % 1
        c.blob(-7 - 15 * u, rng.choice([-1, 1]) * (3 + 6 * u), 1.4 - u, 4)
    # Offsets stay constant across frames and layers so each tongue moves as
    # one unit and the periodic motion still closes seamlessly.
    offsets = [0.0 if classic else rng.uniform(-math.pi, math.pi) for _ in range(3)]
    for layer in range(4):
        r = (9 - 1.7 * layer) * math.sqrt(strength)
        shade = 3 + layer
        for j in range(3):
            wave = math.sin(math.tau * phase + j * 2.3 + offsets[j]) * strength
            y = (j - 1) * r * 0.6
            tail = -18 + layer * 3 + wave * 3 + abs(j - 1) * 2
            c.polygon(
                [
                    (0, y - r * 0.44),
                    (tail * 0.55, y - 1 + wave),
                    (tail, y - wave * 2),
                    (tail * 0.6, y + 2 + wave),
                    (0, y + r * 0.44),
                ],
                shade,
            )
        c.blob(layer * 0.85, 0, r, shade)


def resolve_seed(seed: int | None) -> int:
    """Choose one JSON-safe seed per animation, keeping explicit seeds unchanged."""
    if seed is None:
        return secrets.randbits(53)
    if type(seed) is not int:
        raise ValueError("seed must be an integer or None")
    return seed


def generate_vfx(
    effect: Effect,
    *,
    size: int = 48,
    frame_count: int = 6,
    palette: str | None = None,
    seed: int | None = None,
    intensity: float = 1.0,
) -> list[Image.Image]:
    """Draw a sequence with a fresh seed unless specified. Intensity controls mass and debris."""
    if effect not in _DEFAULTS:
        raise ValueError(f"Unknown effect {effect!r}. Choose from {', '.join(_DEFAULTS)}")
    if type(size) is not int or not 16 <= size <= 512:
        raise ValueError("size must be an integer from 16 to 512")
    if type(frame_count) is not int or not 3 <= frame_count <= 120:
        raise ValueError("frame_count must be an integer from 3 to 120")
    seed = resolve_seed(seed)
    if type(intensity) not in (int, float) or not math.isfinite(intensity) or intensity <= 0:
        raise ValueError("intensity must be a finite positive number")
    # Saturate gently to keep shapes readable and particle counts bounded.
    strength = 0.4 + 1.2 * (intensity / (1 + intensity))
    colors = get_palette(_DEFAULTS[effect] if palette is None else palette)
    bursts = {"explosion": _explosion, "slash": _slash, "hit_spark": _hit_spark}
    frames = []
    for i in range(frame_count):
        canvas = _Canvas(size, colors)
        # Reuse the same random choices so debris follows stable trajectories.
        rng = random.Random(seed)
        if effect in bursts:
            bursts[effect](canvas, i / (frame_count - 1), rng, strength)
        else:
            _projectile(canvas, i / frame_count, rng, strength, classic=seed == 0)
        frames.append(canvas.image)
    return frames
