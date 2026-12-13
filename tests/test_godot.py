"""Verify example reproducibility and, when available, exercise the engine's loader."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from godot_pixel_agent.godot_exporter import export_animation

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
GODOT = os.environ.get("GODOT") or shutil.which("godot4") or shutil.which("godot")


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    root = tmp_path_factory.mktemp("demo")
    for filename in ("project.godot", "preview.gd", "preview.tscn"):
        shutil.copy(EXAMPLES / "demo" / filename, root)
    for script in ("knight_walk.py", "vfx_pack.py"):
        subprocess.run([sys.executable, EXAMPLES / script, root], check=True)
    return root


@pytest.mark.parametrize(
    "name,count,size", [("knight_walk", 4, 24), ("explosion", 6, 48), ("slash", 6, 48)]
)
def test_example(demo, name, count, size):
    base = Path("pixel") / name
    expected = EXAMPLES / "demo" / base
    actual = demo / base
    assert expected.with_suffix(".tres").read_text() == actual.with_suffix(".tres").read_text()
    with (
        Image.open(expected.with_suffix(".png")) as saved,
        Image.open(actual.with_suffix(".png")) as sheet,
    ):
        assert sheet.size == (count * size, size)
        assert sheet.tobytes() == saved.tobytes()
        assert (
            len({sheet.crop((i * size, 0, (i + 1) * size, size)).tobytes() for i in range(count)})
            == count
        )


@pytest.mark.skipif(not GODOT, reason="Set GODOT to a Godot 4.3+ executable for engine validation")
def test_engine_loads_sprite_frames(demo):
    export_animation(
        [Image.new("RGBA", (13, 7), "red")] * 2,
        demo,
        "nested folder/hero",
        animation="run fast",
        fps=12.5,
    )
    shutil.copy(Path(__file__).with_name("check_frames.gd"), demo)
    command = [GODOT, "--headless", "--path", str(demo), "--log-file", str(demo / "godot.log")]
    # Editor cache diagnostics need not indicate an import failure. Verify the
    # imported textures and actual playback with the runtime's resource loader.
    for args in (
        ["--import"],
        ["--fixed-fps", "60", "--quit-after", "120", "--script", "res://check_frames.gd"],
    ):
        result = subprocess.run(
            command + args, check=False, capture_output=True, text=True, timeout=60
        )
        log = result.stdout + result.stderr
        assert result.returncode == 0 and "SCRIPT ERROR:" not in log, log
    assert log.count("verified ") == 5 and "verified playback" in log, log
