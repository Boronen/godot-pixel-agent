"""Generate a four-pose walk cycle inside a Godot project."""

import argparse
from pathlib import Path

from godot_pixel_agent.godot_exporter import export_animation
from godot_pixel_agent.sprite_builder import render_sprite

INK = {
    "#": 25,
    "k": 24,
    "s": 23,
    "b": 22,
    "m": 21,
    "l": 20,
    "w": 19,
    "r": 7,
    "R": 8,
    "h": 29,
    "g": 10,
    "G": 11,
    "c": 18,
}

# Each piece has a local origin. The helmet and trailing fabric move independently.
HELM = [
    "....####....",
    "...#GGgg#...",
    "..##gggg##..",
    ".#lwwllllm#.",
    "#lwlmmmmmlm#",
    "#llmbbbblmm#",
    "#mbs#######.",
    "#mbk#cc#cc#.",
    "#bbs#######.",
    ".#bsmmlblm#.",
    "..#sbmbkb#..",
    "...######...",
]
PLUME = [
    "...######..",
    "..#RhhhhR#.",
    ".#RhRRrrRR#",
    ".#Rr##..#r#",
    "#rr#.....#.",
    "###........",
]
BODY = [
    ".#RRRRRRR#.",
    "#RRrGGgRR#.",
    "#mbslGGmlm#",
    "#bbssllmbb#",
    ".#kkgggkk#.",
    ".#bsbggbs#.",
    "..#######..",
]
ARM = [".###.", "#llm#", "#mbb#", ".#k#.", "#mbs#", ".##.."]
SCARF = [
    ["......###", "..####RR#", ".#hRRRrr#", "#rrr###..", ".###....."],
    ["..###....", ".#RhR####", "#RRrrrRR#", "###..###.", "........."],
]
# Local boot positions for contact, pass, opposite contact and opposite pass.
BOOTS = [
    ["..###..###...", ".#mb#..#ss#..", "#lb#...#bsb#.", "#bb#...#sss#.", ".##.....###.."],
    ["....#####....", "....#mbss#...", "....#bb###...", "....#bmm#....", "....####....."],
    ["..###..###...", ".#ss#..#mb#..", "#sb#...#llm#.", "#ss#...#bbb#.", ".##.....###.."],
    ["....#####....", "...#mbbs#....", "...#bb#s#....", "....#sssb#...", "....#####...."],
]


def knight_frame(i: int):
    canvas = [["."] * 24 for _ in range(24)]

    def stamp(x, y, rows):
        for dy, row in enumerate(rows):
            for dx, symbol in enumerate(row):
                if symbol != ".":
                    canvas[y + dy][x + dx] = symbol

    bob = 1 - i % 2
    stamp(6, 19, BOOTS[i])
    stamp(0, 14 + bob, SCARF[i % 2])
    stamp(7, 14 + bob, BODY)
    stamp(2, bob, PLUME)
    stamp(7, 3 + bob, HELM)
    stamp([10, 8, 6, 8][i], 15 + bob, ARM)
    return render_sprite(["".join(row) for row in canvas], "endesga32", INK)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "project_root", nargs="?", type=Path, default=Path(__file__).parent / "demo"
    )
    args = parser.parse_args()
    frames = [knight_frame(i) for i in range(4)]
    print(
        export_animation(
            frames, args.project_root, "pixel/knight_walk", animation="walk", fps=8, loop=True
        )
    )


if __name__ == "__main__":
    main()
