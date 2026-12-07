"""Flat-shaded pixel-art palette & primitives for CipiSMP GUI (Jinno/Ginko studio style).

Strict rules (anti 'AI-slop'):
  - Hard 1px dark outlines around silhouettes.
  - Flat 3-4 tone color ramps with deliberate pixel clusters (NO per-pixel gradients).
  - Alpha is strictly 0 or 255 (NO fuzzy glows / semi-transparent sparkles).
"""
from __future__ import annotations

from typing import Iterable

from PIL import Image, ImageDraw

RGBA = tuple[int, int, int, int]
TRANSPARENT: RGBA = (0, 0, 0, 0)


def rgba(hex_color: str, alpha: int = 255) -> RGBA:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


# Universal pixel-art outlines
INK = rgba("#140F1C")
WOOD_OUTLINE = rgba("#2A140C")
KRAKEN_OUTLINE = rgba("#1A0B2E")
AQUA_OUTLINE = rgba("#083344")

# Warm ship wood (posts, shelf, sign)
WOOD_HI = rgba("#CE8E58")
WOOD_MID = rgba("#9A5A32")
WOOD_DARK = rgba("#6E3A1E")
WOOD_DEEP = rgba("#472312")
SIGN_FILL = rgba("#8C4A28")
SIGN_HI = rgba("#C47B4A")
SIGN_LO = rgba("#4E2614")

# Cream parchment scroll
PARCH_HI = rgba("#FFF8E2")
PARCH_MID = rgba("#F3E3B8")
PARCH_SHADE = rgba("#DCC48D")
PARCH_GRAIN = rgba("#E7D29E")
PARCH_SLOT = rgba("#F2E2B4")
PARCH_GRID = rgba("#C6A76D")
ROLL_HI = rgba("#FFFBE8")
ROLL_MID = rgba("#F3E3B8")
ROLL_LO = rgba("#CFB37B")
ROLL_OUTLINE = rgba("#3A2814")

# Gold finials & accents
GOLD_HI = rgba("#FFF59D")
GOLD = rgba("#FDE047")
GOLD_MID = rgba("#FACC15")
GOLD_LO = rgba("#D97706")
GOLD_DEEP = rgba("#92400E")

# Cyan water-glass player inventory & hotbar
AQUA_HI = rgba("#A5F3FC")
AQUA_LINE = rgba("#38E8FF")
AQUA_TRAY = rgba("#22D3EE")
AQUA_FILL = rgba("#2496D2")
AQUA_CAUSTIC = rgba("#36ADE6")
AQUA_BEVEL = rgba("#67E8F9")
AQUA_LO = rgba("#1273B8")
AQUA_DEEP = rgba("#0B4F82")

# Kraken / deep-sea panel (Nautical lilac-purple)
KRAKEN_BG = rgba("#1B1726")
KRAKEN_BG_HI = rgba("#241E33")
KRAKEN_SLOT = rgba("#15111F")
METAL_HI = rgba("#C4B5FD")
METAL_MID = rgba("#8B6BC7")
METAL_LO = rgba("#4C3678")
TENT_HI = rgba("#E9D5FF")
TENT_MID = rgba("#C084FC")
TENT_BODY = rgba("#8B5CF6")
TENT_LO = rgba("#5B21B6")
SUCKER_HI = rgba("#FBCFE8")
SUCKER_MID = rgba("#F472B6")
KELP_HI = rgba("#BEF264")
KELP_MID = rgba("#65A30D")
KELP_LO = rgba("#365314")
CORAL_HI = rgba("#7DD3FC")
CORAL_MID = rgba("#0284C7")
CORAL_LO = rgba("#0C4A6E")
BUBBLE_HI = rgba("#E0F2FE")
BUBBLE_MID = rgba("#7DD3FC")

# Nautical CipiSMP accents (flat hi / mid / deep / outline)
ICE = rgba("#F8FAFC")
WHITE = rgba("#FFFFFF")
SKY = rgba("#7DD3FC")
SKY_MID = rgba("#38BDF8")
SKY_DEEP = rgba("#0369A1")
LILAC = rgba("#C084FC")
LILAC_MID = rgba("#A855F7")
LILAC_DEEP = rgba("#6D28D9")
PINK = rgba("#F472B6")
PINK_MID = rgba("#EC4899")
PINK_DEEP = rgba("#9D174D")
MINT = rgba("#5EEAD4")
MINT_MID = rgba("#14B8A6")
MINT_DEEP = rgba("#0F766E")
ROSE = rgba("#FB7185")
ROSE_MID = rgba("#E11D48")
ROSE_DEEP = rgba("#881337")
SLATE_HI = rgba("#CBD5E1")
SLATE = rgba("#64748B")
SLATE_DEEP = rgba("#334155")

