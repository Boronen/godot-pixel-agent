"""Generate two six-frame one-shots inside a Godot project."""

import argparse
from pathlib import Path

from godot_pixel_agent.godot_exporter import export_animation
from godot_pixel_agent.vfx_generator import generate_vfx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "project_root", nargs="?", type=Path, default=Path(__file__).parent / "demo"
    )
    args = parser.parse_args()
    for effect in ("explosion", "slash"):
        frames = generate_vfx(effect, size=48, frame_count=6, seed=0)
        print(
            export_animation(
                frames, args.project_root, f"pixel/{effect}", animation=effect, fps=20, loop=False
            )
        )


if __name__ == "__main__":
    main()
