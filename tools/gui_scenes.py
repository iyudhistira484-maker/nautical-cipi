"""Hand-placed pixel-art scene thumbnails & Kraken decorations (Jinno Studio style).

Every shape uses flat 3-tone ramps + hard 1px outlines. No gradients, no noise,
no semi-transparent glows. Scenes render directly into the GUI background glyph.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from .font_5x5 import FONT_5X5
from .gui_palette import (
    AQUA_OUTLINE,
    BRASS_DEEP,
    BRASS_HI,
    BRASS_LO,
    BRASS_MID,
    CHART_FILL,
    CHART_GRID,
    CHART_WELL,
    CHART_WELL_HI,
    CHART_WELL_LO,
    CRIMSON_HI,
    CRIMSON_LO,
    CRIMSON_MID,
    ROPE_HI,
    ROPE_LO,
    ROPE_MID,
    TEAL_HI,
    TEAL_LO,
    TEAL_MID,
    WALNUT_DARK,
    WALNUT_DEEP,
    WALNUT_HI,
    WALNUT_MID,
    WALNUT_OUTLINE,
    BUBBLE_HI,
    BUBBLE_MID,
    CORAL_HI,
    CORAL_LO,
    CORAL_MID,
    GOLD,
    GOLD_DEEP,
    GOLD_HI,
    GOLD_LO,
    GOLD_MID,
    ICE,
    INK,
    KELP_HI,
    KELP_LO,
    KELP_MID,
    KRAKEN_OUTLINE,
    LILAC,
    LILAC_MID,
    MINT,
    PARCH_GRID,
    PINK,
    RAMP,
    RGBA,
    ROSE,
    SKY,
    SLATE,
    SLATE_DEEP,
    SLATE_HI,
    SUCKER_HI,
    SUCKER_MID,
    TENT_BODY,
    TENT_HI,
    TENT_LO,
    TENT_MID,
    TRANSPARENT,
    WHITE,
    WOOD_DARK,
    WOOD_HI,
    WOOD_MID,
    WOOD_OUTLINE,
    draw_bubble,
    rgba,
)


def text_5x5_width(text: str) -> int:
    if not text:
        return 0
    total = 0
    for ch in text.upper():
        if ch == " ":
            total += 3
        else:
            total += len(FONT_5X5.get(ch, FONT_5X5["?"])[0]) + 1
    return total - 1


def draw_text_5x5(
    img: Image.Image,
    x: int,
    y: int,
    text: str,
    fill: RGBA = WHITE,
    shadow: RGBA | None = INK,
    center: bool = False,
) -> None:
    if center:
        x -= text_5x5_width(text) // 2
    d = ImageDraw.Draw(img)
    cur = x
    for ch in text.upper():
        if ch == " ":
            cur += 3
            continue
        rows = FONT_5X5.get(ch, FONT_5X5["?"])
        if shadow is not None:
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == "#":
                        d.point((cur + rx + 1, y + ry + 1), fill=shadow)
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "#":
                    d.point((cur + rx, y + ry), fill=fill)
        cur += len(rows[0]) + 1


def _cloud(d: ImageDraw.ImageDraw, x: int, y: int, w: int) -> None:
    d.rectangle((x + 2, y, x + w - 3, y + 2), fill=WHITE)
    d.rectangle((x, y + 1, x + w - 1, y + 2), fill=WHITE)
    d.line((x, y + 3, x + w - 1, y + 3), fill=rgba("#DBEAFE"))
    d.rectangle((x + w // 2 - 1, y - 1, x + w // 2 + 2, y), fill=WHITE)


def _mini_tree(d: ImageDraw.ImageDraw, cx: int, ground_y: int, scale: int = 1) -> None:
    """Chunky 3-tone oak tree with dark silhouette."""
    trunk_w = 2 * scale
    trunk_h = 5 * scale
    d.rectangle((cx - trunk_w // 2 - 1, ground_y - trunk_h, cx + trunk_w // 2 + 1, ground_y), fill=WOOD_OUTLINE)
    d.rectangle((cx - trunk_w // 2, ground_y - trunk_h, cx + trunk_w // 2 - 1, ground_y - 1), fill=WOOD_MID)
    # Canopy blob mask
    r = 5 * scale
    cy = ground_y - trunk_h - r + 1
    boxes = [
        (cx - r, cy - r + scale, cx + r, cy + r - scale),
        (cx - r + scale, cy - r, cx + r - scale, cy + r),
    ]
    for x0, y0, x1, y1 in boxes:
        d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), fill=KELP_LO)
    for x0, y0, x1, y1 in boxes:
        d.rectangle((x0, y0, x1, y1), fill=KELP_MID)
    # Top-left leaf highlights & bottom-right shade
    d.rectangle((cx - r + scale, cy - r, cx + scale, cy - r + 2 * scale), fill=KELP_HI)
    d.rectangle((cx - r, cy - r + 2 * scale, cx - r + 2 * scale, cy), fill=KELP_HI)
    d.line((cx - r + scale, cy + r, cx + r - scale, cy + r), fill=rgba("#4D7C0F"))
    d.line((cx + r, cy - r + scale, cx + r, cy + r - scale), fill=rgba("#4D7C0F"))
    d.point((cx + 2 * scale, cy - scale), fill=KELP_HI)


def _scene_survival(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    horizon = y + h - 5
    d.rectangle((x, y, x + w - 1, horizon - 1), fill=rgba("#7DD3FC"))
    d.line((x, horizon - 2, x + w - 1, horizon - 2), fill=rgba("#BAE6FD"))
    _cloud(d, x + 3, y + 3, 13)
    if w > 45:
        _cloud(d, x + w - 17, y + 2, 12)
    # Distant hill
    d.polygon([(x + w // 3, horizon), (x + w // 2, horizon - 5), (x + w, horizon)], fill=rgba("#86EFAC"))
    # Ground
    d.rectangle((x, horizon, x + w - 1, y + h - 1), fill=rgba("#8C4A28"))
    d.line((x, horizon, x + w - 1, horizon), fill=KELP_HI)
    d.line((x, horizon + 1, x + w - 1, horizon + 1), fill=KELP_MID)
    for gx in range(x + 3, x + w - 2, 7):
        d.point((gx, y + h - 2), fill=WOOD_DARK)
    # Oak tree on left
    _mini_tree(d, x + 13, horizon - 1, scale=1)
    # Small starter house kept left of center overlay card
    if w >= 44:
        hx1 = x + w - (18 if w >= 60 else 6)
        hx0 = hx1 - 17
        hy1 = horizon - 1
        hy0 = max(y + 8, hy1 - 8)
        # Roof
        mid = (hx0 + hx1) // 2
        d.polygon([(hx0 - 2, hy0 + 1), (mid, hy0 - 5), (hx1 + 2, hy0 + 1)], fill=rgba("#7C2D12"))
        d.polygon([(hx0 - 1, hy0), (mid, hy0 - 4), (hx1 + 1, hy0)], fill=rgba("#C2410C"))
        d.line((hx0, hy0 - 1, mid - 1, hy0 - 4), fill=rgba("#FB923C"))
        # Walls
        d.rectangle((hx0, hy0 + 1, hx1, hy1), fill=WOOD_OUTLINE)
        d.rectangle((hx0 + 1, hy0 + 2, hx1 - 1, hy1 - 1), fill=WOOD_HI)
        d.line((hx0 + 1, hy0 + 5, hx1 - 1, hy0 + 5), fill=WOOD_MID)
        # Window & door
        d.rectangle((hx0 + 3, hy0 + 3, hx0 + 5, hy0 + 5), fill=WOOD_OUTLINE)
        d.rectangle((hx0 + 3, hy0 + 3, hx0 + 4, hy0 + 4), fill=GOLD_HI if f % 2 == 0 else GOLD)
        d.rectangle((hx1 - 5, hy1 - 5, hx1 - 2, hy1 - 1), fill=WOOD_DARK)
        d.point((hx1 - 3, hy1 - 3), fill=GOLD_MID)


def _scene_island(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#38BDF8"))
    d.rectangle((x, y + h - 4, x + w - 1, y + h - 1), fill=rgba("#7DD3FC"))
    _cloud(d, x + 2, y + 2, 11)
    _cloud(d, x + w - 15, y + h - 7, 12)
    cx = x + w // 2 + (2 if w >= 60 else -2)
    top = y + max(11, h // 2 + 1)
    half = min(16, w // 2 - 6)
    # Dirt/stone underside cone
    cone = [
        (cx - half + 1, top + 2, cx + half - 1, top + 4),
        (cx - half + 4, top + 5, cx + half - 4, top + 6),
        (cx - half + 7, top + 7, cx + half - 7, top + 8),
        (cx - 2, top + 9, cx + 2, top + 10),
    ]
    for x0, y0, x1, y1 in cone:
        if y1 < y + h:
            d.rectangle((x0 - 1, y0, x1 + 1, min(y1, y + h - 1) + 1), fill=rgba("#44403C"))
    for i, (x0, y0, x1, y1) in enumerate(cone):
        if y0 < y + h:
            d.rectangle((x0, y0, x1, min(y1, y + h - 1)), fill=rgba("#92400E") if i < 2 else rgba("#78716C"))
            d.line((x0, y0, x0 + 2, y0), fill=rgba("#B45309") if i < 2 else rgba("#A8A29E"))
    # Grass cap
    d.rectangle((cx - half - 1, top - 1, cx + half + 1, top + 3), fill=KELP_LO)
    d.rectangle((cx - half, top, cx + half, top + 2), fill=KELP_MID)
    d.line((cx - half, top, cx + half, top), fill=KELP_HI)
    # Mini tree on island
    if top - 10 >= y:
        _mini_tree(d, cx - 5, top - 1, scale=1)
    # Waterfall off right edge (animated white foam tick)
    wx = cx + half - 3
    d.line((wx - 1, top + 1, wx - 1, y + h - 1), fill=rgba("#BAE6FD"))
    d.line((wx, top + 1, wx, y + h - 1), fill=rgba("#60A5FA"))
    d.line((wx + 1, top + 1, wx + 1, y + h - 1), fill=rgba("#93C5FD"))
    fy = top + 2 + ((f * 2) % max(2, y + h - top - 3))
    d.point((wx - 1, fy), fill=WHITE)
    # Tiny satellite island
    sx, sy = x + w - 11, y + h - 8
    if sx > cx + half + 2:
        d.rectangle((sx - 3, sy, sx + 3, sy + 1), fill=KELP_MID)
        d.line((sx - 3, sy, sx + 3, sy), fill=KELP_HI)
        d.rectangle((sx - 2, sy + 2, sx + 2, sy + 3), fill=rgba("#78716C"))
        d.point((sx, sy + 4), fill=rgba("#44403C"))


def _scene_dungeon(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#0F172A"))
    floor_y = y + h - 5
    # Staggered stone bricks
    bh = 4
    for row, by in enumerate(range(y, floor_y, bh)):
        offset = -4 if row % 2 else 0
        for bx in range(x + offset, x + w, 8):
            x0, x1 = max(x, bx + 1), min(x + w - 1, bx + 7)
            if x1 >= x0:
                d.rectangle((x0, by + 1, x1, min(floor_y - 1, by + 3)), fill=rgba("#334155"))
                d.line((x0, by + 1, x1, by + 1), fill=rgba("#475569"))
    # Torch glow bricks on right (hard warm tint)
    tx, ty = x + w - 8, y + h // 2 - 1
    d.rectangle((tx - 3, ty - 3, min(x + w - 1, tx + 3), ty + 2), fill=rgba("#7C2D12"))
    d.line((tx, ty + 3, tx, ty), fill=rgba("#78350F"))
    d.rectangle((tx - 1, ty - 2 + (f % 2), tx + 1, ty), fill=rgba("#F97316"))
    d.point((tx, ty - 2 + (f % 2)), fill=GOLD_HI)
    # Barred cell window right of center overlay
    wx0 = x + (w // 2 + 1 if w >= 60 else 4)
    wx1 = min(x + w - 13, wx0 + 16)
    wy0, wy1 = y + 3, floor_y - 3
    d.rectangle((wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2), fill=rgba("#1E293B"))
    d.rectangle((wx0 - 1, wy0 - 1, wx1 + 1, wy1 + 1), fill=rgba("#64748B"))
    d.rectangle((wx0, wy0, wx1, wy1), fill=rgba("#020617"))
    d.line((wx0 + 1, wy0 + 1, wx1 - 1, wy0 + 1), fill=rgba("#1E3A8A"))
    span = max(4, wx1 - wx0)
    for i in range(1, 4):
        bx = wx0 + (span * i) // 4
        d.line((bx, wy0, bx, wy1), fill=rgba("#94A3B8"))
        if bx + 1 <= wx1:
            d.line((bx + 1, wy0, bx + 1, wy1), fill=rgba("#475569"))
    mid_y = (wy0 + wy1) // 2
    d.line((wx0, mid_y, wx1, mid_y), fill=rgba("#64748B"))
    # Perspective floor
    d.rectangle((x, floor_y, x + w - 1, y + h - 1), fill=rgba("#1E293B"))
    d.line((x, floor_y, x + w - 1, floor_y), fill=rgba("#64748B"))
    for i in range(-2, 8):
        fx = x + w // 2 + i * 9
        d.line((fx, floor_y + 1, fx + i * 3, y + h - 1), fill=rgba("#334155"))


def _scene_parkour(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 4), fill=rgba("#FDE68A"))
    d.line((x, y + h - 4, x + w - 1, y + h - 4), fill=rgba("#FEF3C7"))
    _cloud(d, x + 3, y + 2, 10)
    # Water floor
    d.rectangle((x, y + h - 3, x + w - 1, y + h - 1), fill=rgba("#38BDF8"))
    for wx in range(x + 1 + (f % 2) * 3, x + w - 2, 6):
        d.point((wx, y + h - 2), fill=rgba("#BAE6FD"))
    # Tallest gold pillar + checkered flag on LEFT (clear of center overlay card)
    cols = [rgba("#FACC15"), rgba("#EC4899"), rgba("#84CC16"), rgba("#0EA5E9")]
    pw = max(5, min(8, (w - 8) // 4))
    base = y + h - 4
    step_gap = max(2, (w - 8 - 4 * pw) // 3)
    tallest_x = x + 4
    for i, col in enumerate(cols):
        px0 = x + 3 + i * (pw + step_gap)
        ph = 4 + (3 - i) * max(3, (h - 10) // 4)
        py0 = base - ph
        d.rectangle((px0 - 1, py0 - 1, px0 + pw, base), fill=rgba("#3F2A1D"))
        d.rectangle((px0, py0, px0 + pw - 1, base - 1), fill=col)
        d.line((px0, py0, px0 + pw - 1, py0), fill=WHITE if i == 0 else rgba("#FEF9C3"))
        d.line((px0 + pw - 1, py0 + 1, px0 + pw - 1, base - 1), fill=rgba("#78350F"))
        if i == 0:
            tallest_x, top_y = px0 + 1, py0
    # Checkered finish flag on tallest pillar
    fx, fy = tallest_x, top_y - 6
    if fy >= y:
        d.line((fx, fy, fx, top_y - 1), fill=WOOD_DARK)
        for ry in range(4):
            for rx in range(6):
                d.point((fx + 1 + rx, fy + ry), fill=INK if (rx + ry) % 2 == 0 else WHITE)


def _scene_store(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    # Hard 3-band sunset (deliberate bands, no smooth gradient)
    third = max(2, h // 3)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#FDE047"))
    d.rectangle((x, y, x + w - 1, y + third * 2), fill=rgba("#F97316"))
    d.rectangle((x, y, x + w - 1, y + third), fill=rgba("#E11D48"))
    # Distant volcano/island silhouettes
    d.polygon([(x, y + h - 4), (x + 10, y + h - 10), (x + 20, y + h - 4)], fill=rgba("#9A3412"))
    d.polygon([(x + w - 22, y + h - 4), (x + w - 11, y + h - 12), (x + w, y + h - 4)], fill=rgba("#9A3412"))
    # Rock pedestal
    base = y + h - 1
    d.rectangle((x, base - 2, x + w - 1, base), fill=rgba("#3B1D2A"))
    cx = x + w // 2
    d.rectangle((cx - 10, base - 4, cx + 10, base - 3), fill=rgba("#57534E"))
    d.line((cx - 10, base - 4, cx + 10, base - 4), fill=rgba("#A8A29E"))
    # Open treasure chest (larger, crisp brass bands)
    cy = base - 5
    d.rectangle((cx - 8, cy - 6, cx + 8, cy), fill=WOOD_OUTLINE)
    d.rectangle((cx - 7, cy - 5, cx + 7, cy - 1), fill=WOOD_MID)
    d.line((cx - 7, cy - 5, cx + 7, cy - 5), fill=WOOD_HI)
    d.line((cx - 7, cy - 1, cx + 7, cy - 1), fill=GOLD_LO)
    d.rectangle((cx - 1, cy - 5, cx + 1, cy - 2), fill=GOLD_MID)
    # Gold pile & crystals bursting out
    d.rectangle((cx - 7, cy - 7, cx + 7, cy - 6), fill=GOLD_MID)
    d.line((cx - 6, cy - 7, cx + 5, cy - 7), fill=GOLD_HI)
    top_lim = y + 1
    p_tip = max(top_lim, cy - 14)
    d.polygon([(cx - 5, cy - 7), (cx - 3, p_tip), (cx - 1, cy - 7)], fill=PINK)
    d.point((cx - 3, p_tip + 1), fill=rgba("#FBCFE8"))
    l_tip = max(top_lim, cy - 12 - (f % 2))
    d.polygon([(cx + 1, cy - 7), (cx + 3, l_tip), (cx + 5, cy - 7)], fill=LILAC)
    d.point((cx - 8 + (f % 4) * 5, max(top_lim, cy - 10)), fill=WHITE)


def _scene_ranks(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#2E1065"))
    cx, base = x + w // 2, y + h - 1
    d.rectangle((x, base - 3, x + w - 1, base), fill=rgba("#6D28D9"))
    d.rectangle((cx - 10, base - 5, cx + 10, base - 4), fill=rgba("#A855F7"))
    # Golden crown
    cy = max(y + 5, base - 12)
    pts = [(cx - 7, cy), (cx - 5, cy + 3), (cx - 2, cy + 1), (cx, cy - 2), (cx + 2, cy + 1), (cx + 5, cy + 3), (cx + 7, cy), (cx + 6, cy + 6), (cx - 6, cy + 6)]
    d.polygon(pts, fill=GOLD_DEEP)
    inner = [(cx - 5, cy + 1), (cx - 4, cy + 4), (cx - 2, cy + 3), (cx, cy), (cx + 2, cy + 3), (cx + 4, cy + 4), (cx + 5, cy + 1), (cx + 4, cy + 5), (cx - 4, cy + 5)]
    d.polygon(inner, fill=GOLD_MID)
    d.line((cx - 4, cy + 5, cx + 4, cy + 5), fill=GOLD_HI)
    d.point((cx, cy + 3), fill=PINK if f % 2 == 0 else ROSE)
    d.point((cx - 4, cy + 3), fill=SKY)
    d.point((cx + 4, cy + 3), fill=MINT)


def _scene_keys(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#0C4A6E"))
    d.rectangle((x, y + h - 4, x + w - 1, y + h - 1), fill=rgba("#083344"))
    # Sunken wooden crate at bottom-left with gold coins
    kx, ky = x + 4, y + h - 5
    d.rectangle((kx, ky - 6, kx + 11, ky), fill=WOOD_OUTLINE)
    d.rectangle((kx + 1, ky - 5, kx + 10, ky - 1), fill=WOOD_MID)
    d.line((kx + 1, ky - 5, kx + 10, ky - 5), fill=WOOD_HI)
    d.line((kx + 1, ky - 3, kx + 10, ky - 3), fill=GOLD_LO)
    d.rectangle((kx + 5, ky - 4, kx + 6, ky - 2), fill=GOLD_MID)
    d.line((kx + 13, ky, kx + 17, ky), fill=GOLD_MID)
    d.point((kx + 14, ky - 1), fill=GOLD_HI)
    # Large floating nautical key on right
    cx, cy = x + w // 2 + 3, y + h // 2
    d.rectangle((cx - 6, cy - 7, cx + 1, cy), fill=GOLD_DEEP)
    d.rectangle((cx - 5, cy - 6, cx, cy - 1), fill=GOLD_MID)
    d.line((cx - 5, cy - 6, cx - 1, cy - 6), fill=GOLD_HI)
    d.rectangle((cx - 4, cy - 5, cx - 1, cy - 2), fill=rgba("#0C4A6E"))
    d.line((cx + 1, cy - 3, cx + 9, cy + 4), fill=GOLD_DEEP)
    d.line((cx + 1, cy - 4, cx + 9, cy + 3), fill=GOLD_MID)
    d.line((cx + 2, cy - 4, cx + 5, cy - 1), fill=GOLD_HI)
    d.line((cx + 5, cy + 1, cx + 5, cy + 4), fill=GOLD_MID)
    d.line((cx + 8, cy + 3, cx + 8, cy + 6), fill=GOLD_MID)
    draw_bubble(d, x + 5, y + 3 + (f % 3), big=False)
    draw_bubble(d, x + w - 6, y + 4 - (f % 2), big=True)


def _scene_spawner(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#1E1B4B"))
    # Dungeon brick floor
    base = y + h - 4
    d.rectangle((x, base, x + w - 1, y + h - 1), fill=rgba("#334155"))
    for bx in range(x + 2, x + w - 2, 6):
        d.point((bx, base + 2), fill=rgba("#475569"))
    cx = x + w // 2
    top = max(y + 1, base - 15)
    d.rectangle((cx - 9, top, cx + 9, base - 1), fill=rgba("#020617"))
    # Two soul flames swirling inside
    fy = top + 7 - (f % 2)
    d.rectangle((cx - 5, fy + 1, cx + 5, base - 2), fill=rgba("#7E22CE"))
    d.rectangle((cx - 4, fy - 1, cx - 1, base - 3), fill=LILAC)
    d.rectangle((cx + 1, fy + (f % 2), cx + 3, base - 3), fill=LILAC_MID)
    d.point((cx - 2, fy - 2), fill=ICE)
    d.point((cx + 2, fy - 1 + (f % 2)), fill=PINK)
    # Stone base & top cap of cage
    d.rectangle((cx - 10, base - 1, cx + 10, base), fill=rgba("#64748B"))
    d.rectangle((cx - 10, top - 1, cx + 10, top), fill=rgba("#475569"))
    # Cage bars
    for bx in range(cx - 8, cx + 9, 4):
        d.line((bx, top, bx, base - 2), fill=rgba("#94A3B8"))
        d.point((bx, top + 1), fill=rgba("#E2E8F0"))
    d.line((cx - 9, top + 6, cx + 9, top + 6), fill=rgba("#64748B"))


def _scene_nether(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    """Flat 3-tone crimson Nether: blackstone spikes, fortress windows & animated lavafall."""
    lava_y = y + h - 5
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#3B0A14"))
    d.rectangle((x, y + h // 2, x + w - 1, lava_y - 1), fill=rgba("#58111D"))
    for sx, sh in ((x + 4, 6), (x + 9, 4), (x + w - 16, 7), (x + w - 11, 5)):
        d.polygon([(sx - 2, y), (sx + 2, y), (sx, y + sh)], fill=rgba("#1C1917"))
        d.point((sx - 1, y + 1), fill=rgba("#44403C"))
    d.rectangle((x, lava_y, x + w - 1, y + h - 1), fill=rgba("#EA580C"))
    d.line((x, lava_y, x + w - 1, lava_y), fill=GOLD_HI)
    d.line((x, lava_y + 2, x + w - 1, lava_y + 2), fill=rgba("#F97316"))
    lx = x + 4 + ((f * 5) % max(6, w - 8))
    d.line((lx, lava_y + 3, min(x + w - 1, lx + 3), lava_y + 3), fill=GOLD_HI)
    # Crimson nylium ledge
    d.rectangle((x, lava_y - 3, x + w // 2 - 3, lava_y - 1), fill=rgba("#450A0A"))
    d.line((x, lava_y - 3, x + w // 2 - 3, lava_y - 3), fill=rgba("#DC2626"))
    d.line((x, lava_y - 2, x + w // 2 - 3, lava_y - 2), fill=rgba("#881337"))
    # Fortress silhouette
    fx0, fx1 = x + w // 2 - 1, x + w - 12
    if fx1 - fx0 >= 10:
        top = y + 7
        d.rectangle((fx0, top + 4, fx1, lava_y - 1), fill=rgba("#1C1917"))
        d.rectangle((fx0 + 2, top, fx0 + 5, top + 4), fill=rgba("#1C1917"))
        d.rectangle((fx1 - 5, top + 1, fx1 - 2, top + 4), fill=rgba("#1C1917"))
        d.line((fx0 + 1, top + 4, fx1 - 1, top + 4), fill=rgba("#57534E"))
        for wy in (top + 7, lava_y - 5):
            for wx in (fx0 + 3, fx1 - 5):
                d.rectangle((wx, wy, wx + 1, wy + 1), fill=rgba("#FB923C") if f % 2 == 0 else GOLD_HI)
    wx = x + w - 6
    d.line((wx - 1, y + 4, wx - 1, lava_y - 1), fill=rgba("#F97316"))
    d.line((wx, y + 4, wx, lava_y - 1), fill=GOLD_HI)
    d.point((wx, y + 5 + ((f * 3) % max(4, lava_y - y - 6))), fill=WHITE)


def _scene_end(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, f: int) -> None:
    """Flat 3-tone End void: end-stone island, obsidian pillars & bobbing end crystals."""
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba("#0B0716"))
    for mx, my in ((x + 5, y + 5), (x + w - 8, y + 9), (x + 12, y + h - 8), (x + w - 15, y + 3)):
        d.point((mx, my), fill=rgba("#6D28D9") if (mx + f) % 2 else rgba("#4C1D95"))
    base = y + h - 4
    pillars = [(x + 9, 14), (x + w - 13, 19)] if w >= 36 else [(x + 7, 13), (x + w - 10, 17)]
    for px0, ph in pillars:
        top = max(y + 2, base - ph)
        d.rectangle((px0 - 2, top, px0 + 2, base - 2), fill=rgba("#09090B"))
        d.line((px0 - 1, top + 1, px0 - 1, base - 3), fill=rgba("#27272A"))
        d.line((px0 + 2, top + 1, px0 + 2, base - 3), fill=rgba("#3F3F46"))
        cy = top - 4 - ((f + px0) % 2)
        d.rectangle((px0 - 1, cy, px0 + 1, cy + 2), fill=LILAC)
        d.point((px0, cy + 1), fill=PINK)
        d.point((px0, cy), fill=WHITE)
        d.line((px0, cy + 3, px0, top - 1), fill=rgba("#7C3AED"))
    d.rectangle((x + 3, base - 2, x + w - 4, base), fill=rgba("#FEF9C3"))
    d.line((x + 3, base - 2, x + w - 4, base - 2), fill=WHITE)
    d.rectangle((x + 6, base + 1, x + w - 7, min(y + h - 1, base + 2)), fill=rgba("#D6D3A1"))
    if base + 3 <= y + h - 1:
        d.rectangle((x + w // 2 - 4, base + 3, x + w // 2 + 4, base + 3), fill=rgba("#A8A29E"))


SCENES = {
    "survival": _scene_survival,
    "island": _scene_island,
    "dungeon": _scene_dungeon,
    "parkour": _scene_parkour,
    "store": _scene_store,
    "ranks": _scene_ranks,
    "keys": _scene_keys,
    "spawner": _scene_spawner,
    "nether": _scene_nether,
    "end": _scene_end,
}


def draw_scene_card(
    img: Image.Image,
    box: tuple[int, int, int, int],
    scene: str,
    label: str,
    label_pos: str = "top",
    rim: str = "sky",
    frame: int = 0,
    raised: bool = False,
) -> None:
    """Draw framed illustrated card with crisp title bar (Jinno Server Selector style)."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    hi, mid, deep = RAMP[rim]
    # Hard 1-2px drop shadow
    shadow_col = INK if raised else PARCH_GRID
    d.rectangle((x0 + 1, y1 + 1, x1 + 2, y1 + (2 if raised else 1)), fill=shadow_col)
    d.rectangle((x1 + 1, y0 + 1, x1 + (2 if raised else 1), y1 + 1), fill=shadow_col)
    # Outer frame
    d.rectangle((x0, y0, x1, y1), fill=INK)
    d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=hi)
    d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=hi)
    d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=deep)
    d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=deep)

    ix0, iy0, ix1, iy1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2
    bar_h = 8
    if label_pos == "top":
        sx0, sy0, sx1, sy1 = ix0, iy0 + bar_h + 1, ix1, iy1
        bx0, by0, bx1, by1 = ix0, iy0, ix1, iy0 + bar_h - 1
        div_y = iy0 + bar_h
    else:
        sx0, sy0, sx1, sy1 = ix0, iy0, ix1, iy1 - bar_h - 1
        bx0, by0, bx1, by1 = ix0, iy1 - bar_h + 1, ix1, iy1
        div_y = iy1 - bar_h
    SCENES[scene](d, sx0, sy0, sx1 - sx0 + 1, sy1 - sy0 + 1, frame)
    d.line((ix0, div_y, ix1, div_y), fill=INK)
    d.rectangle((bx0, by0, bx1, by1), fill=deep)
    d.line((bx0, by0, bx1, by0), fill=mid)
    draw_text_5x5(img, (bx0 + bx1) // 2, by0 + 1, label, fill=WHITE, shadow=INK, center=True)


# ---------------------------------------------------------------------------
# Kraken Crate decorations (curved lilac tentacles, suckers, kelp, coral, bubbles)
# ---------------------------------------------------------------------------


def _raster_tentacle(
    img: Image.Image,
    spine: list[tuple[float, float, float]],
    mirror: bool = False,
    inner_dir: int = 1,
) -> None:
    """Rasterize tapering curved tentacle with flat 4-tone shading + pink suckers."""
    W, H = img.size
    px = img.load()
    mask: dict[tuple[int, int], tuple[float, float]] = {}
    samples: list[tuple[int, int, float]] = []
    for i in range(len(spine) - 1):
        x0, y0, r0 = spine[i]
        x1, y1, r1 = spine[i + 1]
        steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 3))
        for s in range(steps + 1):
            t = s / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            r = r0 + (r1 - r0) * t
            if mirror:
                x = (W - 1) - x
            cx, cy = round(x), round(y)
            ri = int(r)
            samples.append((cx, cy, r))
            for dy in range(-ri - 1, ri + 2):
                for dx in range(-ri - 1, ri + 2):
                    if dx * dx + dy * dy <= r * r + 0.5:
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < W and 0 <= ny < H:
                            # Store signed inner offset for shading
                            mask[(nx, ny)] = (dx * inner_dir, dy)

    # 1px hard dark outline (8-connected so diagonal tips stay closed)
    outline: set[tuple[int, int]] = set()
    for x, y in mask:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in mask:
                    outline.add((nx, ny))
    for x, y in outline:
        px[x, y] = KRAKEN_OUTLINE

    for (x, y), (inner_off, dy) in mask.items():
        outer_missing = ((x - inner_dir, y) not in mask) or ((x, y - 1) not in mask)
        inner_missing = ((x + inner_dir, y) not in mask) or ((x, y + 1) not in mask)
        if outer_missing:
            col = TENT_HI if (x + y) % 3 != 0 else TENT_MID
        elif inner_missing or inner_off > 1.5:
            col = TENT_LO
        elif inner_off < -0.5:
            col = TENT_MID
        else:
            col = TENT_BODY
        px[x, y] = col

    # Suction cups on inner edge
    stride = max(5, len(samples) // 9)
    for idx in range(stride, len(samples) - stride, stride):
        cx, cy, r = samples[idx]
        if r < 2.2:
            continue
        # Walk inward from center until just inside inner boundary
        sx = cx
        for k in range(1, int(r) + 2):
            cand = cx + inner_dir * k
            if (cand + inner_dir, cy) not in mask and (cand, cy) in mask:
                sx = cand
                break
        for dx, dy in ((0, 0), (-inner_dir, 0), (0, 1), (-inner_dir, 1)):
            if (sx + dx, cy + dy) in mask:
                px[sx + dx, cy + dy] = SUCKER_HI if (dx, dy) == (-inner_dir, 0) else SUCKER_MID


def draw_kelp(img: Image.Image, x: int, base_y: int, flip: bool = False) -> None:
    d = ImageDraw.Draw(img)
    W = img.width
    blades = [(0, 16), (5, 22), (10, 13)]
    for bx, bh in blades:
        for i in range(bh):
            sway = 1 if (i // 4) % 2 == 0 else 0
            xx = x + bx + (-sway if flip else sway)
            yy = base_y - i
            if flip:
                xx = (W - 1) - xx
            d.point((xx, yy), fill=KELP_LO)
            d.point((xx + (-1 if flip else 1), yy), fill=KELP_MID)
            if i % 3 == 0:
                d.point((xx + (-1 if flip else 1), yy), fill=KELP_HI)
            if i % 5 == 2:
                tip = xx + (-2 if flip else 2)
                d.point((tip, yy), fill=KELP_MID)
                d.point((tip, yy - 1), fill=KELP_HI)


def draw_tube_coral(img: Image.Image, x: int, base_y: int, flip: bool = False) -> None:
    d = ImageDraw.Draw(img)
    W = img.width
    tubes = [(0, 12, 3), (5, 18, 3), (10, 9, 3)]
    for tx, th, tw in tubes:
        lean = 1 if th > 14 else 0
        for i in range(th):
            xx = x + tx + (lean if i > th // 2 else 0)
            if flip:
                xx = (W - 1) - xx - tw
            yy = base_y - i
            d.rectangle((xx - 1, yy, xx + tw, yy), fill=CORAL_LO)
            d.rectangle((xx, yy, xx + tw - 1, yy), fill=CORAL_MID)
            d.point((xx, yy), fill=CORAL_HI)
        xx = x + tx + lean
        if flip:
            xx = (W - 1) - xx - tw
        yy = base_y - th
        d.rectangle((xx, yy, xx + tw - 1, yy), fill=CORAL_HI)
        d.point((xx + 1, yy), fill=CORAL_LO)
    # Small pink coral bud at base
    bx = x + 14
    if flip:
        bx = (W - 1) - bx
    d.point((bx, base_y), fill=ROSE)
    d.point((bx, base_y - 1), fill=PINK)
    d.point((bx + 1, base_y), fill=ROSE)


def draw_kraken_decor(img: Image.Image, rows: int, frame: int) -> None:
    bottom = 18 * rows + 22  # meets wooden shelf
    W = img.width
    scale_y = bottom / 76.0
    left_spine = [
        (10, bottom + 1, 5.0),
        (6, bottom - 12 * scale_y, 4.8),
        (6, bottom - 26 * scale_y, 4.2),
        (9, bottom - 39 * scale_y, 3.6),
        (15, bottom - 48 * scale_y, 3.0),
        (22, bottom - 51 * scale_y, 2.4),
        (26, bottom - 46 * scale_y, 1.8),
        (24, bottom - 40 * scale_y, 1.2),
    ]
    inner_left = [
        (21, bottom + 1, 3.2),
        (27, bottom - 8 * scale_y, 2.8),
        (26, bottom - 16 * scale_y, 2.2),
        (21, bottom - 19 * scale_y, 1.4),
    ]
    _raster_tentacle(img, left_spine, mirror=False, inner_dir=1)
    _raster_tentacle(img, left_spine, mirror=True, inner_dir=-1)
    _raster_tentacle(img, inner_left, mirror=False, inner_dir=1)
    _raster_tentacle(img, inner_left, mirror=True, inner_dir=-1)

    # Low floor tentacle resting along the bottom lip (Jinno Kraken Crate floor detail).
    d_floor = ImageDraw.Draw(img)
    fy = bottom - 4
    d_floor.rectangle((8, fy - 1, W - 9, bottom - 1), fill=KRAKEN_OUTLINE)
    d_floor.rectangle((9, fy, W - 10, bottom - 2), fill=TENT_BODY)
    d_floor.line((9, fy, W - 10, fy), fill=TENT_HI)
    d_floor.line((9, bottom - 2, W - 10, bottom - 2), fill=TENT_LO)
    for sx in range(15, W - 14, 7):
        d_floor.point((sx, fy + 1), fill=SUCKER_MID)
        d_floor.point((sx + 1, fy + 1), fill=SUCKER_HI)

    draw_kelp(img, 14, bottom - 1, flip=False)
    draw_tube_coral(img, W - 30, bottom - 1, flip=False)
    # Extra blue coral peeking on left & green kelp on right for asymmetry like reference
    draw_tube_coral(img, 18, bottom - 1, flip=False)
    draw_kelp(img, W - 16, bottom - 1, flip=True)

    # Animated rising bubbles (move up 2px per frame, 8px wrap bands)
    d = ImageDraw.Draw(img)
    band_top = 20
    band_h = max(16, bottom - band_top - 8)
    seeds = [(15, 12, False), (27, 34, True), (12, 48, False), (W - 17, 18, False), (W - 28, 40, True), (W - 13, 56, False)]
    for bx, by, big in seeds:
        yy = band_top + ((by + band_h - 2 * frame) % band_h)
        draw_bubble(d, bx, yy, big=big)


def draw_reef_overhang(rows: int, frame: int = 0) -> Image.Image:
    """38 x (32+18*rows) outer-right reef strip pasted at PNG x=176 (container x>=173).

    All 9 chest slot wells end at PNG x=173, so kelp, blue tube corals, rock & rising
    bubbles spilling outside the right frame NEVER touch a single item pixel.
    """
    W, H = 38, 32 + 18 * rows
    img = Image.new("RGBA", (W, H), TRANSPARENT)
    d = ImageDraw.Draw(img)
    base = 18 * rows + 20

    # Sea-rock footing hugging the outside of the right wooden post
    d.polygon([(0, base + 2), (0, base - 4), (6, base - 7), (15, base - 6), (23, base - 2), (27, base + 2)], fill=SLATE_DEEP)
    d.polygon([(2, base), (3, base - 4), (8, base - 6), (15, base - 5), (21, base - 1)], fill=SLATE)
    d.line((4, base - 4, 9, base - 6), fill=SLATE_HI)

    # Blue tube corals (flat 3-tone cel shading + 1px hard outline)
    for tx, th, tw in ((2, 14, 4), (8, 23, 4), (14, 17, 4)):
        lean = 1 if th >= 20 else 0
        x_top = tx + lean
        d.rectangle((tx - 1, base - th + 1, tx + tw, base - 2), fill=INK)
        d.rectangle((tx, base - th + 1, tx + tw - 1, base - 2), fill=CORAL_MID)
        d.line((tx, base - th + 1, tx, base - 2), fill=CORAL_HI)
        d.line((tx + tw - 1, base - th + 1, tx + tw - 1, base - 2), fill=CORAL_LO)
        d.rectangle((x_top - 1, base - th, x_top + tw, base - th + 1), fill=INK)
        d.rectangle((x_top, base - th, x_top + tw - 1, base - th), fill=CORAL_HI)
        d.point((x_top + 1, base - th), fill=CORAL_LO)

    # Tall swaying kelp ribbons (solid 2px core + 1px highlight, 4-phase smooth sway)
    blades = [(19, 34), (24, 46), (29, 40), (33, 27)] if rows > 3 else [(19, 26), (24, 36), (29, 30), (33, 21)]
    for bi, (bx, bh) in enumerate(blades):
        prev_x = bx
        for i in range(bh):
            phase = (i // 7 + frame + bi) % 4
            sway = (0, 1, 1, 0)[phase] if i >= 6 else 0
            xx = bx + sway
            yy = base - 3 - i
            if yy < 10:
                break
            if i > 0 and xx != prev_x:
                d.line((prev_x, yy + 1, xx, yy), fill=KELP_MID)
            d.point((xx - 1, yy), fill=KELP_LO)
            d.point((xx, yy), fill=KELP_MID)
            d.point((xx + 1, yy), fill=KELP_HI)
            if i % 8 == 5:
                side = 1 if (i // 8 + bi) % 2 == 0 else -1
                lx = xx + side * 3
                d.line((xx + side, yy, lx, yy - 2), fill=KELP_LO)
                d.line((xx + side, yy - 1, lx, yy - 2), fill=KELP_MID)
                d.point((lx, yy - 3), fill=KELP_HI)
            prev_x = xx

    # Pink coral bud & tiny orange starfish on rock
    d.point((17, base - 5), fill=ROSE)
    d.point((17, base - 6), fill=PINK)
    d.point((18, base - 5), fill=PINK)
    sx, sy = 6, base - 2
    for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
        d.point((sx + dx, sy + dy), fill=rgba("#FB923C"))
    d.point((sx, sy), fill=GOLD_HI)

    # Rising bubbles right above the kelp canopy (2px per frame)
    band_top = max(14, base - 62)
    band_h = max(12, base - 30 - band_top)
    for bx, seed, big in ((35, 6, False), (31, 22, True), (36, 34, False)):
        yy = band_top + ((seed + band_h - 2 * frame) % band_h)
        if yy < base - 10:
            draw_bubble(d, bx, yy, big=big)
    return img


# ---------------------------------------------------------------------------
# v4.0 Merchant Harbor primitives & bespoke panel decor (original Nautical-Medieval)
# ---------------------------------------------------------------------------


def draw_brass_stud(d: ImageDraw.ImageDraw, x: int, y: int, lit: bool = False) -> None:
    d.point((x, y), fill=BRASS_LO)
    d.point((x + 1, y), fill=BRASS_HI if lit else BRASS_MID)
    d.point((x, y + 1), fill=BRASS_MID)
    d.point((x + 1, y + 1), fill=WHITE if lit else BRASS_LO)


def draw_chart_cell(d: ImageDraw.ImageDraw, cx: int, cy: int, stud: bool = True) -> None:
    """18x18 warm nautical chart tile; brass grid pin sits on outer corner (outside 16x16 item rect)."""
    d.rectangle((cx, cy, cx + 17, cy + 17), fill=CHART_FILL)
    d.line((cx, cy, cx + 17, cy), fill=CHART_GRID)
    d.line((cx, cy, cx, cy + 17), fill=CHART_GRID)
    d.line((cx + 1, cy + 17, cx + 17, cy + 17), fill=CHART_WELL_HI)
    d.line((cx + 17, cy + 1, cx + 17, cy + 17), fill=CHART_WELL_HI)
    if stud:
        d.point((cx, cy), fill=BRASS_LO)


def draw_merchant_well(d: ImageDraw.ImageDraw, cx: int, cy: int, accent: str = "gold") -> None:
    """Carved walnut + accent brass/gem rim + recessed warm 16x16 interior (opaque, high contrast)."""
    hi, mid, deep = RAMP.get(accent, RAMP["gold"])
    d.rectangle((cx, cy, cx + 17, cy + 17), fill=deep)
    d.line((cx, cy, cx + 17, cy), fill=mid)
    d.line((cx, cy, cx, cy + 17), fill=mid)
    d.point((cx, cy), fill=hi)
    d.point((cx + 17, cy + 17), fill=WALNUT_OUTLINE)
    # 16x16 interior (cx+1..cx+16, cy+1..cy+16): flat warm leather-parchment with 1px bevel
    d.rectangle((cx + 1, cy + 1, cx + 16, cy + 16), fill=CHART_WELL)
    d.line((cx + 1, cy + 1, cx + 15, cy + 1), fill=CHART_WELL_LO)
    d.line((cx + 1, cy + 1, cx + 1, cy + 15), fill=CHART_WELL_LO)
    d.line((cx + 2, cy + 16, cx + 16, cy + 16), fill=CHART_WELL_HI)
    d.line((cx + 16, cy + 2, cx + 16, cy + 16), fill=CHART_WELL_HI)


def draw_rope_v(d: ImageDraw.ImageDraw, x: int, y0: int, y1: int) -> None:
    for y in range(y0, y1 + 1):
        ph = (y - y0) % 4
        d.point((x, y), fill=ROPE_HI if ph in (0, 1) else (ROPE_MID if ph == 2 else ROPE_LO))


def draw_pennant(
    img: Image.Image,
    x0: int,
    y0: int,
    w: int,
    h: int,
    colors: tuple[RGBA, RGBA, RGBA],
    frame: int = 0,
    mirror: bool = False,
) -> None:
    """Hanging swallowtail ribbon (strictly in header band y<=22, above every item interior)."""
    hi, mid, lo = colors
    d = ImageDraw.Draw(img)
    flutter = (0, 1, 0, -1)[frame % 4]
    tip_shift = -flutter if mirror else flutter
    pts = [(x0, y0), (x0 + w - 1, y0), (x0 + w - 1, y0 + h - 3), (x0 + w - 3 + tip_shift, y0 + h - 1),
           (x0 + w // 2, y0 + h - 4), (x0 + 2 + tip_shift, y0 + h - 1), (x0, y0 + h - 3)]
    d.polygon(pts, fill=WALNUT_OUTLINE)
    inner = [(x0 + 1, y0 + 1), (x0 + w - 2, y0 + 1), (x0 + w - 2, y0 + h - 4),
             (x0 + w - 3 + tip_shift, y0 + h - 2), (x0 + w // 2, y0 + h - 5),
             (x0 + 2 + tip_shift, y0 + h - 2), (x0 + 1, y0 + h - 4)]
    d.polygon(inner, fill=mid)
    d.line((x0 + 1, y0 + 1, x0 + w - 2, y0 + 1), fill=BRASS_HI)
    d.line((x0 + 1, y0 + 2, x0 + 1, y0 + h - 4), fill=hi)
    d.line((x0 + w - 2, y0 + 2, x0 + w - 2, y0 + h - 4), fill=lo)
    # Tiny brass diamond emblem in ribbon center
    cx, cy = x0 + w // 2, y0 + 4
    for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
        d.point((cx + dx, cy + dy), fill=BRASS_HI if (dx, dy) == (0, -1) else BRASS_MID)


def draw_anchor_crest(img: Image.Image, cx: int, y0: int, frame: int = 0) -> None:
    """Original CipiSMP brass anchor-in-compass crest (NOT the reference crown). y0>=1 keeps row 0 clear."""
    d = ImageDraw.Draw(img)
    rows = [
        "...OOO...",
        "..OhmhO..",
        "OOOOhmOOO",
        "OhhOOOmmO",
        "OhOmmmOmO",
        ".OOmmmOO.",
        "...OOO...",
    ]
    pal = {"O": WALNUT_OUTLINE, "h": BRASS_HI, "m": BRASS_MID, "l": BRASS_LO}
    glints = [(3, 1), (4, 1), (2, 3), (5, 5)]
    gx, gy = glints[frame % 4]
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch == ".":
                continue
            col = WHITE if (rx, ry) == (gx, gy) else pal[ch]
            x, y = cx - 4 + rx, y0 + ry
            if 1 <= y < img.height and 0 <= x < img.width:
                d.point((x, y), fill=col)


def _mini_swords(d: ImageDraw.ImageDraw, cx: int, cy: int, f: int) -> None:
    for sgn in (-1, 1):
        for k in range(-5, 4):
            x, y = cx + sgn * k, cy + k
            d.point((x, y), fill=INK)
            d.point((x + sgn, y - 1), fill=ICE if (k + f) % 4 else WHITE)
        d.line((cx + sgn * 2 - 2, cy + 4, cx + sgn * 2 + 2, cy), fill=BRASS_MID)
        d.point((cx + sgn * 4, cy + 6), fill=WALNUT_MID)
        d.point((cx + sgn * 5, cy + 7), fill=BRASS_LO)


def _mini_wheat(d: ImageDraw.ImageDraw, cx: int, cy: int, f: int) -> None:
    d.line((cx, cy - 6, cx, cy + 6), fill=ROPE_LO)
    for i in range(4):
        yy = cy + 3 - i * 3
        col = BRASS_HI if (i + f) % 3 == 0 else BRASS_MID
        d.point((cx - 1, yy), fill=col); d.point((cx - 2, yy - 1), fill=col)
        d.point((cx + 1, yy), fill=col); d.point((cx + 2, yy - 1), fill=col)
    d.point((cx, cy - 7), fill=BRASS_HI)
    d.line((cx - 2, cy + 4, cx + 2, cy + 4), fill=CRIMSON_MID)


def _mini_rune_star(d: ImageDraw.ImageDraw, cx: int, cy: int, f: int) -> None:
    col = WHITE if f % 2 == 0 else LILAC
    d.line((cx, cy - 5, cx, cy + 5), fill=LILAC_MID)
    d.line((cx - 5, cy, cx + 5, cy), fill=LILAC_MID)
    for k in (-2, -1, 1, 2):
        d.point((cx + k, cy + k), fill=SKY)
        d.point((cx - k, cy + k), fill=SKY)
    d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill=col)


def _postcard(layer: Image.Image, box: tuple[int, int, int, int], kind: str, frame: int) -> None:
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(layer)
    d.rectangle((x0, y0, x1, y1), fill=WALNUT_OUTLINE)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=BRASS_MID)
    ix0, iy0, ix1, iy1 = x0 + 2, y0 + 2, x1 - 2, y1 - 2
    w, h = ix1 - ix0 + 1, iy1 - iy0 + 1
    cx = (ix0 + ix1) // 2
    if kind == "crates":
        SCENES["keys"](d, ix0, iy0, w, h, frame)
    elif kind == "arena":
        d.rectangle((ix0, iy0, ix1, iy1), fill=rgba("#450A0A"))
        d.rectangle((ix0, iy1 - 4, ix1, iy1), fill=rgba("#7F1D1D"))
        for px0 in (ix0 + 3, ix1 - 5):
            d.line((px0, iy0, px0, iy1 - 5), fill=BRASS_LO)
            d.polygon([(px0 + 1, iy0 + 1), (px0 + 7, iy0 + 1), (px0 + 5, iy0 + 6), (px0 + 1, iy0 + 6)], fill=CRIMSON_MID)
            d.line((px0 + 1, iy0 + 1, px0 + 6, iy0 + 1), fill=BRASS_HI)
        _mini_swords(d, cx, iy0 + h // 2 - 2, frame)
    elif kind == "afk":
        d.rectangle((ix0, iy0, ix1, iy1), fill=rgba("#1E1B4B"))
        for sx, sy in ((ix0 + 4, iy0 + 3), (ix1 - 4, iy0 + 5), (cx + 2, iy0 + 2)):
            if (sx + sy + frame) % 3:
                d.point((sx, sy), fill=ICE)
        mx, my = ix0 + 8, iy0 + 6
        d.rectangle((mx - 2, my - 3, mx + 1, my + 2), fill=BRASS_HI)
        d.line((mx + 1, my - 2, mx + 2, my + 1), fill=rgba("#1E1B4B"))
        # Harbor water + glowing lantern post
        d.rectangle((ix0, iy1 - 4, ix1, iy1), fill=rgba("#0C4A6E"))
        for wx in range(ix0 + 1 + (frame % 2) * 3, ix1 - 1, 6):
            d.point((wx, iy1 - 2), fill=SKY)
        lx = ix1 - 7
        d.line((lx, iy1 - 4, lx, iy0 + 4), fill=WALNUT_DARK)
        d.rectangle((lx - 2, iy0 + 4, lx + 2, iy0 + 8), fill=WALNUT_OUTLINE)
        d.rectangle((lx - 1, iy0 + 5, lx + 1, iy0 + 7), fill=BRASS_HI if frame % 2 == 0 else GOLD)
    elif kind == "top":
        d.rectangle((ix0, iy0, ix1, iy1), fill=rgba("#BAE6FD"))
        d.rectangle((ix0, iy0, ix1, iy0 + h // 2), fill=rgba("#7DD3FC"))
        d.rectangle((ix0, iy1 - 3, ix1, iy1), fill=rgba("#0369A1"))
        # Striped lighthouse + animated beacon
        lx = cx - 2
        for ry in range(iy0 + 6, iy1 - 2):
            col = WHITE if (ry - iy0) // 3 % 2 == 0 else CRIMSON_MID
            d.rectangle((lx - 2, ry, lx + 2, ry), fill=col)
        d.rectangle((lx - 3, iy0 + 3, lx + 3, iy0 + 5), fill=WALNUT_OUTLINE)
        d.rectangle((lx - 2, iy0 + 4, lx + 2, iy0 + 4), fill=BRASS_HI)
        beam_dir = 1 if frame in (0, 1) else -1
        bx_end = ix1 if beam_dir > 0 else ix0
        d.line((lx + beam_dir * 4, iy0 + 4, bx_end, iy0 + 2), fill=BRASS_HI)
        d.line((lx + beam_dir * 4, iy0 + 5, bx_end, iy0 + 6), fill=GOLD)
        d.point((ix1 - 3 if beam_dir > 0 else ix0 + 3, iy0 + 3), fill=WHITE)


def _dock_plaque(layer: Image.Image, cx: int, y0: int, text: str, rim: str = "gold") -> None:
    d = ImageDraw.Draw(layer)
    tw = text_5x5_width(text)
    hi, mid, lo = RAMP[rim]
    x0, x1 = cx - tw // 2 - 4, cx + (tw - tw // 2) + 3
    d.rectangle((x0, y0, x1, y0 + 9), fill=WALNUT_OUTLINE)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + 8), fill=WALNUT_MID)
    d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=mid)
    d.line((x0 + 1, y0 + 8, x1 - 1, y0 + 8), fill=lo)
    draw_text_5x5(layer, cx, y0 + 2, text, fill=WHITE, shadow=WALNUT_OUTLINE, center=True)


AURASKILLS_TRACK = (
    9, 18, 27, 36, 37, 38, 29, 20, 11, 12, 13, 22, 31, 40, 41, 42, 33, 24, 15, 16, 17, 26, 35, 44,
)


def _draw_track_connectors(layer: Image.Image, frame: int) -> None:
    """Brass dashed rope + direction chevrons in the 2px gutters between consecutive S-track slots."""
    d = ImageDraw.Draw(layer)
    for i in range(len(AURASKILLS_TRACK) - 1):
        a, b = AURASKILLS_TRACK[i], AURASKILLS_TRACK[i + 1]
        ca, ra = a % 9, a // 9
        cb, rb = b % 9, b // 9
        if ra == rb:
            gx = 28 + 18 * min(ca, cb)  # 2px gutter gx..gx+1 between item interiors
            cy = 23 + 18 * ra
            lit = (i + frame) % 3 == 0
            col = BRASS_HI if lit else BRASS_MID
            d.line((gx, cy + 6, gx + 1, cy + 6), fill=BRASS_DEEP)
            d.line((gx, cy + 9, gx + 1, cy + 9), fill=col)
            d.line((gx, cy + 12, gx + 1, cy + 12), fill=BRASS_DEEP)
            if cb > ca:
                d.point((gx + 1, cy + 8), fill=col); d.point((gx + 1, cy + 10), fill=col)
            else:
                d.point((gx, cy + 8), fill=col); d.point((gx, cy + 10), fill=col)
        elif ca == cb:
            gy = 40 + 18 * min(ra, rb)  # 2px horizontal gutter gy..gy+1
            cx = 11 + 18 * ca
            col = BRASS_HI if (i + frame) % 3 == 0 else BRASS_MID
            d.line((cx + 6, gy, cx + 6, gy + 1), fill=BRASS_DEEP)
            d.line((cx + 9, gy, cx + 9, gy + 1), fill=col)
            d.line((cx + 12, gy, cx + 12, gy + 1), fill=BRASS_DEEP)
            if rb > ra:
                d.point((cx + 8, gy + 1), fill=col); d.point((cx + 10, gy + 1), fill=col)
            else:
                d.point((cx + 8, gy), fill=col); d.point((cx + 10, gy), fill=col)


def _captain_compass_rose(d: ImageDraw.ImageDraw, cx: int, cy: int, frame: int) -> None:
    """Muted 13x13 cartographer's rose: top-left light, mirror-symmetric silhouette,
    single 4-phase tip glint (N -> E -> S -> W). Restrained ink, never neon."""
    ink = rgba("#9A7B49")
    lit = rgba("#E2CC98")
    shade = rgba("#B6955E")
    ring = rgba("#CBB07B")
    # Vertical & horizontal needles (light on top/left edge, shade on bottom/right edge)
    for i in range(1, 6):
        d.point((cx, cy - i), fill=shade)
        if i <= 3:
            d.point((cx - 1, cy - i), fill=lit)
        d.point((cx, cy + i), fill=ink)
        if i <= 3:
            d.point((cx - 1, cy + i), fill=shade)
        d.point((cx + i, cy), fill=ink)
        if i <= 3:
            d.point((cx + i, cy - 1), fill=shade)
        d.point((cx - i, cy), fill=shade)
        if i <= 3:
            d.point((cx - i, cy - 1), fill=lit)
    # Cardinal tips + short intercardinal points + faint outer ticks
    tips = ((cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy))
    for i, (tx, ty) in enumerate(tips):
        d.point((tx, ty), fill=BRASS_HI if i == (frame % 4) else ink)
    for sx in (-1, 1):
        for sy in (-1, 1):
            d.point((cx + 2 * sx, cy + 2 * sy), fill=lit if (sx < 0 or sy < 0) else shade)
            d.point((cx + 3 * sx, cy + 3 * sy), fill=ring)
    for rx, ry in ((0, -5), (5, 0), (0, 5), (-5, 0)):
        d.point((cx + rx + (1 if rx < 0 else -1 if rx > 0 else 0), cy + ry + (1 if ry < 0 else -1 if ry > 0 else 0)), fill=ring)
    # Brass pivot diamond
    d.point((cx, cy - 1), fill=BRASS_MID)
    d.point((cx - 1, cy), fill=BRASS_LO)
    d.point((cx, cy), fill=BRASS_HI)
    d.point((cx + 1, cy), fill=BRASS_LO)
    d.point((cx, cy + 1), fill=BRASS_DEEP)


_ANCHOR_MEDALLION_GRID = (
    "....ooo....",
    "...o.h.o...",
    "...o.m.o...",
    "....omo....",
    ".oooomoooo.",
    "...o.m.o...",
    "...o.m.o...",
    "..o..m..o..",
    ".o...m...o.",
    "o....m....o",
    "...........",
)


def _captain_anchor_medallion(d: ImageDraw.ImageDraw, cx: int, cy: int, frame: int) -> None:
    """Hand-placed 11x11 brass anchor set flush into the bottom walnut dock rail (cols 3..5)."""
    pal = {"o": WALNUT_OUTLINE, "h": BRASS_HI, "m": BRASS_MID, "d": BRASS_LO}
    glints = ((4, 1), (1, 6), (5, 8), (8, 6))
    gx, gy = glints[frame % 4]
    for ry, row in enumerate(_ANCHOR_MEDALLION_GRID):
        for rx, ch in enumerate(row):
            if ch == ".":
                continue
            col = BRASS_HI if (rx, ry) == (gx, gy) and ch != "o" else pal[ch]
            d.point((cx - 5 + rx, cy - 5 + ry), fill=col)


def draw_panel_decor(
    img: Image.Image,
    decor: str,
    rows: int,
    frame: int,
    occupied: set[tuple[int, int]],
) -> None:
    """Paint scene art ONLY outside occupied framed wells (hard mask guarantees zero button overlap)."""
    if not decor:
        return
    W, H = img.size
    bot = 18 * rows + 22
    layer = Image.new("RGBA", (W, H), TRANSPARENT)
    d = ImageDraw.Draw(layer)
    # Opaque full-body base guarantees EVERY 16x16 slot interior (even unframed ones) stays alpha=255.
    d.rectangle((10, 14, W - 11, bot - 1), fill=WALNUT_DARK)

    if decor == "captain_hub":
        # Continuous aged chart across rows 0..4 (no quilted empty-slot checkerboard).
        chart_bot = 23 + 18 * (rows - 1) - 2  # y=111 for 6 rows, just above dock rail
        paper = rgba("#EBDCB5")
        grid_ink = rgba("#DFCC9B")
        coast_ink = rgba("#C4A874")
        d.rectangle((11, 15, W - 12, chart_bot), fill=paper)
        d.line((11, 15, W - 12, 15), fill=CHART_WELL_LO)
        d.line((11, chart_bot, W - 12, chart_bot), fill=CHART_WELL_LO)
        # Faint graticule (broken dotted meridians/parallels; masked away from buttons)
        for gx in (55, 91, 127):
            for gy in range(18, chart_bot - 2, 4):
                d.point((gx, gy), fill=grid_ink)
        for gy in (58, 76, 94):
            for gx in range(14, W - 14, 4):
                d.point((gx, gy), fill=grid_ink)
        # Hand-placed mirrored coastline contours in the quiet outer margins (cols 0 & 8)
        coast_left = [
            (13, 45), (16, 45), (16, 48), (19, 48), (19, 52), (16, 52), (16, 56), (14, 56),
            (14, 62), (18, 62), (18, 65), (21, 65), (21, 69), (17, 69), (17, 73), (13, 73),
            (13, 80), (16, 80), (16, 84), (20, 84), (20, 88), (17, 88), (17, 93), (14, 93),
        ]
        for (x0, y0), (x1, y1) in zip(coast_left, coast_left[1:]):
            d.line((x0, y0, x1, y1), fill=coast_ink)
            mx0, mx1 = W - 1 - x0, W - 1 - x1
            d.line((mx0, y0, mx1, y1), fill=coast_ink)
        # Depth soundings (tiny 3-dot clusters, mirrored, very low contrast)
        for dx, dy in ((23, 47), (15, 68), (24, 78), (23, 101)):
            d.point((dx, dy), fill=coast_ink)
            d.point((W - 1 - dx, dy + 3), fill=coast_ink)
        # Top cartographic band: double scale rules + mirrored ticks + central compass rose
        for y_rule in (20, 37):
            d.line((16, y_rule, 79, y_rule), fill=coast_ink)
            d.line((W - 17, y_rule, W - 80, y_rule), fill=coast_ink)
        for tx in range(18, 79, 6):
            th = 2 if (tx - 18) % 12 == 0 else 1
            d.line((tx, 21, tx, 21 + th), fill=coast_ink)
            d.line((tx, 36 - th, tx, 36), fill=coast_ink)
            mtx = W - 1 - tx
            d.line((mtx, 21, mtx, 21 + th), fill=coast_ink)
            d.line((mtx, 36 - th, mtx, 36), fill=coast_ink)
        _captain_compass_rose(d, W // 2, 29, frame)
        # Dashed rhumb lines fanning from rose to the four primary stations (subtle, 1px/3 steps)
        for tx, ty in ((38, 50), (74, 50), (110, 50), (146, 50)):
            sx, sy = W // 2, 36
            steps = max(abs(tx - sx), abs(ty - sy))
            for s in range(2, steps - 3, 3):
                px0 = round(sx + (tx - sx) * s / steps)
                py0 = round(sy + (ty - sy) * s / steps)
                d.point((px0, py0), fill=coast_ink)
        # Bottom dock rail (rows-1): center brass anchor medallion + mirrored rope runs
        rail_y = 23 + 18 * (rows - 1) - 1
        d.rectangle((11, rail_y, W - 12, bot - 2), fill=WALNUT_MID)
        d.line((11, rail_y, W - 12, rail_y), fill=BRASS_LO)
        d.line((11, rail_y + 1, W - 12, rail_y + 1), fill=WALNUT_HI)
        d.line((11, bot - 3, W - 12, bot - 3), fill=WALNUT_DEEP)
        mid_y = (rail_y + bot - 2) // 2
        for rx in range(34, 75):
            ph = (rx - 34) % 4
            col = ROPE_HI if ph == (frame % 4) else (ROPE_MID if ph in (0, 1) else ROPE_LO)
            d.point((rx, mid_y), fill=col)
            d.point((W - 1 - rx, mid_y), fill=col)
            d.point((rx, mid_y + 1), fill=ROPE_LO)
            d.point((W - 1 - rx, mid_y + 1), fill=ROPE_LO)
        d.rectangle((W // 2 - 7, mid_y - 6, W // 2 + 7, mid_y + 6), fill=WALNUT_DEEP)
        d.line((W // 2 - 7, mid_y - 6, W // 2 + 7, mid_y - 6), fill=BRASS_DEEP)
        _captain_anchor_medallion(d, W // 2, mid_y, frame)

    elif decor == "warps":
        d.rectangle((11, 15, W - 12, bot - 2), fill=CHART_FILL)
        # 4 destination postcards flanking center header (4,0) at x=83..100
        for box, kind in (
            ((12, 16, 46, 40), "crates"),
            ((48, 16, 82, 40), "arena"),
            ((102, 16, 136, 40), "afk"),
            ((138, 16, 170, 40), "top"),
        ):
            _postcard(layer, box, kind, frame)
        # Row-2 dock strip + exact slot destination plaques (clear of back well col 4: x=83..100)
        for x0, x1 in ((12, 81), (101, 170)):
            d.rectangle((x0, 60, x1, 73), fill=WALNUT_MID)
            d.line((x0, 60, x1, 60), fill=WALNUT_HI)
            d.line((x0, 73, x1, 73), fill=WALNUT_DEEP)
        _dock_plaque(layer, 33, 61, "CRATES", "gold")
        _dock_plaque(layer, 68, 61, "PVP", "rose")
        _dock_plaque(layer, 115, 61, "AFK", "sky")
        _dock_plaque(layer, 148, 61, "TOP", "lilac")
        # Animated water ticks along bottom chart lip
        for wx in range(14 + (frame % 2) * 4, W - 16, 9):
            d.point((wx, bot - 3), fill=SKY)

    elif decor == "rtp":
        d.rectangle((10, 14, W - 11, bot - 1), fill=WALNUT_DEEP)
        # Nether zone (cols 0..3), Overworld shoulders, End zone (cols 5..8)
        d.rectangle((11, 15, 81, bot - 2), fill=rgba("#450A0A"))
        d.rectangle((101, 15, W - 12, bot - 2), fill=rgba("#0B0716"))
        d.rectangle((82, 15, 100, bot - 2), fill=rgba("#14532D"))
        # Overworld forest + waterfall shoulders beside header (4,0) at x=83..100
        for sx0 in (65, 101):
            d.rectangle((sx0, 15, sx0 + 17, 40), fill=rgba("#38BDF8"))
            d.rectangle((sx0, 34, sx0 + 17, 40), fill=rgba("#16A34A"))
            tx = sx0 + (5 if sx0 < 90 else 11)
            d.rectangle((tx - 3, 21, tx + 3, 31), fill=rgba("#166534"))
            d.rectangle((tx - 2, 20, tx + 2, 27), fill=rgba("#4ADE80"))
            d.line((tx, 31, tx, 40), fill=WOOD_MID)
            wx = sx0 + (13 if sx0 < 90 else 3)
            d.line((wx, 28, wx, 40), fill=ICE)
            d.point((wx, 29 + (frame * 2) % 10), fill=WHITE)
        # Basalt spikes & animated lava pool (left margin col 0)
        for bx, bh in ((14, 10), (20, 15), (25, 8)):
            d.rectangle((bx, bot - 8 - bh, bx + 3, bot - 8), fill=rgba("#1C1917"))
            d.line((bx, bot - 8 - bh, bx, bot - 9), fill=rgba("#57534E"))
        d.rectangle((11, bot - 7, 81, bot - 2), fill=rgba("#EA580C"))
        d.line((11, bot - 7, 81, bot - 7), fill=BRASS_HI)
        lx = 13 + (frame * 7) % 60
        d.line((lx, bot - 5, lx + 4, bot - 5), fill=GOLD_HI)
        # Obsidian pillar & void stars (right margin col 8)
        d.rectangle((157, 22, 168, bot - 2), fill=rgba("#09090B"))
        d.line((157, 22, 157, bot - 2), fill=rgba("#3F3F46"))
        cy_c = 18 + (frame % 2)
        d.rectangle((161, cy_c, 164, cy_c + 2), fill=LILAC)
        d.point((162, cy_c + 1), fill=PINK)
        for sx, sy in ((106, 27), (151, 33), (106, 50), (151, 66), (142, 21)):
            if (sx + frame) % 2:
                d.point((sx, sy), fill=LILAC_MID)
        # Portal arch trims in the 2px gutters around the 3 realm buttons (cols 2, 4, 6)
        for col, rim in ((2, CRIMSON_MID), (4, TEAL_HI), (6, LILAC)):
            gx_l, gx_r = 28 + 18 * (col - 1), 28 + 18 * col
            d.line((gx_l, 42, gx_l + 1, 56), fill=rim)
            d.line((gx_r, 42, gx_r + 1, 56), fill=rim)
        # Realm plaques flanking center back button (4,2) at x=83..100
        _dock_plaque(layer, 55, 61, "NETHER", "rose")
        _dock_plaque(layer, 128, 61, "THE END", "lilac")

    elif decor == "skills":
        # 3 skill-family bands (Combat crimson, Gathering teal, Mystic lilac) + side emblems
        bands = (
            (1, CRIMSON_LO, CRIMSON_MID, _mini_swords),
            (2, TEAL_LO, TEAL_MID, _mini_wheat),
            (3, rgba("#3B0764"), rgba("#6D28D9"), _mini_rune_star),
        )
        for r, bg, rail, painter in bands:
            cy = 23 + 18 * r
            d.rectangle((11, cy, W - 12, cy + 17), fill=bg)
            d.line((11, cy, W - 12, cy), fill=rail)
            d.line((11, cy + 17, W - 12, cy + 17), fill=WALNUT_OUTLINE)
            # Single left-margin emblem; right bay is reserved cleanly for the family name tag.
            if painter is _mini_swords:
                painter(d, 20, cy + 6, frame)
            else:
                painter(d, 20, cy + 8, frame)
        # Row 0 center frieze (between your_skills col 0 & stats col 8) + right-end family tags
        d.rectangle((29, 23, 154, 40), fill=WALNUT_DEEP)
        d.line((29, 23, 154, 23), fill=WALNUT_HI)
        draw_text_5x5(layer, W // 2, 29, "15 SKILL PELAUT", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        draw_text_5x5(layer, 146, 23 + 18 * 1 + 6, "TEMPUR", fill=ICE, shadow=CRIMSON_LO, center=True)
        draw_text_5x5(layer, 155, 23 + 18 * 2 + 6, "PANEN", fill=ICE, shadow=TEAL_LO, center=True)
        draw_text_5x5(layer, 155, 23 + 18 * 3 + 6, "MISTIK", fill=ICE, shadow=rgba("#3B0764"), center=True)
        # Bottom frieze (row 4): carved walnut + brass wave; keep clear of wells (0,4) x<=28 & (8,4) x>=155
        cy4 = 23 + 18 * 4
        d.rectangle((11, cy4, W - 12, cy4 + 17), fill=WALNUT_MID)
        d.line((11, cy4, W - 12, cy4), fill=WALNUT_HI)
        _dock_plaque(layer, 61, cy4 + 4, "POWER", "gold")
        _dock_plaque(layer, 121, cy4 + 4, "NAIK LEVEL", "mint")
        for wx in range(31 + (frame % 2) * 3, 153, 8):
            d.point((wx, cy4 + 16), fill=BRASS_MID)

    elif decor == "stats_aura":
        d.rectangle((11, 15, W - 12, bot - 2), fill=CHART_FILL)
        # Row 0 header frieze & triad names; row 3 right side caption (clear of back well col 0)
        d.rectangle((29, 24, W - 30, 39), fill=WALNUT_DARK)
        d.line((29, 24, W - 30, 24), fill=WALNUT_HI)
        draw_text_5x5(layer, W // 2, 28, "ATRIBUT PELAUT", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        cy3 = 23 + 18 * 3
        d.rectangle((29, cy3, W - 12, cy3 + 17), fill=WALNUT_MID)
        d.line((29, cy3, W - 12, cy3), fill=WALNUT_HI)
        draw_text_5x5(layer, 100, cy3 + 6, "FISIK - JIWA - TEMPUR", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        # Triad brackets in gutters around left/right upper stats & lower middle stats
        for r, c0, c1, col in ((1, 1, 3, CRIMSON_MID), (1, 5, 7, TEAL_MID), (2, 3, 5, BRASS_MID)):
            y_top = 23 + 18 * r
            y_bot = 40 + 18 * r
            x_l, x_r = 11 + 18 * c0, 28 + 18 * c1
            d.line((x_l, y_top, x_r, y_top), fill=col)
            d.line((x_l, y_bot, x_r, y_bot), fill=col)
            for gx in range(x_l + 3, x_r - 2, 6):
                if (gx + frame) % 2:
                    d.point((gx, (y_top + y_bot) // 2 + 9), fill=BRASS_LO)

    elif decor == "progression":
        track_set = set(AURASKILLS_TRACK)
        d.rectangle((10, 14, W - 11, bot - 1), fill=WALNUT_DEEP)
        for r in range(1, 5):
            for c in range(9):
                cx, cy = 11 + 18 * c, 23 + 18 * r
                if r * 9 + c in track_set:
                    # Light chart tile keeps lime/yellow/red level panes crisp & readable
                    draw_chart_cell(d, cx, cy, stud=True)
                    d.point((cx + 17, cy + 17), fill=BRASS_MID if (c + r + frame) % 4 == 0 else CHART_GRID)
                else:
                    # Recessed dark-walnut alcove makes the S-snake path pop visually
                    d.rectangle((cx, cy, cx + 17, cy + 17), fill=WALNUT_DEEP)
                    d.line((cx + 1, cy + 1, cx + 16, cy + 1), fill=WALNUT_OUTLINE)
                    d.line((cx + 1, cy + 16, cx + 16, cy + 16), fill=WALNUT_DARK)
        _draw_track_connectors(layer, frame)
        # Row 0 right bay (cols 5..8) & bottom rail center bay (cols 2..6) captions
        draw_text_5x5(layer, 145, 29, "24 / HAL", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        draw_text_5x5(layer, 91, 23 + 18 * 5 + 6, "IKUTI TALI EMAS", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)

    elif decor == "abilities":
        d.rectangle((11, 15, W - 12, bot - 2), fill=rgba("#1E1B4B"))
        draw_text_5x5(layer, W // 2, 29, "PASIF & MANA AKTIF", fill=LILAC, shadow=WALNUT_OUTLINE, center=True)
        draw_text_5x5(layer, 105, 23 + 18 * 3 + 6, "NAIK LEVEL UNTUK BUKA", fill=ICE, shadow=rgba("#1E1B4B"), center=True)
        # Arcane channel down center gutter from passive abilities (row 1) to mana ability (4,2)
        for c in range(2, 7):
            gy = 40 + 18 * 1
            cx = 11 + 18 * c
            d.point((cx + 9, gy), fill=SKY if (c + frame) % 2 else LILAC)
            d.point((cx + 9, gy + 1), fill=LILAC_MID)
        for r in (1, 2):
            cy = 23 + 18 * r
            _mini_rune_star(d, 38, cy + 9, (frame + r) % 4)
            _mini_rune_star(d, W - 39, cy + 9, (frame + r + 2) % 4)

    elif decor == "sources":
        d.rectangle((11, 15, W - 12, bot - 1), fill=CHART_FILL)
        # Left margin col 0 rows 1..4: carved walnut rope rail (source grid starts at col 1)
        d.rectangle((11, 41, 28, 22 + 18 * 5), fill=WALNUT_DARK)
        d.line((28, 41, 28, 22 + 18 * 5), fill=WALNUT_HI)
        draw_rope_v(d, 19, 43, 20 + 18 * 5)
        # Row 0: illustrated rolled sea-chart banner (no items in row 0 of sources.yml)
        d.rectangle((11, 15, W - 12, 40), fill=WALNUT_DEEP)
        d.rectangle((13, 22, W - 14, 39), fill=rgba("#0C4A6E"))
        d.line((13, 22, W - 14, 22), fill=SKY)
        for wx in range(15 + (frame % 2) * 4, W - 16, 10):
            d.line((wx, 36, wx + 4, 36), fill=SKY)
        draw_text_5x5(layer, W // 2, 27, "DAFTAR SUMBER XP", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        for r in range(1, 5):
            for c in range(1, 9):
                draw_chart_cell(d, 11 + 18 * c, 23 + 18 * r, stud=(c == 1))

    elif decor == "stat_info":
        d.rectangle((11, 15, W - 12, bot - 1), fill=CHART_FILL)
        # Border (row 0, col 0, row 5) becomes warm carved walnut instead of black glass
        d.rectangle((11, 15, 28 + 18 * 6, 40), fill=WALNUT_DARK)
        d.line((11, 40, 28 + 18 * 6, 40), fill=WALNUT_HI)
        draw_text_5x5(layer, 82, 27, "MODIFIER & TRAIT", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
        d.rectangle((11, 41, 28, bot - 1), fill=WALNUT_DARK)
        d.line((28, 41, 28, bot - 1), fill=WALNUT_HI)
        draw_rope_v(d, 19, 43, bot - 4)
        d.rectangle((29, 23 + 18 * 5, 28 + 18 * 6, bot - 1), fill=WALNUT_MID)
        d.line((29, 23 + 18 * 5, 28 + 18 * 6, 23 + 18 * 5), fill=WALNUT_HI)
        for r in range(1, 5):
            for c in range(1, 7):
                draw_chart_cell(d, 11 + 18 * c, 23 + 18 * r, stud=(c == 1))
        # Column 7 carved walnut divider with brass rivets + trait chain gutter at x=154..155
        d.rectangle((11 + 18 * 7, 15, 28 + 18 * 7, bot - 2), fill=WALNUT_MID)
        d.line((11 + 18 * 7, 15, 11 + 18 * 7, bot - 2), fill=WALNUT_HI)
        d.line((28 + 18 * 7, 15, 28 + 18 * 7, bot - 2), fill=WALNUT_DEEP)
        for ry in range(20, bot - 4, 12):
            draw_brass_stud(d, 145, ry, lit=((ry // 12 + frame) % 4 == 0))
        for r in range(5):
            gy = 40 + 18 * r
            d.line((154, gy, 155, gy + 1), fill=BRASS_MID if (r + frame) % 2 else BRASS_HI)

    elif decor == "confirm":
        d.rectangle((11, 15, W - 12, bot - 1), fill=CHART_FILL)
        # Left crimson '-' zone & right teal '+' zone around center item pedestal (col 4)
        d.rectangle((11, 41, 63, 58), fill=rgba("#FBE4E6"))
        d.rectangle((119, 41, W - 12, 58), fill=rgba("#DDF6EE"))
        for c in (1, 2, 3):
            d.point((11 + 18 * c - 1, 49), fill=CRIMSON_MID)
        for c in (5, 6, 7):
            d.point((28 + 18 * c + 1, 49), fill=TEAL_MID)
        # Center balance beam below selected item (4,1) at row 2 col 0..2 & col 6..8 clear of nav (3..5,2)
        d.line((13, 68, 62, 68), fill=BRASS_LO)
        d.line((120, 68, W - 14, 68), fill=BRASS_LO)
        draw_text_5x5(layer, 37, 62, "KURANG", fill=CRIMSON_LO, shadow=None, center=True)
        draw_text_5x5(layer, 145, 62, "TAMBAH", fill=TEAL_LO, shadow=None, center=True)
        # Top row harbor balance motif flanking center stacks/sell-all well (4,0)
        d.line((43, 29, 73, 29), fill=BRASS_LO)
        d.line((43, 28, 73, 28), fill=BRASS_MID)
        for px0 in (46, 67):
            d.line((px0, 29, px0 - 3, 35), fill=BRASS_LO)
            d.line((px0, 29, px0 + 3, 35), fill=BRASS_LO)
            d.line((px0 - 4, 36, px0 + 4, 36), fill=BRASS_MID)
        d.line((109, 29, 139, 29), fill=BRASS_LO)
        d.line((109, 28, 139, 28), fill=BRASS_MID)
        for px0 in (112, 133):
            d.line((px0, 29, px0 - 3, 35), fill=BRASS_LO)
            d.line((px0, 29, px0 + 3, 35), fill=BRASS_LO)
            d.line((px0 - 4, 36, px0 + 4, 36), fill=BRASS_MID)

    elif decor == "shop_home":
        d.rectangle((11, 15, W - 12, bot - 1), fill=CHART_FILL)
        # Row 0 harbor bunting between pilasters; center plaque stays clear of header wells if any
        for i, px0 in enumerate(range(16, W - 20, 14)):
            col = CRIMSON_MID if i % 2 == 0 else TEAL_MID
            d.polygon([(px0, 15), (px0 + 6, 15), (px0 + 3 + (frame % 2), 20)], fill=col)
        d.line((13, 15, W - 14, 15), fill=BRASS_LO)

    # Hard protection mask: NEVER paint over any occupied framed well or its 16x16 item interior.
    if occupied:
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        for c, r in occupied:
            cx, cy = 11 + 18 * c, 23 + 18 * r
            md.rectangle((cx, cy, cx + 17, cy + 17), fill=255)
        layer.paste(TRANSPARENT, (0, 0), mask)
    img.alpha_composite(layer)
