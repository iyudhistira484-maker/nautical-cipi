"""Pixel-art Nautical-style gradient rank badge renderer (Pillow, integer-scaled).

v3: Full vibrant left->right gradient fill + matching bright gradient border (no black
tray, no colored side caps), 5x5 Nautical pixel font, and 7x7 themed pixel icons.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from PIL import Image

try:
    from .font_5x5 import FONT_5X5, char_width_5x5
except ImportError:  # Allow running as a top-level script
    from font_5x5 import FONT_5X5, char_width_5x5

RGBA = Tuple[int, int, int, int]

STYLE_HEIGHTS: Dict[str, int] = {
    "compact": 9,   # height: 9, ascent: 8  -> zero overlap on 9px chat/TAB line pitch
    "chunky": 11,   # height: 11, ascent: 9 -> exact reference double-rim + breathing gap (GUI/menus)
}
STYLE_ASCENT: Dict[str, int] = {
    "compact": 8,
    "chunky": 9,
}

# Pixel icons on a logical grid up to 7x7.
# H = highlight, M = main tone, D = dark tone (mapped via ICON_THEMES).
ICONS: Dict[str, Tuple[str, ...]] = {
    "star": (
        "...M...",
        "..MMM..",
        ".MHMMM.",
        "MMMMMMM",
        ".MDMMM.",
        ".MD.DM.",
        ".D...D.",
    ),
    "crown": (
        "M..H..M",
        "MM.H.MM",
        "MMMMMMM",
        "MHMMHMM",
        "MDDDDDM",
        "DDDDDDD",
    ),
    "bolt": (
        "...MM",
        "..MMM",
        ".HMM.",
        "MMMMM",
        "..MM.",
        ".MD..",
        ".D...",
    ),
    "gem": (
        ".HHHHH.",
        "HHMMMMD",
        ".MMMMD.",
        "..MMD..",
        "...D...",
    ),
    "heart": (
        ".HH.MM.",
        "MHHMMMM",
        "MMMMMMD",
        ".MMMMD.",
        "..MMD..",
        "...D...",
    ),
    "sparkle": (
        "...H...",
        "...M...",
        "..MMM..",
        "HHMMMDD",
        "..MMM..",
        "...D...",
        "...D...",
    ),
    "shield": (
        "MMMMMMM",
        "MHMMMMM",
        "MMMMMMD",
        "MMMMMMD",
        ".MMMMD.",
        "..MMD..",
        "...D...",
    ),
    "sword": (
        ".....HH",
        "....HMM",
        "...HMM.",
        "M.HMM..",
        ".MM....",
        "MM.D...",
        "M......",
    ),
    "play": (
        ".MMMMM.",
        "M..MMMM",
        "M...MMM",
        "M..MMMM",
        ".MMMMM.",
    ),
    "chat": (
        "MMMMMMM",
        "M.M.M.M",
        "MMMMMMM",
        "MMMMMMM",
        ".MMM...",
        "..M....",
    ),
    "camera": (
        "..HH...",
        "MMMMMMM",
        "MM...MM",
        "MM.M.MM",
        "MM...MM",
        "MMMMMMM",
    ),
    "hammer": (
        ".HHHH..",
        "MMMMMM.",
        "..MM...",
        "...D...",
        "....D..",
        ".....D.",
        "......D",
    ),
    "code": (
        "..H.H..",
        ".H...H.",
        "H.....H",
        ".D...D.",
        "..D.D..",
    ),
    "cross": (
        "HH...MM",
        ".HM.MD.",
        "..HMD..",
        "...M...",
        "..HMD..",
        ".HM.MD.",
        "MM...DD",
    ),
    "paw": (
        ".M.M.M.",
        "M.M.M.M",
        ".HHHM..",
        "MHHHMMM",
        "MMMMMMM",
        ".MMMMM.",
        "..DDD..",
    ),
    # --- v3.8 Clean Scoreboard UI icons (7x7, no text bars/lines) ---
    "clock": (
        "..MMM..",
        ".MHHHM.",
        "MHHDMMD",
        "MHMDDDM",
        "MMMMMDD",
        ".MDDDM.",
        "..DDD..",
    ),
    "coin": (
        "..MMM..",
        ".MHHHM.",
        "MHHDMMD",
        "MHHDMMD",
        "MDHDMMD",
        ".MDDDM.",
        "..DDD..",
    ),
    "shard": (
        "...H...",
        "..HHM..",
        ".HHMMD.",
        "HHMMMDD",
        ".MMMDD.",
        "..MDD..",
        "...D...",
    ),
    "players": (
        ".MM.MMM",
        "MHMHHHM",
        ".M.HHDM",
        "HHHHHDD",
        "HHHHHHM",
        "HHHHHMM",
        "DDDDDDD",
    ),
    "globe": (
        "..MMM..",
        ".MHHHM.",
        "MHMHMDM",
        "HHHHHHH",
        "MDMDMDM",
        ".MDDDM.",
        "..DDD..",
    ),
    "signal": (
        ".....HH",
        ".....HM",
        "..H..HM",
        "..HM.HM",
        "HHHM.HM",
        "HHHMDDM",
        "DDDDDDD",
    ),
}

ICON_THEMES: Dict[str, Dict[str, str]] = {
    "gold": {"H": "#FEFCE8", "M": "#FACC15", "D": "#EAB308"},
    "cream": {"H": "#FFFFFF", "M": "#FEF08A", "D": "#FACC15"},
    "ice": {"H": "#FFFFFF", "M": "#F1F5F9", "D": "#CBD5E1"},
    "rose": {"H": "#FFF1F2", "M": "#FBCFE8", "D": "#F472B6"},
    "mint": {"H": "#ECFEFF", "M": "#A7F3D0", "D": "#34D399"},
    "lilac": {"H": "#FAF5FF", "M": "#E9D5FF", "D": "#C084FC"},
    "sky": {"H": "#F0F9FF", "M": "#7DD3FC", "D": "#38BDF8"},
}

BLACK: RGBA = (0, 0, 0, 255)
WHITE: RGBA = (255, 255, 255, 255)


def hex_rgba(value: str, alpha: int = 255) -> RGBA:
    value = value.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Warna hex harus 6 digit (#RRGGBB), dapat: {value!r}")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), alpha)


def rgba_hex(c: RGBA) -> str:
    return "#%02X%02X%02X" % (c[0], c[1], c[2])


def mix(a: RGBA, b: RGBA, t: float) -> RGBA:
    t = max(0.0, min(1.0, t))
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
        255,
    )


def palette(base_hex: str, color_to: str | None = None) -> Dict[str, RGBA]:
    """Backwards-compatible palette helper (now returns vibrant gradient tones, not black tray)."""
    left = hex_rgba(base_hex)
    right = hex_rgba(color_to) if color_to else mix(left, WHITE, 0.18)
    return {
        "fill_left": left,
        "fill_right": right,
        "rim_left": mix(left, WHITE, 0.38),
        "rim_right": mix(right, WHITE, 0.38),
        "outline": mix(left, BLACK, 0.35),
        "shadow": mix(mix(left, right, 0.5), BLACK, 0.78),
        "text": WHITE,
        "icon": hex_rgba(ICON_THEMES["gold"]["M"]),
    }


@dataclass(frozen=True)
class BadgeSpec:
    text: str
    color: str                     # interior gradient left stop (#RRGGBB)
    color_to: str = ""             # interior gradient right stop (auto-derived if empty)
    rim: str = ""                  # border gradient left stop (auto-derived if empty)
    rim_to: str = ""               # border gradient right stop (auto-derived if empty)
    icon_left: str = ""
    icon_right: str = ""
    icon_theme: str = ""           # gold | cream | ice | rose | mint | lilac (auto if empty)
    style: str = "compact"         # "compact" (9px, chat/TAB safe) or "chunky" (11px, GUI/menu)
    bold: bool = False             # reserved for API compatibility (5x5 font is single-stroke)


def text_pixel_width(text: str, bold: bool = False) -> int:
    if not text:
        return 0
    return sum(char_width_5x5(ch) for ch in text.upper()) - 1


def _icon_size(icon: str) -> Tuple[int, int]:
    if icon not in ICONS:
        return (0, 0)
    rows = ICONS[icon]
    return (len(rows[0]), len(rows))


def _icon_width(icon: str) -> int:
    w, _ = _icon_size(icon)
    return w + 2 if w else 0  # icon width + 2px gap after it


def _default_theme(icon: str) -> str:
    return "gold" if icon in ("star", "crown", "bolt") else "ice"


def render_badge_logical(spec: BadgeSpec) -> Image.Image:
    """Render badge at 1x logical pixels (1 pixel here = 1 in-game GUI pixel)."""
    if spec.style not in STYLE_HEIGHTS:
        raise ValueError(f"Unknown style {spec.style!r}; choose from {list(STYLE_HEIGHTS)}")

    text = spec.text.upper()
    for ch in text:
        if ch != " " and ch not in FONT_5X5:
            raise ValueError(f"Unsupported character {ch!r} in badge text {text!r}")

    cl = hex_rgba(spec.color)
    cr = hex_rgba(spec.color_to) if spec.color_to else mix(cl, WHITE, 0.18)
    rl = hex_rgba(spec.rim) if spec.rim else mix(cl, WHITE, 0.38)
    rr = hex_rgba(spec.rim_to) if spec.rim_to else mix(cr, WHITE, 0.38)

    tw = text_pixel_width(text)
    lw = _icon_width(spec.icon_left)
    rw = _icon_width(spec.icon_right)

    # x=0 border | x=1 inner gap | content | 1px shadow room + 1px gap | border
    pad_left = 2
    pad_right = 3
    width = pad_left + lw + tw + rw + pad_right
    height = STYLE_HEIGHTS[spec.style]
    text_y = 2 if spec.style == "compact" else 3

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = img.load()
    shadow_col = mix(mix(cl, cr, 0.5), BLACK, 0.78)

    for y in range(height):
        for x in range(width):
            t = x / max(1, width - 1)
            fill = mix(cl, cr, t)
            rim = mix(rl, rr, t)
            edge = mix(fill, BLACK, 0.35)

            is_outer = x == 0 or x == width - 1 or y == 0 or y == height - 1
            if spec.style == "chunky":
                # Exact reference frame: 1px darker colored outer edge + 1px bright inner rim
                is_rim = x == 1 or x == width - 2 or y == 1 or y == height - 2
                if is_outer:
                    col = edge
                elif is_rim:
                    col = mix(rim, BLACK, 0.10) if y == height - 2 else rim
                elif y == 2:
                    col = mix(fill, rim, 0.22)
                elif y == height - 3:
                    col = mix(fill, BLACK, 0.12)
                else:
                    col = fill
            else:
                # 9px chat/TAB frame: bright gradient border + inner bevel rows (y=1 & y=7)
                if (x in (0, width - 1)) and (y in (0, height - 1)):
                    col = mix(rim, BLACK, 0.30)
                elif y == 0:
                    col = rim
                elif y == height - 1:
                    col = mix(rim, edge, 0.50)
                elif x == 0 or x == width - 1:
                    col = mix(rim, fill, 0.15)
                elif y == 1:
                    col = mix(fill, rim, 0.35)
                elif y == height - 2:
                    col = mix(fill, BLACK, 0.18)
                else:
                    col = fill
            px[x, y] = col

    def draw_bitmap(rows: Tuple[str, ...], ox: int, oy: int, mapping: Dict[str, RGBA], bold: bool = False) -> None:
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit in mapping:
                    for dx in range(2 if bold else 1):
                        tx, ty = ox + rx + dx, oy + ry
                        if 0 <= tx < width and 0 <= ty < height:
                            px[tx, ty] = mapping[bit]

    cursor = pad_left
    icon_band_h = 7 if spec.style == "compact" else 9
    icon_band_y = 1 if spec.style == "compact" else 1

    def draw_icon(name: str, ox: int) -> None:
        rows = ICONS[name]
        iw, ih = _icon_size(name)
        oy = icon_band_y + (icon_band_h - ih) // 2
        if spec.style == "compact" and ih < 7:
            # Align shorter icons visually centered on the 5px text (rows 2..6)
            oy = 2 + (5 - ih) // 2
        theme_name = spec.icon_theme or _default_theme(name)
        if theme_name not in ICON_THEMES:
            raise ValueError(f"Unknown icon_theme {theme_name!r}")
        theme = {k: hex_rgba(v) for k, v in ICON_THEMES[theme_name].items()}
        draw_bitmap(rows, ox + 1, oy + 1, {"H": shadow_col, "M": shadow_col, "D": shadow_col})
        draw_bitmap(rows, ox, oy, theme)

    if spec.icon_left in ICONS:
        draw_icon(spec.icon_left, cursor)
        cursor += _icon_width(spec.icon_left)

    glyph_map = {"#": WHITE, "1": WHITE}
    shadow_map = {"#": shadow_col, "1": shadow_col}

    # Pass 1: crisp 1px down-right hue-tinted text shadow
    sx = cursor
    for ch in text:
        if ch == " ":
            sx += char_width_5x5(ch)
            continue
        draw_bitmap(FONT_5X5[ch], sx + 1, text_y + 1, shadow_map, spec.bold)
        sx += char_width_5x5(ch) + (1 if spec.bold else 0)

    # Pass 2: pure white text
    tx = cursor
    for ch in text:
        if ch == " ":
            tx += char_width_5x5(ch)
            continue
        draw_bitmap(FONT_5X5[ch], tx, text_y, glyph_map, spec.bold)
        tx += char_width_5x5(ch) + (1 if spec.bold else 0)

    if spec.icon_right in ICONS:
        draw_icon(spec.icon_right, cursor + text_pixel_width(text, spec.bold) + 2)

    return img


def render_badge(spec: BadgeSpec, upscale: int = 4) -> Image.Image:
    """Render badge upscaled by an exact integer factor so Java/Bedrock never blur pixels."""
    logical = render_badge_logical(spec)
    return logical.resize((logical.width * upscale, logical.height * upscale), Image.NEAREST)
