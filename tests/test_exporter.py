import re

import pytest
from PIL import Image

from godot_pixel_agent.godot_exporter import export_animation, project_path, sprite_frames_text


@pytest.mark.parametrize("name,fps,loop", [("walk", 8.5, True), ("impact", 20, False)])
def test_resource_structure(tmp_path, name, fps, loop):
    frames = [Image.new("RGBA", (7, 11), color) for color in ("red", "blue", "orange")]
    result = export_animation(frames, tmp_path, r"art\hero", animation=name, fps=fps, loop=loop)
    assert result == {"sheet": "res://art/hero.png", "resource": "res://art/hero.tres"}
    with Image.open(tmp_path / "art/hero.png") as sheet:
        assert sheet.size == (21, 11)
    text = (tmp_path / "art/hero.tres").read_text()
    assert text.startswith('[gd_resource type="SpriteFrames" load_steps=5 format=3]')
    assert '[ext_resource type="Texture2D" path="res://art/hero.png" id="1_sheet"]' in text
    assert text.count('atlas = ExtResource("1_sheet")') == 3
    assert re.findall(r"region = Rect2\((.*?)\)", text) == [
        "0, 0, 7, 11",
        "7, 0, 7, 11",
        "14, 0, 7, 11",
    ]
    ids = re.findall(r'\[sub_resource type="AtlasTexture" id="([^"]+)"\]', text)
    assert len(set(ids)) == 3
    assert re.findall(r'"texture": SubResource\("([^"]+)"\)', text) == ids
    assert text.count('"duration": 1.0') == 3
    assert f'"name": &"{name}"' in text
    assert f'"speed": {float(fps)}' in text
    assert f'"loop": {str(loop).lower()}' in text


@pytest.mark.parametrize(
    "path",
    [
        "../foo",
        "res://../foo",
        "/tmp/file",
        r"C:\art",
        "res://",
        'out"x',
        "out\nfoo",
        "user://art",
        "name.png",
    ],
)
def test_invalid_output_creates_nothing(tmp_path, path):
    with pytest.raises(ValueError):
        export_animation([Image.new("RGB", (4, 4))], tmp_path, path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "options",
    [
        {"animation": 'a"b'},
        {"animation": " "},
        {"loop": 1},
        {"fps": 0},
        {"fps": float("inf")},
        {"fps": float("nan")},
    ],
)
def test_bad_metadata(options):
    with pytest.raises(ValueError):
        sprite_frames_text(
            "a.png", 4, 4, 4, **{"animation": "idle", "fps": 10, "loop": True, **options}
        )


def test_project_relative_uri(tmp_path):
    assert project_path(tmp_path, "res://nested/art.png") == tmp_path / "nested/art.png"
