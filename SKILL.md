---
name: godot-pixel-agent
description: Draw transparent pixel sprites, design character loops and one-shot VFX, quantize existing art, and export SpriteFrames for AnimatedSprite2D in Godot 4.3+ using godot-pixel-agent over MCP or Python.
---

# Godot pixel art and animation

## Choose the deliverable

Locate the project's `project.godot` and inspect a neighboring sprite, node and animation if available. Match cell size, viewing angle, anchor, palette, naming and playback speed. Treat the directory containing `project.godot` as `res://`. The MCP server must point there. Tool paths accept project-relative strings and `res://` URIs. Use a fresh basename unless replacing an asset is intended.

- **New sprite** — Call `create_pixel_sprite` per frame. Save PNG paths in playback order.
- **Existing image** — Call `quantize_image_to_palette` with `input_path`, a new PNG `output` and `palette`. The nearest RGB color wins. Alpha below `alpha_threshold` (default 128) becomes transparent. Quantization preserves dimensions. Redraw messy silhouettes at native resolution if needed.
- **Animation from files** — Call `build_spritesheet_and_tres` with `frame_paths`, an extensionless `output`, `animation`, `fps` and `loop`. All frames must share dimensions. This creates one animation per resource.
- **Procedural VFX** — Call `generate_pixel_vfx` once with an extensionless `output`. It writes the sheet and resource. Omit `seed` to explore a variation, then reuse the returned integer when comparing palettes or adjusting `intensity`. Try 0.5 for lighter trails and 2.0 for denser effects. Use seed 0 for v0.1.0 defaults.
- **Inspect motion** — Pass `preview=true` to either sheet-producing tool or call `preview_animation` with the `sheet` URI. Supply `frame_count` for a bare horizontal PNG. Set a distinct HTML `output` when comparing several variations in one directory. The default `preview.html` is overwritten. The browser repeats the sequence regardless of Godot's loop flag.
- **Custom motion** — If the effect needs hand edits or unusual timing, use Python. Generate PIL frames with `godot_pixel_agent.vfx_generator.generate_vfx` or `godot_pixel_agent.sprite_builder.render_sprite`. Edit selected frames on the same grid, then call `godot_pixel_agent.godot_exporter.export_animation(frames, project_root, output, animation=..., fps=..., loop=...)`.

## Draw a readable character

1. Block the silhouette at native size, such as 16×16 or 24×24. Leave room for raised limbs and moving cloth. Pin the ground line and pelvis across poses. Avoid trimming frames independently.
2. Use a rectangular grid of strings or zero-based integer rows. Dot, space and index `-1` are transparent. Characters `0–9`, then `A–V`, select entries 0–31. A `legend` overrides characters. Index 0 is a real color.
3. Start with a dark outline, a midtone and a highlight. Connect shadow clusters, use consistent steps on diagonals and clean up accidental double outlines. Put the sharpest contrast on the face or gesture. Check that the pose reads on both dark and light backgrounds.
4. Choose `gameboy` for four values, `pico8` for 16 colors or `endesga32` for 32. Keep a character's working subset small. Preserve the native grid with `scale=1`. Use integer nearest-neighbor enlargement for inspection.
5. For a four-frame walk, alternate contact, passing, opposite contact and opposite passing. Swap arm swing against the leading foot. Raise the body one pixel on passing poses. Play through the seam without duplicating frame zero.

Example `create_pixel_sprite` arguments for a small helmet icon

```json
{
  "output": "art/helm.png",
  "grid": ["..####..", ".#wwmm#.", "#wmmmm#.", "#mm####.", "#ms#cc#.", ".#ssmm#.", "..####.."],
  "palette": "endesga32",
  "legend": {"#": 25, "w": 19, "m": 20, "s": 22, "c": 18}
}
```

## Time an effect

Choose a bounded canvas that keeps every extreme inside the cell. Keep a fixed origin at the impact point. Try six frames at 20 FPS for a 300 ms burst. Use 18–24 FPS as a starting range and adjust to the action.

| Beat | Drawing decision |
| --- | --- |
| Anticipation | Compress the shape into a tight point or short arc. For an immediate hit, go straight to impact. |
| Impact | Spend the brightest near-white value on a single decisive frame. Align this frame with the gameplay event. |
| Smear | Bridge fast motion with a broad tapered crescent or radial spikes. Extend along the motion path with hard edges. |
| Dissipation | Remove pixels from the center, break the rim into shrinking clusters, cool the ramp and leave a few moving embers. Erode the shape on the grid instead of fading every pixel. |

Use `explosion` with `fire` for a flash and smoke ring, `slash` with `arcane` for a curved trail, or `hit_spark` with `hit_spark` for a white-yellow-red burst. Use `poison` for a green variation. The ramps run dark to bright. Keep the brightest area small enough to read against the middle tones.

```json
{
  "effect": "slash", "output": "fx/moon_arc", "animation": "moon_arc",
  "size": 48, "frame_count": 6, "palette": "arcane",
  "seed": 12, "fps": 20, "loop": false
}
```

For continuous flight, use `projectile` or `fireball` with `loop=true`. The head stays centered and the trail points left. Move the parent in Godot. Spawn a separate non-looping impact at the endpoint.

## Integrate and verify

- Keep the returned `sheet` and `resource` together at their original project paths. Wait for PNG import. Assign the `.tres` to **Sprite Frames** on `AnimatedSprite2D`, select the exported name and set **Texture Filter** to **Nearest**.
- Use `loop=true` for walk and idle cycles. Use `loop=false` for explosions, slashes and impacts. The final pose remains visible after a one-shot. Connect `animation_finished` to hide a pooled node or free a disposable effect. Call `stop()`, `show()` and `play(name)` when replaying a pooled effect.
- Check cell dimensions, transparent padding, foot placement and the last-to-first transition. Verify that one-shots finish exactly once. If a sheet moves, regenerate its resource with the correct project-relative texture path.
- Report the asset paths, animation name, cell size, frame count, FPS and loop setting. Distinguish files written from playback actually checked in Godot.
