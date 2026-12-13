import base64
import re
import subprocess
import sys
from io import BytesIO

import pytest
from PIL import Image

from godot_pixel_agent.godot_exporter import export_animation
from godot_pixel_agent.previewer import preview_animation


def test_portable_preview(tmp_path):
    frames = [Image.new("RGBA", (7, 9), color) for color in ("red", "green", "blue")]
    paths = export_animation(frames, tmp_path, "art/run", preview=True, fps=8.5)
    assert paths["preview"] == "res://art/preview.html"
    sheet = tmp_path / "art/run.png"
    preview = tmp_path / "art/preview.html"
    assert preview_animation(sheet) == preview
    text = preview.read_text(encoding="utf-8")
    assert "const count = 3, w = 7, h = 9" in text
    assert "fps.value = 8.5;" in text
    assert "image-rendering:pixelated" in text
    assert "http://" not in text and "https://" not in text
    embedded = re.search(r'data:image/png;base64,([^"]+)', text)
    with Image.open(BytesIO(base64.b64decode(embedded[1]))) as decoded:
        assert decoded.size == (21, 9)
        for i, original in enumerate(frames):
            assert decoded.crop((i * 7, 0, (i + 1) * 7, 9)).tobytes() == original.tobytes()


def test_preview_cli_for_external_sheet(tmp_path):
    sheet = tmp_path / "cats & dogs.png"
    Image.new("RGBA", (32, 16)).save(sheet)
    page = tmp_path / "nested/inspect.html"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "godot_pixel_agent.server",
            "--preview",
            sheet,
            "--frames",
            "2",
            "--fps",
            "15",
            "--output",
            page,
        ],
        check=True,
    )
    text = page.read_text(encoding="utf-8")
    assert "cats &amp; dogs.png" in text
    assert "fps.value = 15.0;" in text
    assert "const count = 2, w = 16, h = 16" in text


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"frame_count": 0},
        {"frame_count": 5},
        {"frame_count": 2, "fps": -1},
        {"frame_count": 1, "fps": float("nan")},
        {"frame_count": 2, "output": "wrong.png"},
    ],
)
def test_bad_input(tmp_path, kwargs):
    image = tmp_path / "hero.png"
    Image.new("RGB", (12, 4)).save(image)
    with pytest.raises(ValueError):
        preview_animation(image, **kwargs)
    assert not (tmp_path / "preview.html").exists()
