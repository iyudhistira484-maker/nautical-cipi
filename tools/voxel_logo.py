"""Procedural 3D voxel CIPI SMP logo (inspired by chunky 'CLEAN SCOREBOARD' block typography).

100% integer-grid pixel art -> infinitely crisp via NEAREST integer upscale (no resample blur).
Palette is adapted to CipiSMP Nautical rank rims:
  - Top word  'CIPI': ice highlight -> sky #7DD3FC -> lilac #C084FC, deep indigo 3D extrusion
  - Bottom    'SMP' : ice-pink highlight -> pink #F472B6 -> lilac #C084FC, deep plum 3D extrusion
  - Accent          : tiny gold #FDE047 sparkle (matches Star Cipi / rank icons)
  - Outline         : rich dark ink-navy #0B0A1A (reads crisp on both dark & light backgrounds)

Outputs:
  - render_voxel_stacked()  : stacked 'CIPI' / 'SMP' badge (TAB header, welcome MOTD, 4K PNG)
  - render_voxel_wordmark() : single-line 'CIPI SMP' <= 9px tall (scoreboard line 0, zero spacers!)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from .font_5x5 import FONT_5X5

RGBA = tuple[int, int, int, int]

INK: RGBA = (11, 10, 26, 255)

# Chunky 2px-stroke block glyphs (rows of '#'/'.'), modeled after bold voxel title art.
BOLD_GLYPHS: dict[str, tuple[str, ...]] = {
    "C": (
        "..#####.",
        ".#######",
        "###.....",
        "##......",
        "##......",
        "##......",
        "###.....",
        ".#######",
        "..#####.",
    ),
    "I": (
        "####",
        "####",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        ".##.",
        "####",
        "####",
    ),
    "P": (
        "#######.",
        "##....##",
        "##....##",
        "##....##",
        "########",
        "######..",
        "##......",
        "##......",
        "##......",
    ),
    "S": (
        "..#####",
        ".######",
        "##.....",
        "###....",
        ".#####.",
        "....###",
        ".....##",
        "######.",
        "#####..",
    ),
    "M": (
        "##.....##",
        "###...###",
        "####.####",
        "##.#.#.##",
        "##..#..##",
        "##.....##",
        "##.....##",
        "##.....##",
        "##.....##",
    ),
}

# Small 5x5 glyphs with a clearer classic 'M' (instead of comb-like 5x5 M)
SMALL_GLYPHS: dict[str, tuple[str, ...]] = {
    **{ch: FONT_5X5[ch] for ch in ("C", "I", "P", "S")},
    "M": (
        "#...#",
        "##.##",
        "#.#.#",
        "#...#",
        "#...#",
    ),
}

# Nautical gradient stops (top -> bottom of letter front face)
SKY_FACE = [(240, 249, 255), (186, 230, 253), (125, 211, 252), (99, 102, 241)]
SKY_SIDE = (96, 165, 250)
SKY_DEPTH = [(56, 54, 148), (30, 27, 75)]

PINK_FACE = [(253, 242, 248), (249, 168, 212), (244, 114, 182), (216, 112, 240)]
PINK_SIDE = (236, 72, 153)
PINK_DEPTH = [(134, 32, 142), (74, 10, 110)]


def _blend_rgba(a: RGBA, b: RGBA, t: float) -> RGBA:
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
        255,
    )


def _lerp_stops(stops: list[tuple[int, int, int]], t: float) -> RGBA:
    t = max(0.0, min(1.0, t))
    if len(stops) == 1:
        return (*stops[0], 255)
    pos = t * (len(stops) - 1)
    i = min(len(stops) - 2, int(pos))
    f = pos - i
    a, b = stops[i], stops[i + 1]
    return (round(a[0] + (b[0] - a[0]) * f), round(a[1] + (b[1] - a[1]) * f), round(a[2] + (b[2] - a[2]) * f), 255)


def _word_mask(word: str, glyphs: dict[str, tuple[str, ...]], gap: int, slant_rows: int) -> tuple[set[tuple[int, int]], int, int]:
    """Rasterize a word onto an integer grid; top rows shift right by up to slant_rows px (italic voxel)."""
    pts: set[tuple[int, int]] = set()
    x = slant_rows
    height = max(len(glyphs[ch]) for ch in word)
    for idx, ch in enumerate(word):
        g = glyphs[ch]
        gw = len(g[0])
        gh = len(g)
        for ry, row in enumerate(g):
            # Slant: top row gets +slant_rows, bottom row gets +0
            sx = round((height - 1 - ry) * slant_rows / max(1, height - 1))
            for rx, bit in enumerate(row):
                if bit == "#":
                    pts.add((x + rx + sx, ry))
        if idx < len(word) - 1:
            x += gw + gap
    max_x = max(p[0] for p in pts)
    max_y = max(p[1] for p in pts)
    return pts, max_x + 1, max_y + 1


def _dilate(mask: set[tuple[int, int]]) -> set[tuple[int, int]]:
    out = set(mask)
    for x, y in mask:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            out.add((x + dx, y + dy))
    return out


def _shade_word(
    canvas: dict[tuple[int, int], RGBA],
    mask: set[tuple[int, int]],
    ox: int,
    oy: int,
    depth: int,
    face_stops: list[tuple[int, int, int]],
    side_col: tuple[int, int, int],
    depth_stops: list[tuple[int, int, int]],
    outline: bool = True,
) -> None:
    """Draw 3D extruded voxel word: outline -> down-right extrusion -> beveled front face."""
    shifted = {(x + ox, y + oy) for x, y in mask}
    # 1) Extrusion mask: union of shifts from 1..depth along (+1,+1)
    extrude: set[tuple[int, int]] = set()
    for step in range(1, depth + 1):
        for x, y in shifted:
            extrude.add((x + step, y + step))
    solid = shifted | extrude
    if outline:
        for x, y in _dilate(solid) - solid:
            canvas[(x, y)] = INK
    for x, y in sorted(extrude - shifted, key=lambda p: p[1]):
        canvas[(x, y)] = _lerp_stops(depth_stops, y / max(1, max(py for _, py in solid)))
    # 2) Front face with vertical gradient + 1px top highlight + right/bottom bevel
    ys = [y for _, y in shifted]
    y0, y1 = min(ys), max(ys)
    for x, y in sorted(shifted, key=lambda p: (p[1], p[0])):
        t = (y - y0) / max(1, y1 - y0)
        col = _lerp_stops(face_stops, t)
        if y == y0:
            # Full bright ice top bevel on the uppermost edge only
            col = _lerp_stops(face_stops, 0.0)
        elif (x, y - 1) not in shifted:
            # Subtle inner ledge highlight (35%) so middle bars keep their sky/pink hue
            col = _blend_rgba(col, _lerp_stops(face_stops, 0.0), 0.35)
        elif (x + 1, y) not in shifted or ((x, y + 1) not in shifted and t > 0.5):
            # Right / bottom bevel blends toward side tone
            col = (round((col[0] + side_col[0]) / 2), round((col[1] + side_col[1]) / 2), round((col[2] + side_col[2]) / 2), 255)
        canvas[(x, y)] = col


def _to_image(canvas: dict[tuple[int, int], RGBA], w: int, h: int, scale: int = 1) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for (x, y), col in canvas.items():
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = col
    if scale != 1:
        img = img.resize((w * scale, h * scale), Image.NEAREST)
    return img


def render_voxel_stacked(scale: int = 1, pad: int = 0) -> Image.Image:
    """Stacked 3D voxel 'CIPI' over 'SMP' emblem (open counters, depth=2, gold twinkle)."""
    top_pts, top_w, _ = _word_mask("CIPI", BOLD_GLYPHS, gap=1, slant_rows=2)
    bot_pts, bot_w, _ = _word_mask("SMP", BOLD_GLYPHS, gap=1, slant_rows=2)
    depth = 2
    gap_y = 2
    inner_w = max(top_w, bot_w)
    content_w = inner_w + depth + 7  # 1px left pad + inner_w + depth + 5px twinkle span + 1px right margin
    content_h = 9 + gap_y + 9 + depth + 2 + 2 + 1  # +1 top margin above twinkle, +1 bottom margin below outline
    w, h = content_w + pad * 2, content_h + pad * 2
    canvas: dict[tuple[int, int], RGBA] = {}
    ox_top = 1 + pad + (inner_w - top_w) // 2
    ox_bot = 1 + pad + (inner_w - bot_w) // 2
    oy_top = 3 + pad
    oy_bot = oy_top + 9 + gap_y
    _shade_word(canvas, bot_pts, ox_bot, oy_bot, depth, PINK_FACE, PINK_SIDE, PINK_DEPTH)
    _shade_word(canvas, top_pts, ox_top, oy_top, depth, SKY_FACE, SKY_SIDE, SKY_DEPTH)

    # Tiny 4-point gold twinkle floating just off the top-right tip of 'I' (Star Cipi accent)
    spark_x = 1 + pad + inner_w + depth
    spark_y = 1 + pad
    spark = [
        (2, 0, (254, 252, 232, 255)),
        (2, 1, (253, 224, 71, 255)),
        (0, 2, (253, 224, 71, 255)), (1, 2, (254, 252, 232, 255)), (2, 2, (255, 255, 255, 255)),
        (3, 2, (254, 240, 138, 255)), (4, 2, (245, 158, 11, 255)),
        (2, 3, (245, 158, 11, 255)),
        (2, 4, (245, 158, 11, 255)),
    ]
    for dx, dy, col in spark:
        canvas[(spark_x + dx, spark_y + dy)] = col

    return _to_image(canvas, w, h, scale=scale)


def render_voxel_wordmark(scale: int = 1, pad_x: int = 0) -> Image.Image:
    """Single-line 3D voxel 'CIPI SMP' fitting inside a 9px-high Minecraft text row.

    Layout: 1px outline + 5px letter + 1px extrude + 1px bottom outline = 8px content on 9px canvas.
    'CIPI' uses sky/lilac; 'SMP' uses pink/lilac; no blank spacer rows required anywhere.
    """
    cipi_pts, cipi_w, _ = _word_mask("CIPI", SMALL_GLYPHS, gap=1, slant_rows=1)
    smp_pts, smp_w, _ = _word_mask("SMP", SMALL_GLYPHS, gap=1, slant_rows=1)
    depth = 1
    space_w = 4  # 2px transparent gap between CIPI right-outline and SMP left-outline
    content_w = cipi_w + space_w + smp_w + depth + 2
    content_h = 5 + depth + 2  # 8
    w = content_w + pad_x * 2
    h = 9
    canvas: dict[tuple[int, int], RGBA] = {}
    oy = 1  # rows 1..8 -> top at ascent-7, bottom at baseline (clean 9px row!)
    ox1 = 1 + pad_x
    ox2 = ox1 + cipi_w + space_w
    _shade_word(canvas, cipi_pts, ox1, oy, depth, SKY_FACE, SKY_SIDE, SKY_DEPTH)
    _shade_word(canvas, smp_pts, ox2, oy, depth, PINK_FACE, PINK_SIDE, PINK_DEPTH)
    return _to_image(canvas, w, h, scale=scale)


def export_voxel_4k(dst: Path, canvas_size: tuple[int, int] = (3840, 1920)) -> Path:
    """Render crisp 4K transparent PNG of the stacked Nautical voxel logo on a 3840x1920 canvas."""
    base = render_voxel_stacked(scale=1, pad=2)
    # Integer scale so every edge stays razor sharp; target ~1500px height inside 1920px canvas
    scale = max(1, (canvas_size[1] - 240) // base.height)
    logo = render_voxel_stacked(scale=scale, pad=2)
    out = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    out.alpha_composite(logo, ((canvas_size[0] - logo.width) // 2, (canvas_size[1] - logo.height) // 2))
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, optimize=True)
    return dst


if __name__ == "__main__":
    import sys

    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp")
    out_dir.mkdir(parents=True, exist_ok=True)
    s1 = render_voxel_stacked()
    w1 = render_voxel_wordmark(pad_x=2)
    print("stacked logical:", s1.size, "| wordmark logical:", w1.size)
    # Preview sheet: dark + light strips
    sheet_w = 260
    sheet_h = 150
    for bg_name, bg in (("dark", (18, 16, 28, 255)), ("light", (240, 244, 252, 255))):
        sheet = Image.new("RGBA", (sheet_w, sheet_h), bg)
        sheet.alpha_composite(s1, ((sheet_w - s1.width) // 2, 8))
        sheet.alpha_composite(w1, ((sheet_w - w1.width) // 2, 48))
        sheet.alpha_composite(render_voxel_wordmark(scale=3, pad_x=2), (10, 65))
        sheet.resize((sheet_w * 3, sheet_h * 3), Image.NEAREST).save(out_dir / f"voxel_preview_{bg_name}.png")
