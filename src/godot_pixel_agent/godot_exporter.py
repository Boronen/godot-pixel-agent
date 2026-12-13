"""Write a Godot 4 format-3 SpriteFrames resource and its horizontal PNG."""

import math
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from PIL import Image

from .previewer import preview_animation
from .sprite_builder import stitch_frames


def _relative(value: str) -> PurePosixPath:
    normalized = value.replace("\\", "/").removeprefix("res://")
    path = PurePosixPath(normalized)
    if (
        not path.parts
        or path.is_absolute()
        or ".." in path.parts
        or any(ch in ':*?"<>|' or not ch.isprintable() for ch in normalized)
    ):
        raise ValueError(f"Expected a relative Godot project path, received {value!r}")
    return path


def project_path(root: Path, value: str) -> Path:
    """Resolve ordinary relative paths or res:// URIs inside the project."""
    root = root.resolve()
    target = (root / _relative(value)).resolve()
    if not target.is_relative_to(root):
        raise ValueError("Path must stay inside the project")
    return target


def sprite_frames_text(
    texture_path: str,
    width: int,
    height: int,
    frame_count: int,
    *,
    animation: str,
    fps: float,
    loop: bool,
) -> str:
    """Serialize a single named animation over a uniform row of frame cells."""
    texture = _relative(texture_path)
    if texture.suffix.lower() != ".png":
        raise ValueError("Texture must be a PNG")
    if any(type(n) is not int or n < 1 for n in (width, height, frame_count)):
        raise ValueError("Frame dimensions and count must be positive integers")
    if (
        not animation.strip()
        or not animation.isprintable()
        or any(ch in '/\\":,' for ch in animation)
    ):
        raise ValueError("Invalid animation name")
    if type(loop) is not bool:
        raise ValueError("loop must be a boolean")
    if type(fps) not in (int, float) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be a finite positive number")
    sections = [
        f'[gd_resource type="SpriteFrames" load_steps={frame_count + 2} format=3]',
        f'[ext_resource type="Texture2D" path="res://{texture}" id="1_sheet"]',
    ]
    frames = []
    for i in range(frame_count):
        uid = f"AtlasTexture_{i}"
        sections.append(
            f'[sub_resource type="AtlasTexture" id="{uid}"]\n'
            'atlas = ExtResource("1_sheet")\n'
            f"region = Rect2({i * width}, 0, {width}, {height})"
        )
        frames.append('{\n"duration": 1.0,\n' + f'"texture": SubResource("{uid}")\n' + "}")
    sections.append(
        '[resource]\nanimations = [{\n"frames": [' + ", ".join(frames) + "],\n"
        f'"loop": {str(loop).lower()},\n"name": &"{animation}",\n"speed": {float(fps)}\n'
        "}]\n"
    )
    return "\n\n".join(sections)


def export_animation(
    frames: Sequence[Image.Image],
    project_root: str | Path,
    output: str,
    *,
    animation: str = "default",
    fps: float = 10,
    loop: bool = True,
    preview: bool = False,
) -> dict[str, str]:
    """Save a PNG and .tres at an extensionless project path. Return both res:// URIs."""
    root = Path(project_root).resolve()
    base = _relative(output)
    if base.suffix:
        raise ValueError("output must be a path without a file extension")
    texture = base.with_suffix(".png").as_posix()
    resource = base.with_suffix(".tres").as_posix()
    sheet_path = project_path(root, texture)
    resource_path = project_path(root, resource)
    sheet = stitch_frames(frames)
    text = sprite_frames_text(
        texture, *frames[0].size, len(frames), animation=animation, fps=fps, loop=loop
    )
    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(sheet_path, format="PNG")
    resource_path.write_text(text, encoding="utf-8", newline="\n")
    result = {"sheet": f"res://{texture}", "resource": f"res://{resource}"}
    if preview:
        page = base.with_name("preview.html").as_posix()
        preview_animation(sheet_path, len(frames), fps, project_path(root, page))
        result["preview"] = f"res://{page}"
    return result
