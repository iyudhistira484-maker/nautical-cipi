"""Pixel-art Nautical-style rank badge renderer (Pillow, integer-scaled)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from PIL import Image

try:
    from .font_5x7 import FONT_5X7, char_width
except ImportError:  # Allow running as a top-level script
    from font_5x7 import FONT_5X7, char_width

RGBA = Tuple[int, int, int, int]

STYLE_HEIGHTS: Dict[str, int] = {
    "compact": 9,   # height: 9, ascent: 8  -> 1px breathing room between chat/TAB lines
    "chunky": 10,   # height: 10, ascent: 9 -> full black outer frame like Nautical V3 gallery
}
STYLE_ASCENT: Dict[str, int] = {
    "compact": 8,
    "chunky": 9,
}

# 5x5 pixel-art icons drawn on the same logical grid as the text.
ICONS: Dict[str, Tuple[str, ...]] = {
    "sparkle": (
        "..#..",
        ".###.",
        "#####",
        ".###.",
        "..#..",
    ),
    "star": (
        "..#..",
        "#####",
        ".###.",
        ".###.",
        ".#.#.",
    ),
    "heart": (
        ".#.#.",
        "#####",
        "#####",
        ".###.",
        "..#..",
    ),
    "crown": (
        "#.#.#",
        "#####",
        "#####",
        "#####",
        ".###.",
    ),
    "cross": (
        "#...#",
        ".#.#.",
        "..#..",
        ".#.#.",
        "#...#",
    ),
    "bolt": (
        "...##",
        "..##.",
        "#####",
        ".##..",
        "##...",
    ),
    "gem": (
        ".###.",
        "#####",
        ".###.",
        ".###.",
        "..#..",
    ),
}


def hex_rgba(value: str, alpha: int = 255) -> RGBA:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def mix(a: RGBA, b: RGBA, t: float) -> RGBA:
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
        255,
    )


def palette(base_hex: str) -> Dict[str, RGBA]:
    """Build a 7-tone 3D bevel palette from one vibrant rank color."""
    base = hex_rgba(base_hex)
    white: RGBA = (255, 255, 255, 255)
    black: RGBA = (0, 0, 0, 255)
    return {
        "outline": (8, 8, 11, 255),
        "highlight": mix(base, white, 0.50),
        "border": base,
        "bevel": mix(base, black, 0.45),
        "bg": mix(base, black, 0.86),
        "inner_shine": mix(base, black, 0.72),
        "shadow": mix(base, black, 0.72),
        "text": white,
        "icon": mix(base, white, 0.70),
    }


@dataclass(frozen=True)
class BadgeSpec:
    text: str
    color: str
    icon_left: str = ""
    icon_right: str = ""
    style: str = "chunky"  # "chunky" (10px) or "compact" (9px)
    bold: bool = False


def text_pixel_width(text: str, bold: bool = False) -> int:
    if not text:
        return 0
    total = 0
    for ch in text.upper():
        total += char_width(ch) + (1 if bold and ch != " " else 0)
    return total - 1


def _icon_width(icon: str) -> int:
    return len(ICONS[icon][0]) + 2 if icon in ICONS else 0


def render_badge_logical(spec: BadgeSpec) -> Image.Image:
    """Render badge at 1x logical pixels (1 pixel here = 1 in-game GUI pixel)."""
    if spec.style not in STYLE_HEIGHTS:
        raise ValueError(f"Unknown style {spec.style!r}; choose from {list(STYLE_HEIGHTS)}")

    pal = palette(spec.color)
    text = spec.text.upper()
    for ch in text:
        if ch != " " and ch not in FONT_5X7:
            raise ValueError(f"Unsupported character {ch!r} in badge text {text!r}")

    tw = text_pixel_width(text, spec.bold)
    lw = _icon_width(spec.icon_left)
    rw = _icon_width(spec.icon_right)

    # x=0: black outline | x=1: colored border | x=2..3: dark inner pad | content | pad | border | outline
    pad_left = 4
    pad_right = 4
    width = pad_left + lw + tw + rw + pad_right

    height = STYLE_HEIGHTS[spec.style]
    text_y = 1 if spec.style == "compact" else 2
    icon_y = 2 if spec.style == "compact" else 3

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()

    for y in range(height):
        for x in range(width):
            if x == 0 or x == width - 1:
                px[x, y] = pal["outline"]
            elif spec.style == "chunky" and (y == 0 or y == height - 1):
                px[x, y] = pal["outline"]
            elif y == 0:
                px[x, y] = pal["highlight"]
            elif y == 1 and spec.style == "chunky":
                px[x, y] = pal["highlight"]
            elif y == height - 1:
                px[x, y] = pal["outline"] if spec.style == "chunky" else pal["bevel"]
            elif y == height - 2 and spec.style == "chunky":
                px[x, y] = pal["bevel"]
            elif x == 1 or x == width - 2:
                px[x, y] = pal["border"] if y < height - 2 else pal["bevel"]
            else:
                px[x, y] = pal["bg"]

    # Subtle 1px inner bottom shine above the bevel (gives the inset 3D tray look)
    inner_shine_y = height - 2 if spec.style == "chunky" else height - 1
    # Tiny top-right notch accent like Nautical badges
    if width > 12:
        px[width - 3, 0 if spec.style == "compact" else 1] = pal["highlight"]

    def draw_bitmap(rows: Tuple[str, ...], ox: int, oy: int, color: RGBA, bold: bool = False) -> None:
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit in ("1", "#"):
                    for dx in range(2 if bold else 1):
                        tx, ty = ox + rx + dx, oy + ry
                        if 0 <= tx < width and 0 <= ty < height:
                            px[tx, ty] = color

    cursor = pad_left

    def draw_icon(name: str, ox: int) -> None:
        rows = ICONS[name]
        draw_bitmap(rows, ox + 1, icon_y + 1, pal["shadow"])
        draw_bitmap(rows, ox, icon_y, pal["icon"])

    if spec.icon_left in ICONS:
        draw_icon(spec.icon_left, cursor)
        cursor += _icon_width(spec.icon_left)

    # Pass 1: crisp 1px down-right text shadow
    sx = cursor
    for ch in text:
        if ch == " ":
            sx += char_width(ch)
            continue
        draw_bitmap(FONT_5X7[ch], sx + 1, text_y + 1, pal["shadow"], spec.bold)
        sx += char_width(ch) + (1 if spec.bold else 0)

    # Pass 2: pure white text
    tx = cursor
    for ch in text:
        if ch == " ":
            tx += char_width(ch)
            continue
        draw_bitmap(FONT_5X7[ch], tx, text_y, pal["text"], spec.bold)
        tx += char_width(ch) + (1 if spec.bold else 0)

    if spec.icon_right in ICONS:
        draw_icon(spec.icon_right, cursor + tw + 2)

    return img


def render_badge(spec: BadgeSpec, upscale: int = 4) -> Image.Image:
    """Render badge upscaled by an exact integer factor so Java/Bedrock never blur pixels."""
    logical = render_badge_logical(spec)
    return logical.resize((logical.width * upscale, logical.height * upscale), Image.NEAREST)
