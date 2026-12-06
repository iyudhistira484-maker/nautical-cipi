"""Shared Nautical UI kit palette + HD TAB ping-bar sprites (MC 1.20.2+ / 26.x).

Palette is taken directly from ranks.json rims & the CIPI SMP logo orbits so that
rank badges, TAB layout, scoreboard, bossbar, and ping bars read as one design system:
  PINK  #F472B6  (MEMBER CIPI rim_to)
  LILAC #C084FC  (MEMBER CIPI rim)
  SKY   #7DD3FC  (POP CIPI rim)
  ICE   #F5F3FF  (MILK CIPI rim_to / letter highlight)
  GOLD  #FDE047  (STAR CIPI rim & MEMBER CIPI star)
"""
from __future__ import annotations

from PIL import Image, ImageDraw

NAUTICAL = {
    "pink": "#F472B6",
    "pink_deep": "#DB2777",
    "lilac": "#C084FC",
    "purple": "#8B5CF6",
    "sky": "#7DD3FC",
    "sky_deep": "#38BDF8",
    "ice": "#F5F3FF",
    "gold": "#FDE047",
    "amber": "#F59E0B",
    "mint": "#86EFAC",
    "muted": "#475569",
}


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


def multi_stop_rgb(stops: list[str], t: float) -> tuple[int, int, int]:
    cols = [hex_rgb(s) for s in stops]
    if len(cols) == 1:
        return cols[0]
    pos = max(0.0, min(1.0, t)) * (len(cols) - 1)
    idx = min(len(cols) - 2, int(pos))
    return lerp_rgb(cols[idx], cols[idx + 1], pos - idx)


def _draw_ping_bars(lit: int, stops: list[str]) -> Image.Image:
    """Draw vanilla 10x8 ping geometry at 4x (40x32) with softly rounded Nautical bars."""
    img = Image.new("RGBA", (40, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    bar_w, gap, bottom = 5, 3, 28
    total_w = 5 * bar_w + 4 * gap  # 37px -> 1px margin left/right
    x_start = (40 - total_w) // 2
    for i in range(5):
        h = 8 + i * 4  # 2..6 logical px tall
        x0 = x_start + i * (bar_w + gap)
        x1 = x0 + bar_w - 1
        y0 = bottom - h
        y1 = bottom - 1
        if i < lit:
            t = i / 4
            top_col = multi_stop_rgb(stops, t)
            bot_col = lerp_rgb(top_col, (30, 20, 60), 0.22)
            for y in range(y0, y1 + 1):
                ty = (y - y0) / max(1, y1 - y0)
                c = lerp_rgb(top_col, bot_col, ty)
                draw.line((x0, y, x1, y), fill=(*c, 255))
            # round the top corners by 1 tex px (0.25 logical px) for a polished HD edge
            draw.point((x0, y0), fill=(0, 0, 0, 0))
            draw.point((x1, y0), fill=(0, 0, 0, 0))
        else:
            draw.rounded_rectangle((x0, y0, x1, y1), radius=1, fill=(*hex_rgb(NAUTICAL["muted"]), 88))
    return img


def build_ping_sprites() -> dict[str, Image.Image]:
    """Return gui/sprites/icon/ping_*.png textures.

    ping_1 (>=1000ms, which TAB assigns to ALL fixed/empty layout slots via
    empty-slot-ping-value: 1000) is fully transparent -> zero green bars on dummy slots.
    """
    sprites = {
        "ping_1.png": Image.new("RGBA", (40, 32), (0, 0, 0, 0)),
        "ping_2.png": _draw_ping_bars(2, [NAUTICAL["gold"], NAUTICAL["amber"]]),
        "ping_3.png": _draw_ping_bars(3, [NAUTICAL["lilac"], NAUTICAL["pink"]]),
        "ping_4.png": _draw_ping_bars(4, [NAUTICAL["sky"], NAUTICAL["lilac"]]),
        "ping_5.png": _draw_ping_bars(5, [NAUTICAL["sky"], NAUTICAL["lilac"], NAUTICAL["pink"]]),
    }
    unknown = Image.new("RGBA", (40, 32), (0, 0, 0, 0))
    udraw = ImageDraw.Draw(unknown)
    rose = (*hex_rgb("#FB7185"), 255)
    for off in (-1, 0, 1):
        udraw.line((13, 9 + off, 26, 22 + off), fill=rose, width=1)
        udraw.line((26, 9 + off, 13, 22 + off), fill=rose, width=1)
        udraw.line((13 + off, 9, 26 + off, 22), fill=rose, width=1)
        udraw.line((26 + off, 9, 13 + off, 22), fill=rose, width=1)
    sprites["ping_unknown.png"] = unknown
    return sprites
