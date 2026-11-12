#!/usr/bin/env python3
"""Render one terracotta doodle card for every phrase in the Spanish video.

The phrase order and exact copy come from sketch-prompts/es-hl-356.json. The
existing phrase-specific doodle is keyed off its white background, recolored
as translucent charcoal, and scattered around a protected central text area.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps


ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "scripts/video/sketch-prompts/es-hl-356.json"
DOODLES = ROOT / "scripts/images"
FONT = ROOT / "scripts/video/fonts/Nunito.ttf"
MAIN_FONT = Path("/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf")
DEFAULT_OUT = ROOT / "output/phrase-cards"

SIZE = (1920, 1080)
BACKGROUND = (201, 92, 79, 255)  # muted terracotta sampled from the reference
CREAM = (255, 240, 190, 255)
CREAM_SECONDARY = (255, 240, 190, 205)
ICON_RGB = (62, 59, 62)
ICON_OPACITY = 104


def text_bbox(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0], box[3] - box[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    line = words[0]
    for word in words[1:]:
        candidate = f"{line} {word}"
        if text_bbox(draw, candidate, font)[0] <= max_width:
            line = candidate
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def fit_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_height: int,
    start_size: int,
    min_size: int,
    font_path: Path = FONT,
) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    for size in range(start_size, min_size - 1, -2):
        font = ImageFont.truetype(str(font_path), size)
        lines = wrap_text(draw, text, font, max_width)
        spacing = max(10, int(size * 0.18))
        heights = [text_bbox(draw, line, font)[1] for line in lines]
        if max((text_bbox(draw, line, font)[0] for line in lines), default=0) <= max_width:
            total = sum(heights) + spacing * (len(lines) - 1)
            if total <= max_height:
                return font, lines, spacing
    font = ImageFont.truetype(str(font_path), min_size)
    return font, wrap_text(draw, text, font, max_width), max(10, int(min_size * 0.18))


def load_recolored_doodle(path: Path) -> Image.Image:
    source = Image.open(path).convert("RGB")
    # Preserve antialiased edges while removing the near-white generated field.
    red, green, blue = source.split()
    distance = ImageChops.lighter(
        ImageChops.lighter(ImageOps.invert(red), ImageOps.invert(green)),
        ImageOps.invert(blue),
    )
    alpha = distance.point(
        lambda value: 0 if value < 9 else min(ICON_OPACITY, int((value - 8) * 0.58))
    )
    bbox = alpha.getbbox()
    if bbox is None:
        raise ValueError(f"No visible doodle found in {path}")
    alpha = alpha.crop(bbox)
    recolored = Image.new("RGBA", alpha.size, (*ICON_RGB, 0))
    recolored.putalpha(alpha)
    return recolored


def paste_icon(
    canvas: Image.Image,
    icon: Image.Image,
    center: tuple[int, int],
    box_size: int,
    angle: float,
    mirror: bool,
) -> None:
    item = ImageOps.mirror(icon) if mirror else icon
    scale = min(box_size / item.width, box_size / item.height)
    item = item.resize(
        (max(1, round(item.width * scale)), max(1, round(item.height * scale))),
        Image.Resampling.LANCZOS,
    )
    item = item.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    x = center[0] - item.width // 2
    y = center[1] - item.height // 2
    canvas.alpha_composite(item, (x, y))


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    center_y: int,
    spacing: int,
    fill: tuple[int, int, int, int],
) -> tuple[int, int]:
    heights = [text_bbox(draw, line, font)[1] for line in lines]
    total_height = sum(heights) + spacing * (len(lines) - 1)
    y = center_y - total_height // 2
    for line, height in zip(lines, heights):
        width, _ = text_bbox(draw, line, font)
        draw.text(((SIZE[0] - width) // 2, y), line, font=font, fill=fill)
        y += height + spacing
    return center_y - total_height // 2, center_y + total_height // 2


def find_doodle(phrase: dict) -> Path:
    candidates = sorted(DOODLES.glob(f"*_{phrase['id']}.png"))
    if len(candidates) != 1:
        raise FileNotFoundError(f"Expected one doodle for phrase {phrase['id']}, found {len(candidates)}")
    return candidates[0]


def render_card(phrase: dict, out_path: Path) -> None:
    canvas = Image.new("RGBA", SIZE, BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    icon = load_recolored_doodle(find_doodle(phrase))
    rng = random.Random(int(phrase["id"]) * 1009 + int(phrase["order"]))

    # Four peripheral placements keep the central 1240 x 500 text zone clear.
    placements = [
        ((210 + rng.randint(-35, 45), 195 + rng.randint(-35, 35)), rng.randint(245, 335)),
        ((1710 + rng.randint(-45, 35), 205 + rng.randint(-35, 40)), rng.randint(245, 335)),
        ((225 + rng.randint(-45, 35), 885 + rng.randint(-35, 30)), rng.randint(235, 320)),
        ((1695 + rng.randint(-35, 45), 875 + rng.randint(-30, 35)), rng.randint(235, 320)),
    ]
    for index, (center, box_size) in enumerate(placements):
        paste_icon(
            canvas,
            icon,
            center,
            box_size,
            rng.uniform(-16, 16),
            mirror=bool((index + int(phrase["order"])) % 2),
        )

    main_font, main_lines, main_spacing = fit_lines(
        draw,
        phrase["target"],
        max_width=1260,
        max_height=360,
        start_size=164,
        min_size=70,
        font_path=MAIN_FONT if MAIN_FONT.exists() else FONT,
    )
    main_top, main_bottom = draw_centered_lines(
        draw, main_lines, main_font, center_y=500, spacing=main_spacing, fill=CREAM
    )

    english_font, english_lines, english_spacing = fit_lines(
        draw, phrase["en"], max_width=1120, max_height=130, start_size=54, min_size=34
    )
    english_heights = [text_bbox(draw, line, english_font)[1] for line in english_lines]
    english_total = sum(english_heights) + english_spacing * (len(english_lines) - 1)
    english_center = min(770, main_bottom + 66 + english_total // 2)
    draw_centered_lines(
        draw,
        english_lines,
        english_font,
        center_y=english_center,
        spacing=english_spacing,
        fill=CREAM_SECONDARY,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=95)


def make_contact_sheet(paths: list[Path], destination: Path) -> None:
    selected = paths[:: max(1, math.ceil(len(paths) / 20))][:20]
    thumb_size = (480, 270)
    sheet = Image.new("RGB", (thumb_size[0] * 4, thumb_size[1] * 5), (245, 245, 245))
    for index, path in enumerate(selected):
        thumb = Image.open(path).convert("RGB").resize(thumb_size, Image.Resampling.LANCZOS)
        sheet.paste(thumb, ((index % 4) * thumb_size[0], (index // 4) * thumb_size[1]))
    sheet.save(destination, quality=92)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    data = json.loads(PROMPTS.read_text(encoding="utf-8"))
    phrases = data["phrases"][: args.limit]
    written: list[Path] = []
    for phrase in phrases:
        destination = args.out / f"{int(phrase['order']):03d}_{phrase['id']}.png"
        render_card(phrase, destination)
        written.append(destination)

    manifest = {
        "count": len(written),
        "size": list(SIZE),
        "background": "#C95C4F",
        "mainText": "#FFF0BE",
        "iconColor": "#3E3B3E",
        "iconOpacity": ICON_OPACITY / 255,
        "cards": [path.name for path in written],
    }
    (args.out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    make_contact_sheet(written, args.out / "contact-sheet.jpg")
    print(f"Rendered {len(written)} cards to {args.out}")


if __name__ == "__main__":
    main()
