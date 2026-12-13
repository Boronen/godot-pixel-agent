"""Generate an offline, single-file animation inspector for a horizontal sheet."""

import base64
import html
import math
import re
from io import BytesIO
from pathlib import Path
from string import Template

from PIL import Image


def preview_animation(
    sheet: str | Path,
    frame_count: int | None = None,
    fps: float | None = None,
    output: str | Path | None = None,
) -> Path:
    """Embed a PNG in preview.html. Infer missing settings from our sibling .tres."""
    source = Path(sheet)
    target = Path(output) if output is not None else source.with_name("preview.html")
    if target.suffix.lower() != ".html":
        raise ValueError("Preview output must end in .html")
    resource = source.with_suffix(".tres")
    if (frame_count is None or fps is None) and resource.is_file():
        text = resource.read_text(encoding="utf-8")
        if frame_count is None:
            frame_count = text.count('[sub_resource type="AtlasTexture"')
        if fps is None and (speed := re.search(r'"speed":\s*([0-9.eE+-]+)', text)):
            fps = float(speed[1])
    if type(frame_count) is not int or frame_count < 1:
        raise ValueError("Supply a positive frame_count or a matching exported .tres")
    if fps is None:
        fps = 12.0
    if type(fps) not in (int, float) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be a finite positive number")
    with Image.open(source, formats=["PNG"]) as image:
        if image.width % frame_count:
            raise ValueError("Sheet width must be divisible by frame_count")
        if image.width * image.height > 16_777_216:
            raise ValueError("Sheet exceeds 16 megapixels")
        width, height = image.width // frame_count, image.height
        buffer = BytesIO()
        image.convert("RGBA").save(buffer, "PNG")
    template = Template(Path(__file__).with_name("preview.html").read_text(encoding="utf-8"))
    document = template.substitute(
        filename=html.escape(source.name),
        width=width,
        height=height,
        count=frame_count,
        fps=float(fps),
        png=base64.b64encode(buffer.getvalue()).decode("ascii"),
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    return target
