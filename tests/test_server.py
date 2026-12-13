import asyncio
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from PIL import Image

from godot_pixel_agent.server import create_server


def test_stdio_roundtrip(tmp_path):
    async def run():
        transport = StdioTransport(
            sys.executable,
            ["-m", "godot_pixel_agent.server", "--project-root", str(tmp_path)],
            keep_alive=False,
        )
        async with Client(transport) as client:
            assert {tool.name for tool in await client.list_tools()} == {
                "create_pixel_sprite",
                "generate_pixel_vfx",
                "build_spritesheet_and_tres",
                "quantize_image_to_palette",
                "preview_animation",
            }
            first = await client.call_tool(
                "create_pixel_sprite",
                {"grid": ["#.", ".#"], "legend": {"#": 8}, "output": "art/one.png"},
            )
            assert first.data["image"] == "res://art/one.png"
            second = await client.call_tool(
                "create_pixel_sprite", {"grid": [[-1, 7], [7, -1]], "output": "art/two.png"}
            )
            packed = await client.call_tool(
                "build_spritesheet_and_tres",
                {
                    "frame_paths": [first.data["image"], second.data["image"]],
                    "output": "res://art/walk",
                    "animation": "walk",
                },
            )
            assert packed.data == {"sheet": "res://art/walk.png", "resource": "res://art/walk.tres"}
            with Image.open(tmp_path / "art/walk.png") as image:
                assert image.size == (4, 2)
                assert image.getpixel((0, 0)) == (255, 0, 77, 255)
                assert image.getpixel((3, 0)) == (255, 241, 232, 255)
            await client.call_tool(
                "quantize_image_to_palette",
                {"input_path": packed.data["sheet"], "palette": "gameboy", "output": "green.png"},
            )
            with Image.open(tmp_path / "green.png") as image:
                assert image.getpixel((3, 0)) == (155, 188, 15, 255)
            vfx = await client.call_tool(
                "generate_pixel_vfx",
                {"effect": "explosion", "output": "fx/pop", "preview": True, "intensity": 1.5},
            )
            assert vfx.data["resource"] == "res://fx/pop.tres"
            text = (tmp_path / "fx/pop.tres").read_text()
            assert '"speed": 20.0' in text and '"loop": false' in text
            assert '"name": &"explosion"' in text
            assert vfx.data["preview"] == "res://fx/preview.html"
            assert (tmp_path / "fx/preview.html").is_file()
            again = await client.call_tool(
                "generate_pixel_vfx",
                {
                    "effect": "explosion",
                    "output": "fx/same",
                    "seed": vfx.data["seed"],
                    "intensity": 1.5,
                },
            )
            assert again.data["seed"] == vfx.data["seed"]
            assert (tmp_path / "fx/pop.png").read_bytes() == (tmp_path / "fx/same.png").read_bytes()
            page = await client.call_tool("preview_animation", {"sheet": packed.data["sheet"]})
            assert page.data == {"preview": "res://art/preview.html"}
            assert "data:image/png;base64," in (tmp_path / "art/preview.html").read_text(
                encoding="utf-8"
            )

    asyncio.run(run())


def test_bad_tool_inputs(tmp_path: Path):
    async def run():
        async with Client(create_server(tmp_path)) as client:
            for output, scale in (("../outside.png", 1), ("bad.txt", 1), ("huge.png", 100000)):
                result = await client.call_tool(
                    "create_pixel_sprite",
                    {"grid": ["0"], "output": output, "scale": scale},
                    raise_on_error=False,
                )
                assert result.is_error
        assert not list(tmp_path.iterdir())

    asyncio.run(run())
