"""Hand-placed pixel-art scene thumbnails & Kraken decorations (Jinno Studio style).

Every shape uses flat 3-tone ramps + hard 1px outlines. No gradients, no noise,
no semi-transparent glows. Scenes render directly into the GUI background glyph.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from .font_5x5 import FONT_5X5
from .gui_palette import (
    AQUA_OUTLINE,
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