# Merchant Harbor (v4.0 Nautical-Medieval: mahogany arch, brass studs, rope trim, carved wells)
WALNUT_OUTLINE = rgba("#21100A")
WALNUT_HI = rgba("#B97243")
WALNUT_MID = rgba("#7C3F22")
WALNUT_DARK = rgba("#4A2413")
WALNUT_DEEP = rgba("#32180E")
BRASS_HI = rgba("#FEF08A")
BRASS_MID = rgba("#EAB308")
BRASS_LO = rgba("#A16207")
BRASS_DEEP = rgba("#713F12")
ROPE_HI = rgba("#FDE68A")
ROPE_MID = rgba("#D4A359")
ROPE_LO = rgba("#92400E")
CHART_FILL = rgba("#F2E3BA")
CHART_GRID = rgba("#D9C28C")
CHART_WELL = rgba("#EAD7A8")
CHART_WELL_HI = rgba("#FAF0D2")
CHART_WELL_LO = rgba("#C9AD74")
CRIMSON_HI = rgba("#FB7185")
CRIMSON_MID = rgba("#E11D48")
CRIMSON_LO = rgba("#881337")
TEAL_HI = rgba("#5EEAD4")
TEAL_MID = rgba("#0D9488")
TEAL_LO = rgba("#134E4A")

# Compatibility aliases used by generate_gui.py / older snippets
OUTLINE = INK
HULL_DARK = KRAKEN_BG
HULL = KRAKEN_BG_HI
WELL_RIM_HI = PARCH_HI
WELL_RIM_LO = PARCH_GRID
AMBER = GOLD_LO
BRONZE = GOLD_DEEP

RAMP: dict[str, tuple[RGBA, RGBA, RGBA]] = {
    "sky": (SKY, SKY_MID, SKY_DEEP),
    "lilac": (LILAC, LILAC_MID, LILAC_DEEP),
    "pink": (PINK, PINK_MID, PINK_DEEP),
    "gold": (GOLD_HI, GOLD_MID, GOLD_LO),
    "mint": (MINT, MINT_MID, MINT_DEEP),
    "rose": (ROSE, ROSE_MID, ROSE_DEEP),
    "wood": (WOOD_HI, WOOD_MID, WOOD_DARK),
    "slate": (SLATE_HI, SLATE, SLATE_DEEP),
}

ACCENTS = RAMP


def chamfer_rect(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    cut: int,
    fill: RGBA,
) -> None:
    if x1 < x0 or y1 < y0:
        return
    if cut <= 0:
        draw.rectangle((x0, y0, x1, y1), fill=fill)
        return
    pts = [
        (x0 + cut, y0),
        (x1 - cut, y0),
        (x1, y0 + cut),
        (x1, y1 - cut),
        (x1 - cut, y1),
        (x0 + cut, y1),
        (x0, y1 - cut),
        (x0, y0 + cut),
    ]
    draw.polygon(pts, fill=fill)


def outline_points(
    img: Image.Image,
    pts: set[tuple[int, int]],
    outline: RGBA = INK,
    clip: tuple[int, int, int, int] | None = None,
    diagonal: bool = False,
) -> None:
    """Draw hard 1px outline around a set of filled pixels (only onto transparent pixels)."""
    px = img.load()
    W, H = img.size
    cx0, cy0, cx1, cy1 = clip if clip is not None else (0, 0, W - 1, H - 1)
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        dirs += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    border: set[tuple[int, int]] = set()
    for x, y in pts:
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if (nx, ny) in pts:
                continue
            if cx0 <= nx <= cx1 and cy0 <= ny <= cy1 and px[nx, ny][3] == 0:
                border.add((nx, ny))
    for x, y in border:
        px[x, y] = outline


def draw_poly_outline(
    img: Image.Image,
    boxes: Iterable[tuple[int, int, int, int]],
    fill: RGBA,
    outline: RGBA = INK,
) -> None:
    """Draw union of rectangles with a single clean 1px outer outline (no inner lines)."""
    d = ImageDraw.Draw(img)
    W, H = img.size
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for x0, y0, x1, y1 in boxes:
        md.rectangle((x0, y0, x1, y1), fill=255)
    grown = mask.filter(_max3())
    # Outline = grown minus mask, only on transparent pixels
    px = img.load()
    mp = mask.load()
    gp = grown.load()
    for y in range(H):
        for x in range(W):
            if gp[x, y] and not mp[x, y] and px[x, y][3] == 0:
                px[x, y] = outline
    for x0, y0, x1, y1 in boxes:
        d.rectangle((x0, y0, x1, y1), fill=fill)


def _max3():
    from PIL import ImageFilter

    return ImageFilter.MaxFilter(3)


def draw_bubble(draw: ImageDraw.ImageDraw, x: int, y: int, big: bool = False) -> None:
    if big:
        pts = [(x + 1, y), (x + 2, y), (x, y + 1), (x + 3, y + 1), (x, y + 2), (x + 3, y + 2), (x + 1, y + 3), (x + 2, y + 3)]
        for bx, by in pts:
            draw.point((bx, by), fill=CORAL_LO)
        draw.point((x + 1, y + 1), fill=BUBBLE_HI)
        draw.point((x + 2, y + 1), fill=BUBBLE_MID)
        draw.point((x + 1, y + 2), fill=BUBBLE_MID)
        draw.point((x + 2, y + 2), fill=CORAL_MID)
    else:
        draw.point((x, y), fill=BUBBLE_HI)
        draw.point((x + 1, y), fill=BUBBLE_MID)
        draw.point((x, y + 1), fill=BUBBLE_MID)
        draw.point((x + 1, y + 1), fill=CORAL_MID)
