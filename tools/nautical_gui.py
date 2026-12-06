"""Procedural Nautical pixel-art chest GUIs + animated GUI items (Ginko Studio-inspired).

Coordinate contract (verified against CraftEngine 26.11 `internal:item_browser`):
  - Java container title is drawn at (8, 6) in container space.
  - CraftEngine `<shift:-11>` (raw: \\uf808\\uf802) moves pen to x = 8 - 11 = -3.
  - Glyph `ascent: 18` places top edge at y = 6 + 7 - 18 = -5.
  - Therefore container pixel (cx, cy) == PNG pixel (cx + 3, cy + 5).
  - Slot (col, row) 18x18 cell starts at PNG (11 + 18*col, 23 + 18*row).
  - The 16x16 item sprite occupies PNG (12 + 18*col .. 27 + 18*col,
    24 + 18*row .. 39 + 18*row) -> painted with OPAQUE Nautical navy (matching
    CE 26.11 `internal:item_browser.png`) to hide vanilla gray `generic_54`,
    while items, stack counts & hover highlights render on a higher stratum.
    Only outer margins above the finial / below the keel stay transparent.
  - Canvas: width = 182, height = 32 + 18*rows (3 rows: 86, 4: 104, 5: 122, 6: 140).

Animation strategy (zero screen-reset flicker):
  - GUI item icons use vanilla item-atlas `.png.mcmeta` vertical strips (64x64 per
    frame, 8 frames @ frametime 2 = 0.8s loop, nearest-neighbor 4x upscale of 16x16
    pixel art). Works natively on Java & Bedrock without reopening inventories.
  - GUI frames have 4 phase variants (`_f0.._f3`) with moving wave crests, pulsing
    sea lanterns & rivet glints for optional animated-title setups, and `_f0` is
    used as the static default title.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, pi, sin
from typing import Iterable

from PIL import Image, ImageDraw

from .font_5x7 import FONT_5X7, char_width

RGBA = tuple[int, int, int, int]
TRANSPARENT: RGBA = (0, 0, 0, 0)


def rgba(hex_color: str, alpha: int = 255) -> RGBA:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def lerp(a: RGBA, b: RGBA, t: float) -> RGBA:
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (  # type: ignore[return-value]
        round(a[3] + (b[3] - a[3]) * t),
    )


# Nautical CipiSMP GUI palette (aligned with voxel logo + rank rims)
INK = rgba("#060A14")
OUTLINE = rgba("#0A1020")
HULL_DARK = rgba("#0E1628")
HULL = rgba("#14203A")
PANEL = rgba("#182642")
PANEL_LIGHT = rgba("#203154")
WELL_RIM_HI = rgba("#2E4570")
WELL_RIM_LO = rgba("#070C18")
LILAC = rgba("#C084FC")
PURPLE = rgba("#8B5CF6")
INDIGO = rgba("#4C3B8F")
SKY = rgba("#7DD3FC")
SKY_DEEP = rgba("#38BDF8")
PINK = rgba("#F472B6")
PINK_DEEP = rgba("#DB2777")
ICE = rgba("#F5F3FF")
GOLD = rgba("#FDE047")
AMBER = rgba("#F59E0B")
BRONZE = rgba("#92400E")
MINT = rgba("#5EEAD4")
TEAL = rgba("#14B8A6")
ROSE = rgba("#FB7185")
ROSE_DEEP = rgba("#BE123C")
SLATE = rgba("#475569")

ACCENTS: dict[str, tuple[RGBA, RGBA, RGBA]] = {
    # name: (highlight, mid, deep)
    "nautical": (SKY, LILAC, PINK),
    "sky": (ICE, SKY, SKY_DEEP),
    "lilac": (ICE, LILAC, PURPLE),
    "pink": (ICE, PINK, PINK_DEEP),
    "gold": (rgba("#FEF9C3"), GOLD, AMBER),
    "mint": (rgba("#CCFBF1"), MINT, TEAL),
    "rose": (rgba("#FFE4E6"), ROSE, ROSE_DEEP),
    "slate": (rgba("#94A3B8"), SLATE, rgba("#1E293B")),
}


@dataclass(frozen=True)
class CardPanel:
    """Decorative multi-slot card spanning cols c0..c1 and rows r0..r1 (inclusive)."""

    c0: int
    r0: int
    c1: int
    r1: int
    accent: str = "lilac"
    banner: bool = False
    # Slots inside the card that hold real items (others can be invisible fillers).
    open_slots: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class GuiSpec:
    key: str
    rows: int
    title: str
    accent: str = "nautical"
    plaque_accent: str = "gold"
    finial: str = "anchor"  # anchor | coin | pearl | star | none
    bottom_bar: bool = True
    bar_wells: dict[tuple[int, int], str] = field(default_factory=dict)
    slot_accents: dict[tuple[int, int], str] = field(default_factory=dict)
    flat_slots: frozenset[tuple[int, int]] = frozenset()
    cards: tuple[CardPanel, ...] = ()
    divider_rows: frozenset[int] = frozenset()

    @property
    def width(self) -> int:
        return 182

    @property
    def height(self) -> int:
        return 32 + 18 * self.rows

    def card_at(self, col: int, row: int) -> CardPanel | None:
        for card in self.cards:
            if card.c0 <= col <= card.c1 and card.r0 <= row <= card.r1:
                return card
        return None


def slot_cell_origin(col: int, row: int) -> tuple[int, int]:
    return 11 + 18 * col, 23 + 18 * row


def slot_item_origin(col: int, row: int) -> tuple[int, int]:
    return 12 + 18 * col, 24 + 18 * row


def text_pixel_width(text: str) -> int:
    if not text:
        return 0
    return sum(char_width(ch) for ch in text) - 1


EXTRA_GLYPHS: dict[str, tuple[str, ...]] = {
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "|": ("1", "1", "1", "1", "1", "1", "1"),
    ".": ("0", "0", "0", "0", "0", "0", "1"),
    ",": ("00", "00", "00", "00", "01", "01", "10"),
    ":": ("0", "0", "1", "0", "0", "1", "0"),
    ";": ("00", "00", "01", "00", "01", "01", "10"),
    "-": ("000", "000", "000", "111", "000", "000", "000"),
    "+": ("000", "010", "010", "111", "010", "010", "000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "!": ("1", "1", "1", "1", "1", "0", "1"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("1", "1", "0", "0", "0", "0", "0"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
}


def _glyph_rows(ch: str) -> tuple[str, ...] | None:
    up = ch.upper()
    return EXTRA_GLYPHS.get(up) or FONT_5X7.get(up)


def _glyph_advance(ch: str) -> int:
    if ch == " ":
        return 4
    rows = _glyph_rows(ch)
    if not rows:
        return 6
    return len(rows[0]) + 1


def text_pixel_width(text: str) -> int:
    if not text:
        return 0
    return sum(_glyph_advance(ch) for ch in text) - 1


def draw_pixel_text_left(
    img: Image.Image,
    x0: int,
    y: int,
    text: str,
    top: RGBA = ICE,
    bottom: RGBA = SKY,
    outline: RGBA | None = INK,
    shadow: RGBA | None = None,
) -> tuple[int, int]:
    """Draw 5x7 text with LEFT edge at x0 + vertical 2-tone gradient + outline."""
    px = img.load()
    W, H = img.size

    def put(xx: int, yy: int, col: RGBA) -> None:
        if 0 <= xx < W and 0 <= yy < H:
            px[xx, yy] = col

    if outline is not None:
        cx_cur = x0
        for ch in text:
            rows = _glyph_rows(ch)
            if rows:
                for ry, row in enumerate(rows):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                put(cx_cur + rx + dx, y + ry + dy, outline)
            cx_cur += _glyph_advance(ch)
    if shadow is not None:
        cx_cur = x0
        for ch in text:
            rows = _glyph_rows(ch)
            if rows:
                for ry, row in enumerate(rows):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            put(cx_cur + rx + 1, y + ry + 1, shadow)
            cx_cur += _glyph_advance(ch)
    cx_cur = x0
    for ch in text:
        rows = _glyph_rows(ch)
        if rows:
            for ry, row in enumerate(rows):
                col = lerp(top, bottom, ry / 6.0)
                for rx, bit in enumerate(row):
                    if bit == "1":
                        put(cx_cur + rx, y + ry, col)
        cx_cur += _glyph_advance(ch)
    return x0, x0 + text_pixel_width(text) - 1


def draw_pixel_text(
    img: Image.Image,
    cx: int,
    y: int,
    text: str,
    top: RGBA = ICE,
    bottom: RGBA = SKY,
    outline: RGBA | None = INK,
    shadow: RGBA | None = None,
) -> tuple[int, int]:
    """Draw 5x7 text centered at cx with vertical 2-tone gradient + outline."""
    w = text_pixel_width(text)
    return draw_pixel_text_left(img, cx - w // 2, y, text, top=top, bottom=bottom, outline=outline, shadow=shadow)


# ---------------------------------------------------------------------------
# Pixel primitives
# ---------------------------------------------------------------------------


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


def draw_rivet(draw: ImageDraw.ImageDraw, x: int, y: int, glint: bool = False) -> None:
    draw.point((x, y), fill=INK)
    draw.point((x + 1, y), fill=INK)
    draw.point((x, y + 1), fill=INK)
    draw.point((x + 1, y + 1), fill=INK)
    draw.point((x, y + 1), fill=AMBER)
    draw.point((x + 1, y + 1), fill=BRONZE)
    draw.point((x + 1, y), fill=GOLD)
    draw.point((x, y), fill=ICE if glint else GOLD)


def draw_sparkle(draw: ImageDraw.ImageDraw, x: int, y: int, col: RGBA = ICE, big: bool = False) -> None:
    r = 2 if big else 1
    draw.point((x, y), fill=ICE)
    for d in range(1, r + 1):
        c = col if d == 1 else lerp(col, TRANSPARENT, 0.35)
        draw.point((x - d, y), fill=c)
        draw.point((x + d, y), fill=c)
        draw.point((x, y - d), fill=c)
        draw.point((x, y + d), fill=c)


def draw_wave_band(
    img: Image.Image,
    x0: int,
    x1: int,
    y_base: int,
    phase: int,
    c1: RGBA = MINT,
    c2: RGBA = SKY,
) -> None:
    """1px cresting pixel wave with 8px horizontal period (4-phase loop)."""
    px = img.load()
    W, H = img.size
    offsets = (0, -1, -1, 0, 0, 1, 1, 0)
    for x in range(max(0, x0), min(W - 1, x1) + 1):
        idx = (x + phase * 2) % 8
        y = y_base + offsets[idx]
        t = ((x + phase * 2) % 16) / 15.0
        col = lerp(c1, c2, t)
        if 0 <= y < H:
            px[x, y] = col
        if offsets[idx] == -1 and 0 <= y + 1 < H:
            px[x, y + 1] = lerp(col, HULL_DARK, 0.45)


def draw_rope(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, sag: int = 2) -> None:
    """Draped nautical rope between x0..x1."""
    span = max(1, x1 - x0)
    for x in range(x0, x1 + 1):
        t = (x - x0) / span
        yy = y + round(sag * sin(pi * t))
        col = GOLD if (x // 2) % 2 == 0 else AMBER
        draw.point((x, yy), fill=col)
        draw.point((x, yy + 1), fill=BRONZE)


# ---------------------------------------------------------------------------
# Chest GUI frame renderer
# ---------------------------------------------------------------------------


WELL_FILL = rgba("#0B1324")
CARD_WELL_FILL = rgba("#0D172D")


def fill_slot_interiors(img: Image.Image, spec: GuiSpec) -> None:
    """Paint opaque Nautical interiors inside all 16x16 slot rects.

    Verified against CraftEngine 26.11 `internal:item_browser.png` (whose slot
    interiors are 100% opaque RGBA=255): on modern Java `renderLabels` draws OVER
    vanilla gray `generic_54` while item stacks, counts & slot highlight render on
    a higher stratum; on Bedrock CE swaps `container_<rows>.png` for a transparent
    layer and draws this `ui_image` at `bedrock.title.layer: 1` beneath items.
    Transparent pixels are kept ONLY outside the chest hull (top finial margin,
    chamfered corners, and below the keel) so player inventory is never covered.
    """
    draw = ImageDraw.Draw(img)
    for r in range(spec.rows):
        for c in range(9):
            ix, iy = slot_item_origin(c, r)
            x1, y1 = ix + 15, iy + 15
            card = spec.card_at(c, r)
            if card is not None:
                if (c, r) in card.open_slots:
                    draw.rectangle((ix, iy, x1, y1), fill=CARD_WELL_FILL)
                    draw.line((ix, iy, x1, iy), fill=INK)
                    draw.line((ix, iy, ix, y1), fill=INK)
                    draw.line((ix, y1, x1, y1), fill=WELL_RIM_HI)
                else:
                    # Continue smooth card sheen inside non-clickable card cells
                    cell_top = slot_cell_origin(card.c0, card.r0)[1]
                    cell_bot = slot_cell_origin(card.c1, card.r1)[1] + 17
                    for yy in range(iy, y1 + 1):
                        t = (yy - cell_top) / max(1, cell_bot - cell_top)
                        draw.line((ix, yy, x1, yy), fill=lerp(PANEL_LIGHT, HULL, t))
            elif spec.bottom_bar and r == spec.rows - 1 and (c, r) not in spec.bar_wells:
                draw.rectangle((ix, iy, x1, y1), fill=HULL)
            elif (c, r) in spec.flat_slots:
                draw.rectangle((ix, iy, x1, y1), fill=HULL_DARK)
            else:
                draw.rectangle((ix, iy, x1, y1), fill=WELL_FILL)
                # Inner recessed shadow on top & left, faint rim light on bottom/right
                draw.line((ix, iy, x1, iy), fill=WELL_RIM_LO)
                draw.line((ix, iy, ix, y1), fill=WELL_RIM_LO)
                draw.point((x1, y1), fill=rgba("#1C2C4C"))

    # Clear only the outer margins outside the chamfered hull silhouette.
    px = img.load()
    W, H = img.size
    grid_bot = 23 + 18 * spec.rows + 1
    # Top margin y=0..2: keep only the centered finial (x in [cx-5 .. cx+5])
    cx = W // 2
    for y in range(0, 3):
        for x in range(W):
            if abs(x - cx) > 5 or spec.finial == "none":
                px[x, y] = TRANSPARENT
    # Below keel (leave 1px keel rope + shadow, clear rest above player inventory)
    for y in range(grid_bot + 4, H):
        for x in range(W):
            px[x, y] = TRANSPARENT


def _draw_finial(img: Image.Image, kind: str, frame: int) -> None:
    draw = ImageDraw.Draw(img)
    cx = 91
    pulse = (frame % 4) / 3.0
    if kind == "anchor":
        # Tiny gold anchor crest rising above plaque (y=0..4)
        draw.point((cx, 0), fill=GOLD)
        draw.line((cx, 1, cx, 4), fill=AMBER)
        draw.line((cx - 2, 2, cx + 2, 2), fill=GOLD)
        draw.point((cx - 3, 3), fill=GOLD)
        draw.point((cx + 3, 3), fill=GOLD)
        draw.point((cx - 2, 4), fill=AMBER)
        draw.point((cx + 2, 4), fill=AMBER)
    elif kind == "pearl":
        glow = lerp(SKY_DEEP, ICE, pulse)
        draw.point((cx - 1, 1), fill=SKY_DEEP)
        draw.point((cx, 0), fill=glow)
        draw.point((cx + 1, 1), fill=SKY_DEEP)
        draw.point((cx, 1), fill=ICE)
        draw.point((cx, 2), fill=LILAC)
    elif kind == "coin":
        chamfer_rect(draw, cx - 2, 0, cx + 2, 3, 1, AMBER)
        draw.line((cx - 1, 0, cx + 1, 0), fill=GOLD)
        draw.point((cx, 1), fill=ICE if frame in (0, 1) else GOLD)
    elif kind == "star":
        draw_sparkle(draw, cx, 2, GOLD, big=True)


def _draw_header(img: Image.Image, spec: GuiSpec, frame: int) -> None:
    draw = ImageDraw.Draw(img)
    W = spec.width
    hi, mid, deep = ACCENTS[spec.plaque_accent]
    n_hi, n_mid, n_deep = ACCENTS[spec.accent]

    # Back header rail (connects frame to raised plaque)
    chamfer_rect(draw, 2, 8, W - 3, 22, 2, OUTLINE)
    chamfer_rect(draw, 3, 9, W - 4, 21, 2, HULL_DARK)
    draw.line((5, 9, W - 6, 9), fill=WELL_RIM_HI)

    # Animated sea lanterns at left/right header pods
    for side_x in (8, W - 13):
        chamfer_rect(draw, side_x - 3, 10, side_x + 6, 19, 1, INDIGO)
        chamfer_rect(draw, side_x - 2, 11, side_x + 5, 18, 1, HULL)
        glow_t = 0.45 + 0.55 * (0.5 + 0.5 * sin((frame / 4.0) * 2 * pi + (0 if side_x < 90 else pi / 2)))
        orb = lerp(TEAL, MINT, glow_t)
        chamfer_rect(draw, side_x, 12, side_x + 3, 16, 1, orb)
        draw.point((side_x + 1, 13), fill=ICE if glow_t > 0.75 else MINT)
        draw.line((side_x, 17, side_x + 3, 17), fill=SKY_DEEP)
        if frame in (1, 2):
            draw.point((side_x - 1, 12), fill=lerp(MINT, TRANSPARENT, 0.4))
            draw.point((side_x + 4, 16), fill=lerp(MINT, TRANSPARENT, 0.4))

    # Rope swags from lanterns to plaque
    draw_rope(draw, 17, 37, 11, sag=2)
    draw_rope(draw, W - 38, W - 18, 11, sag=2)

    # Raised title plaque (Ginko-style top sign)
    pw = max(86, text_pixel_width(spec.title) + 24)
    px0 = W // 2 - pw // 2
    px1 = px0 + pw
    chamfer_rect(draw, px0 - 2, 3, px1 + 2, 18, 2, OUTLINE)
    chamfer_rect(draw, px0 - 1, 4, px1 + 1, 17, 2, deep)
    chamfer_rect(draw, px0, 5, px1, 16, 1, HULL_DARK)
    # Plaque bevel: gradient top edge -> gold/lilac rim
    for x in range(px0 + 2, px1 - 1):
        t = (x - px0) / max(1, pw)
        draw.point((x, 4), fill=lerp(mid, hi, 1.0 - abs(t - 0.5) * 1.4))
        draw.point((x, 5), fill=lerp(deep, mid, 0.5))
        draw.point((x, 16), fill=deep)
    draw_rivet(draw, px0 + 2, 6, glint=(frame == 0))
    draw_rivet(draw, px1 - 3, 6, glint=(frame == 2))
    _draw_finial(img, spec.finial, frame)

    # Title text (2-tone ice -> plaque accent)
    t_hi = ICE
    t_lo = n_hi if spec.accent != "nautical" else SKY
    if spec.plaque_accent == "gold":
        t_lo = GOLD if spec.accent == "gold" else SKY
    draw_pixel_text(img, W // 2, 7, spec.title, top=t_hi, bottom=t_lo, outline=INK)

    # Animated wave trim under the plaque/rail
    draw_wave_band(img, 6, W - 7, 20, phase=frame, c1=n_mid, c2=n_hi)


def _draw_slot_well(
    draw: ImageDraw.ImageDraw,
    col: int,
    row: int,
    accent: str | None = None,
    frame: int = 0,
) -> None:
    x, y = slot_cell_origin(col, row)
    # Cell spans x..x+17, y..y+17; item cutout is x+1..x+16, y+1..y+16.
    if accent is None:
        # Recessed 1px bevel: light top/left, deep shadow bottom/right
        draw.line((x, y, x + 16, y), fill=WELL_RIM_HI)
        draw.line((x, y, x, y + 16), fill=WELL_RIM_HI)
        draw.line((x + 1, y + 17, x + 17, y + 17), fill=WELL_RIM_LO)
        draw.line((x + 17, y + 1, x + 17, y + 17), fill=WELL_RIM_LO)
        # Subtle inner dark corner pixels for depth
        draw.point((x, y + 17), fill=HULL_DARK)
        draw.point((x + 17, y), fill=HULL_DARK)
        return

    hi, mid, deep = ACCENTS[accent]
    # Accent button well: colored rim + corner brackets around the 16x16 cutout
    draw.line((x, y, x + 17, y), fill=deep)
    draw.line((x, y + 17, x + 17, y + 17), fill=INK)
    draw.line((x, y, x, y + 17), fill=deep)
    draw.line((x + 17, y, x + 17, y + 17), fill=INK)
    # Corner L-brackets (3px) in mid/hi
    pulse_hi = hi if (frame + col + row) % 4 in (0, 1) else mid
    for sx, sy, dx, dy in (
        (x, y, 1, 1),
        (x + 17, y, -1, 1),
        (x, y + 17, 1, -1),
        (x + 17, y + 17, -1, -1),
    ):
        for k in range(3):
            draw.point((sx + dx * k, sy), fill=pulse_hi if k == 0 else mid)
            draw.point((sx, sy + dy * k), fill=pulse_hi if k == 0 else mid)


def _draw_card_overlay(img: Image.Image, card: CardPanel, frame: int) -> None:
    """Draw card frame, corner gems, wave banner & open-slot rims OVER opaque interiors."""
    draw = ImageDraw.Draw(img)
    x0, y0 = slot_cell_origin(card.c0, card.r0)
    x1, y1 = slot_cell_origin(card.c1, card.r1)
    x1 += 17
    y1 += 17
    hi, mid, deep = ACCENTS[card.accent]

    for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        draw.point((cx, cy), fill=HULL_DARK)
    draw.line((x0 + 1, y0, x1 - 1, y0), fill=hi)
    draw.line((x0, y0 + 1, x0, y1 - 1), fill=mid)
    draw.line((x1, y0 + 1, x1, y1 - 1), fill=deep)
    draw.line((x0 + 1, y1, x1 - 1, y1), fill=INK)
    draw.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=mid)
    draw.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=deep)
    draw.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=INK)

    gem = ICE if frame in (0, 1) else hi
    for gx, gy in ((x0 + 2, y0 + 2), (x1 - 2, y0 + 2), (x0 + 2, y1 - 2), (x1 - 2, y1 - 2)):
        draw.point((gx, gy), fill=gem)

    if card.banner:
        # Notched ribbon banner across top row of the card
        bx0, bx1 = x0 + 5, x1 - 5
        by0, by1 = y0 + 4, y0 + 15
        chamfer_rect(draw, bx0, by0, bx1, by1, 1, INK)
        draw.rectangle((bx0 + 1, by0 + 1, bx1 - 1, by1 - 1), fill=deep)
        draw.line((bx0 + 2, by0 + 1, bx1 - 2, by0 + 1), fill=mid)
        # Ribbon tails on left/right
        draw.line((bx0 - 2, by0 + 2, bx0 - 1, by1 - 2), fill=deep)
        draw.line((bx1 + 1, by0 + 2, bx1 + 2, by1 - 2), fill=deep)
        draw_wave_band(img, bx0 + 3, bx1 - 3, by0 + 6, phase=frame + card.c0, c1=hi, c2=ICE)
        # Hanging gold studs on banner
        draw.point((bx0 + 3, by0 + 2), fill=GOLD)
        draw.point((bx1 - 3, by0 + 2), fill=GOLD)

    for sc, sr in card.open_slots:
        sx, sy = slot_cell_origin(sc, sr)
        draw.line((sx, sy, sx + 17, sy), fill=mid)
        draw.line((sx, sy, sx, sy + 17), fill=mid)
        draw.line((sx, sy + 17, sx + 17, sy + 17), fill=hi)
        draw.line((sx + 17, sy, sx + 17, sy + 17), fill=hi)
        # Corner ticks around icon pedestal
        for tx, ty in ((sx + 2, sy), (sx + 15, sy), (sx + 2, sy + 17), (sx + 15, sy + 17)):
            draw.point((tx, ty), fill=ICE if frame in (0, 1) else GOLD)


def render_gui_frame(spec: GuiSpec, frame: int = 0) -> Image.Image:
    W, H = spec.width, spec.height
    img = Image.new("RGBA", (W, H), TRANSPARENT)
    draw = ImageDraw.Draw(img)
    hi, mid, deep = ACCENTS[spec.accent if spec.accent != "nautical" else "lilac"]

    grid_top = 21
    grid_bot = 23 + 18 * spec.rows + 1  # 1px below last cell bottom

    # 1. Main chest hull body behind slots
    chamfer_rect(draw, 0, grid_top, W - 1, grid_bot + 2, 3, OUTLINE)
    chamfer_rect(draw, 1, grid_top + 1, W - 2, grid_bot + 1, 2, mid)
    chamfer_rect(draw, 2, grid_top + 2, W - 3, grid_bot, 2, HULL_DARK)
    # Fill grid interior
    draw.rectangle((9, 23, W - 10, 23 + 18 * spec.rows), fill=HULL_DARK)
    # Top highlight bevel along hull
    for x in range(5, W - 5):
        t = (x - 5) / (W - 11)
        col = lerp(SKY if spec.accent == "nautical" else hi, PINK if spec.accent == "nautical" else mid, t)
        draw.point((x, grid_top + 1), fill=col)

    # 2. Bottom action bar divider & backdrop
    if spec.bottom_bar:
        bar_row = spec.rows - 1
        by = 23 + 18 * bar_row
        draw.rectangle((4, by - 2, W - 5, grid_bot - 1), fill=HULL)
        draw.line((4, by - 2, W - 5, by - 2), fill=INK)
        for x in range(6, W - 7):
            t = (x - 6) / (W - 13)
            draw.point((x, by - 1), fill=lerp(AMBER, GOLD, 0.5 + 0.5 * sin(t * pi)))
        draw_wave_band(img, 16, W - 17, grid_bot - 2, phase=frame + 1, c1=SKY_DEEP, c2=LILAC)

    # Extra row dividers (e.g. shop product grid vs bottom bar)
    for r in spec.divider_rows:
        dy = 23 + 18 * r - 1
        draw.line((5, dy, W - 6, dy), fill=INK)

    # 3. Individual non-card slot wells
    for r in range(spec.rows):
        for c in range(9):
            if spec.card_at(c, r) is not None:
                continue
            if (c, r) in spec.flat_slots:
                continue
            if spec.bottom_bar and r == spec.rows - 1:
                if (c, r) not in spec.bar_wells:
                    continue
                _draw_slot_well(draw, c, r, spec.bar_wells[(c, r)], frame)
            else:
                _draw_slot_well(draw, c, r, spec.slot_accents.get((c, r)), frame)

    # 4. Opaque Nautical slot interiors (hides vanilla gray generic_54 beneath items)
    fill_slot_interiors(img, spec)

    # 5. Card overlays (borders, gems, wave banners, pedestal rims) on top of interiors
    for card in spec.cards:
        _draw_card_overlay(img, card, frame)

    # 6. Header & plaque on top (finial preserved because margin clear ran in step 4)
    _draw_header(img, spec, frame)

    # 7. Bottom keel ornament + corner rivets
    keel_y = grid_bot + 2
    if keel_y < H:
        draw.line((14, keel_y, W - 15, keel_y), fill=OUTLINE)
        if keel_y + 1 < H:
            for x in range(24, W - 24):
                draw.point((x, keel_y + 1), fill=AMBER if (x + frame * 2) % 8 < 4 else BRONZE)
    draw_rivet(draw, 2, grid_top + 3, glint=(frame == 1))
    draw_rivet(draw, W - 4, grid_top + 3, glint=(frame == 3))
    draw_rivet(draw, 2, grid_bot - 3, glint=(frame == 2))
    draw_rivet(draw, W - 4, grid_bot - 3, glint=(frame == 0))
    return img


# ---------------------------------------------------------------------------
# Layout catalog (DeluxeMenus + EconomyShopGUI ready)
# ---------------------------------------------------------------------------


def build_layouts() -> dict[str, GuiSpec]:
    layouts: dict[str, GuiSpec] = {}

    # 1. Main /menu (6 rows): 3 hero cards (3x3) + top profile + utility row + bottom bar
    layouts["menu_main"] = GuiSpec(
        key="menu_main",
        rows=6,
        title="CIPI SMP MENU",
        accent="nautical",
        plaque_accent="gold",
        finial="anchor",
        bottom_bar=True,
        slot_accents={(4, 0): "gold", (2, 4): "mint", (4, 4): "pink", (6, 4): "sky"},
        cards=(
            CardPanel(0, 1, 2, 3, accent="sky", banner=True, open_slots=((1, 2),)),
            CardPanel(3, 1, 5, 3, accent="lilac", banner=True, open_slots=((4, 2),)),
            CardPanel(6, 1, 8, 3, accent="pink", banner=True, open_slots=((7, 2),)),
        ),
        bar_wells={(0, 5): "lilac", (1, 5): "gold", (4, 5): "sky", (8, 5): "rose"},
    )

    # 2. Sub-menu (4 rows): /warps, /vote, /discord, /shopneth, /shopspawner, /shopkey
    layouts["menu_sub"] = GuiSpec(
        key="menu_sub",
        rows=4,
        title="NAVIGASI CIPI",
        accent="sky",
        plaque_accent="lilac",
        finial="pearl",
        bottom_bar=True,
        bar_wells={(0, 3): "gold", (4, 3): "sky", (8, 3): "rose"},
    )

    # 3. Store / crates (4 rows): 3 hero cards + bottom bar
    layouts["menu_store"] = GuiSpec(
        key="menu_store",
        rows=4,
        title="CIPI STORE",
        accent="gold",
        plaque_accent="gold",
        finial="star",
        bottom_bar=True,
        cards=(
            CardPanel(0, 0, 2, 2, accent="gold", banner=True, open_slots=((1, 1),)),
            CardPanel(3, 0, 5, 2, accent="pink", banner=True, open_slots=((4, 1),)),
            CardPanel(6, 0, 8, 2, accent="sky", banner=True, open_slots=((7, 1),)),
        ),
        bar_wells={(0, 3): "gold", (4, 3): "lilac", (8, 3): "rose"},
    )

    # 4. EconomyShopGUI: sections list (4 rows)
    sec_accents = {
        (1, 1): "sky",
        (2, 1): "mint",
        (3, 1): "gold",
        (4, 1): "lilac",
        (5, 1): "pink",
        (6, 1): "mint",
        (7, 1): "sky",
        (2, 2): "gold",
        (4, 2): "lilac",
        (6, 2): "pink",
    }
    layouts["shop_sections"] = GuiSpec(
        key="shop_sections",
        rows=4,
        title="KATEGORI SHOP",
        accent="mint",
        plaque_accent="gold",
        finial="coin",
        bottom_bar=True,
        slot_accents=sec_accents,
        bar_wells={(0, 3): "gold", (4, 3): "mint", (8, 3): "rose"},
    )

    # 4b. EconomyShopGUI: compact sections list (3 rows / size 27)
    layouts["shop_sections_3"] = GuiSpec(
        key="shop_sections_3",
        rows=3,
        title="KATEGORI SHOP",
        accent="mint",
        plaque_accent="gold",
        finial="coin",
        bottom_bar=True,
        slot_accents={(c, 0): acc for c, acc in zip(range(1, 8), ("sky", "mint", "gold", "lilac", "pink", "mint", "sky"))},
        bar_wells={(0, 2): "gold", (4, 2): "mint", (8, 2): "rose"},
    )

    # 5. EconomyShopGUI: product page (6 rows: 45 products + bottom nav bar)
    layouts["shop_section"] = GuiSpec(
        key="shop_section",
        rows=6,
        title="SERVER SHOP",
        accent="mint",
        plaque_accent="gold",
        finial="coin",
        bottom_bar=True,
        bar_wells={
            (0, 5): "sky",
            (1, 5): "mint",
            (2, 5): "gold",
            (4, 5): "gold",
            (6, 5): "rose",
            (7, 5): "mint",
            (8, 5): "sky",
        },
    )

    # 6. Buy/Sell confirmation dialog (3 rows)
    layouts["confirm"] = GuiSpec(
        key="confirm",
        rows=3,
        title="KONFIRMASI",
        accent="lilac",
        plaque_accent="gold",
        finial="pearl",
        bottom_bar=False,
        slot_accents={(3, 1): "rose", (4, 1): "gold", (5, 1): "mint", (2, 0): "sky", (6, 0): "sky"},
        cards=(
            CardPanel(0, 1, 2, 2, accent="rose", banner=False, open_slots=((1, 1),)),
            CardPanel(6, 1, 8, 2, accent="mint", banner=False, open_slots=((7, 1),)),
        ),
    )

    # 7. Generic grids for 1..6 rows (drop-in for any chest menu size 9..54)
    for rows in (1, 2, 3, 4, 5, 6):
        layouts[f"generic_{rows}"] = GuiSpec(
            key=f"generic_{rows}",
            rows=rows,
            title="CIPI SMP",
            accent="nautical",
            plaque_accent="lilac",
            finial="anchor",
            bottom_bar=(rows >= 4),
            bar_wells=({(0, rows - 1): "gold", (4, rows - 1): "sky", (8, rows - 1): "rose"} if rows >= 4 else {}),
        )

    return layouts


# ---------------------------------------------------------------------------
# Animated 16x16 pixel-art GUI item icons (8 frames)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ItemSpec:
    key: str
    base_material: str
    name: str
    lore: tuple[str, ...] = ()
    animated: bool = True
    hidden_tooltip: bool = False


ITEM_SPECS: dict[str, ItemSpec] = {
    "pearl": ItemSpec("pearl", "heart_of_the_sea", "&#F472B6&lᴄɪᴘɪ ꜱᴛᴏʀᴇ", ("&#94A3B8Rank, key & perk eksklusif", "", "&#FDE047Klik untuk membuka!")),
    "compass": ItemSpec("compass", "compass", "&#7DD3FC&lᴡᴀʀᴘꜱ & ᴛᴇʟᴇᴘᴏʀᴛ", ("&#94A3B8Jelajahi dunia CipiSMP", "", "&#FDE047Klik untuk memilih lokasi!")),
    "rtp": ItemSpec("rtp", "ender_pearl", "&#5EEAD4&lʀᴀɴᴅᴏᴍ ᴛᴇʟᴇᴘᴏʀᴛ", ("&#94A3B8Cari lokasi survival baru", "", "&#5EEAD4Klik untuk teleport!")),
    "crate": ItemSpec("crate", "barrel", "&#FDE047&lᴄʀᴀᴛᴇꜱ & ᴋᴇʏꜱ", ("&#94A3B8Buka peti harta laut", "", "&#FDE047Klik untuk melihat crate!")),
    "key": ItemSpec("key", "tripwire_hook", "&#FDE047&lᴋᴜɴᴄɪ ɴᴀᴜᴛɪᴄᴀʟ", ("&#94A3B8Kunci spesial CipiSMP", "", "&#FDE047Klik untuk membeli!")),
    "nether": ItemSpec("nether", "magma_cream", "&#FB7185&lɴᴇᴛʜᴇʀ ꜱʜᴏᴘ", ("&#94A3B8Barang langka dari Nether", "", "&#FDE047Klik untuk belanja!")),
    "spawner": ItemSpec("spawner", "iron_bars", "&#C084FC&lꜱᴘᴀᴡɴᴇʀ ꜱʜᴏᴘ", ("&#94A3B8Spawner mob & farm otomatis", "", "&#FDE047Klik untuk belanja!")),
    "vote": ItemSpec("vote", "nether_star", "&#FDE047&lᴠᴏᴛᴇ ʀᴇᴡᴀʀᴅꜱ", ("&#94A3B8Dukung server & dapatkan hadiah", "", "&#FDE047Klik untuk link vote!")),
    "discord": ItemSpec("discord", "feather", "&#7DD3FC&lᴅɪꜱᴄᴏʀᴅ ᴄɪᴘɪ", ("&#94A3B8Gabung komunitas & giveaway", "", "&#7DD3FCKlik untuk undangan!")),
    "coin": ItemSpec("coin", "gold_ingot", "&#FDE047&lʙᴀʟᴀɴᴄᴇ", ("&#94A3B8Saldo: &#FDE047$%vault_eco_balance_formatted%",)),
    "shard": ItemSpec("shard", "amethyst_shard", "&#C084FC&lꜱʜᴀʀᴅꜱ", ("&#94A3B8Kumpulkan & tukar shards",)),
    "profile": ItemSpec("profile", "golden_helmet", "&#F5F3FF&lᴘʀᴏꜰɪʟ ᴘᴇʟᴀʏᴀʀ", ("&#94A3B8Pemain: &#F5F3FF%player_name%", "&#94A3B8Rank: %luckperms_prefix%")),
    "shop": ItemSpec("shop", "emerald", "&#5EEAD4&lꜱᴇʀᴠᴇʀ ꜱʜᴏᴘ", ("&#94A3B8Beli & jual kebutuhan survival", "", "&#5EEAD4Klik untuk belanja!")),
    "next": ItemSpec("next", "arrow", "&#7DD3FC&lʜᴀʟᴀᴍᴀɴ ʙᴇʀɪᴋᴜᴛ", ("&#94A3B8Klik untuk lanjut",)),
    "prev": ItemSpec("prev", "arrow", "&#7DD3FC&lʜᴀʟᴀᴍᴀɴ ꜱᴇʙᴇʟᴜᴍɴʏᴀ", ("&#94A3B8Klik untuk kembali",)),
    "next_off": ItemSpec("next_off", "arrow", "&#475569ʜᴀʟᴀᴍᴀɴ ᴀᴋʜɪʀ", (), animated=False),
    "prev_off": ItemSpec("prev_off", "arrow", "&#475569ʜᴀʟᴀᴍᴀɴ ᴘᴇʀᴛᴀᴍᴀ", (), animated=False),
    "back": ItemSpec("back", "spectral_arrow", "&#FDE047&lᴋᴇᴍʙᴀʟɪ", ("&#94A3B8Kembali ke menu sebelumnya",)),
    "close": ItemSpec("close", "barrier", "&#FB7185&lᴛᴜᴛᴜᴘ", ("&#94A3B8Tutup menu ini",)),
    "confirm_yes": ItemSpec("confirm_yes", "lime_dye", "&#5EEAD4&lᴋᴏɴꜰɪʀᴍᴀꜱɪ", ("&#94A3B8Klik untuk setuju",)),
    "confirm_no": ItemSpec("confirm_no", "red_dye", "&#FB7185&lʙᴀᴛᴀʟ", ("&#94A3B8Klik untuk batal",)),
    "filler": ItemSpec("filler", "gray_stained_glass_pane", " ", (), animated=False, hidden_tooltip=True),
    "wave_filler": ItemSpec("wave_filler", "blue_stained_glass_pane", " ", (), animated=True, hidden_tooltip=True),
}


def _blank16() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    return im, ImageDraw.Draw(im)


def _icon_pearl(f: int) -> Image.Image:
    im, d = _blank16()
    t = 0.5 + 0.5 * sin(f / 8 * 2 * pi)
    # Open shell base
    chamfer_rect(d, 2, 9, 13, 14, 1, PINK_DEEP)
    d.line((3, 9, 12, 9), fill=PINK)
    for x in (4, 7, 10):
        d.line((x, 10, x + (1 if x < 7 else -1 if x > 7 else 0), 13), fill=LILAC)
    d.line((3, 14, 12, 14), fill=INDIGO)
    # Glow halo behind pearl
    halo = lerp(SKY_DEEP, ICE, t * 0.6)
    for gx, gy in ((5, 5), (10, 5), (4, 7), (11, 7)):
        d.point((gx, gy), fill=lerp(halo, TRANSPARENT, 0.55))
    # Pearl sphere (6x6)
    d.ellipse((5, 4, 10, 9), fill=lerp(LILAC, SKY, t))
    d.ellipse((5, 4, 9, 8), fill=ICE)
    d.point((6, 5), fill=(255, 255, 255, 255))
    d.point((7, 5), fill=(255, 255, 255, 255))
    d.line((6, 9, 9, 9), fill=PURPLE)
    # Twinkle orbiting pearl
    ang = f / 8 * 2 * pi
    sx = round(7.5 + 5.5 * cos(ang))
    sy = round(6.5 + 4.0 * sin(ang))
    draw_sparkle(d, max(1, min(14, sx)), max(1, min(12, sy)), GOLD if f % 2 == 0 else SKY)
    return im


def _icon_compass(f: int) -> Image.Image:
    im, d = _blank16()
    # Outer brass bezel
    d.ellipse((1, 1, 14, 14), fill=BRONZE)
    d.ellipse((2, 2, 13, 13), fill=AMBER)
    d.ellipse((3, 3, 12, 12), fill=HULL_DARK)
    d.arc((2, 2, 13, 13), 200, 320, fill=GOLD)
    # Tick marks
    for tx, ty in ((7, 3), (7, 12), (3, 7), (12, 7)):
        d.point((tx, ty), fill=SKY)
    # Needle swings +/- 38 degrees
    ang = -pi / 2 + 0.65 * sin(f / 8 * 2 * pi)
    cx, cy = 7.5, 7.5
    for k in range(1, 6):
        nx = round(cx + k * cos(ang))
        ny = round(cy + k * sin(ang))
        d.point((nx, ny), fill=ROSE if k < 5 else ICE)
        bx = round(cx - k * cos(ang))
        by = round(cy - k * sin(ang))
        d.point((bx, by), fill=ICE if k < 5 else SKY)
    d.point((7, 7), fill=GOLD)
    d.point((8, 8), fill=AMBER)
    if f in (0, 1):
        draw_sparkle(d, 12, 3, GOLD)
    return im


def _icon_rtp(f: int) -> Image.Image:
    im, d = _blank16()
    cx, cy = 7.5, 7.5
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            r2 = dx * dx + dy * dy
            if r2 <= 42 and r2 >= 5:
                from math import atan2

                a = atan2(dy, dx) + f * (pi / 4)
                band = int((a + r2 * 0.12) * 2.2) % 3
                col = (MINT, SKY_DEEP, INDIGO)[band]
                if r2 > 34:
                    col = lerp(col, INK, 0.35)
                im.putpixel((x, y), col)
    d.ellipse((5, 5, 10, 10), fill=INK)
    d.point((7, 7), fill=MINT)
    d.point((8, 7), fill=ICE if f % 2 == 0 else TEAL)
    return im


def _icon_crate(f: int) -> Image.Image:
    im, d = _blank16()
    open_px = (0, 1, 2, 2, 2, 1, 0, 0)[f]
    # Glow leaking from chest
    glow = lerp(AMBER, GOLD, f / 7)
    d.rectangle((3, 6, 12, 9), fill=lerp(glow, HULL_DARK, 0.3))
    # Base chest wood (nautical dark teak + brass straps)
    chamfer_rect(d, 2, 8, 13, 14, 1, BRONZE)
    d.rectangle((3, 9, 12, 13), fill=rgba("#B45309"))
    d.line((3, 9, 12, 9), fill=rgba("#F59E0B"))
    d.line((2, 14, 13, 14), fill=INK)
    # Lid lifts with frame
    ly = 7 - open_px
    chamfer_rect(d, 2, ly - 3, 13, ly + 1, 1, AMBER)
    d.line((3, ly - 2, 12, ly - 2), fill=GOLD)
    # Brass lock
    d.rectangle((7, 7, 8, 10), fill=GOLD)
    d.point((7, 9), fill=INK)
    if f in (2, 3, 4):
        draw_sparkle(d, 11, 4 - open_px, GOLD, big=(f == 3))
    return im


def _icon_key(f: int) -> Image.Image:
    im, d = _blank16()
    # Ornate bow (top-left ring)
    d.ellipse((2, 2, 8, 8), fill=AMBER)
    d.ellipse((3, 3, 7, 7), fill=GOLD)
    d.rectangle((4, 4, 6, 6), fill=TRANSPARENT)
    d.point((5, 3), fill=ICE)
    # Shaft diagonal to bottom-right
    for k in range(6):
        x, y = 7 + k, 7 + k
        d.point((x, y), fill=GOLD if k < 4 else AMBER)
        d.point((x + 1, y), fill=BRONZE)
    # Teeth
    d.point((10, 12), fill=GOLD)
    d.point((11, 12), fill=GOLD)
    d.point((12, 14), fill=GOLD)
    # Travelling sparkle along shaft
    pos = f % 6
    draw_sparkle(d, min(13, 4 + pos + (0 if pos < 3 else 2)), min(13, 3 + pos + (0 if pos < 3 else 2)), ICE)
    return im


def _icon_nether(f: int) -> Image.Image:
    im, d = _blank16()
    # Brazier / magma base
    chamfer_rect(d, 3, 11, 12, 14, 1, INK)
    d.line((4, 11, 11, 11), fill=ROSE_DEEP)
    d.line((4, 12, 11, 12), fill=AMBER)
    # Animated flame tongues
    heights = [(7, 9, 5, 8, 6), (8, 6, 7, 9, 5), (6, 8, 4, 7, 8), (9, 5, 6, 8, 7)]
    hset = heights[f % 4]
    for i, h in enumerate(hset):
        x = 4 + i * 2
        top = 11 - h - (1 if (f // 4 + i) % 2 == 0 else 0)
        for y in range(max(2, top), 11):
            t = (y - top) / max(1, 10 - top)
            col = lerp(GOLD if (i + f) % 2 == 0 else ROSE, rgba("#EA580C"), t)
            d.point((x, y), fill=col)
            if t > 0.35:
                d.point((x + 1, y), fill=lerp(col, rgba("#7C2D12"), 0.4))
    d.point((7 + (f % 2), 8), fill=GOLD)
    return im


def _icon_spawner(f: int) -> Image.Image:
    im, d = _blank16()
    # Dark cage
    chamfer_rect(d, 2, 2, 13, 13, 1, INK)
    d.rectangle((3, 3, 12, 12), fill=HULL_DARK)
    # Orbiting soul wisp
    ang = f / 8 * 2 * pi
    wx = round(7.5 + 2.6 * cos(ang))
    wy = round(7.5 + 2.6 * sin(ang))
    d.ellipse((6, 6, 9, 9), fill=PURPLE)
    d.point((wx, wy), fill=ICE)
    d.point((wx, wy + 1), fill=LILAC)
    # Iron bars in front
    for bx in (2, 5, 8, 11, 13):
        d.line((bx, 2, bx, 13), fill=SLATE)
        if bx < 13:
            d.point((bx, 3), fill=rgba("#94A3B8"))
    for by in (2, 7, 13):
        d.line((2, by, 13, by), fill=rgba("#334155"))
    return im


def _icon_vote(f: int) -> Image.Image:
    im, d = _blank16()
    bob = -1 if f in (1, 2, 3) else (1 if f in (5, 6, 7) else 0)
    cy = 8 + bob
    # 8-point nautical star medal
    pts = [(7, 1 + bob), (9, 5 + bob), (13, 3 + bob), (11, 7 + bob), (14, cy + 1), (10, cy + 2), (11, 13 + bob), (7, 10 + bob), (4, 13 + bob), (5, 9 + bob), (1, 8 + bob), (5, 6 + bob), (3, 3 + bob)]
    # Simpler crisp pixel star
    d.polygon([(7, 2 + bob), (9, 6 + bob), (13, 6 + bob), (10, 9 + bob), (11, 13 + bob), (7, 11 + bob), (4, 13 + bob), (5, 9 + bob), (2, 6 + bob), (6, 6 + bob)], fill=AMBER)
    d.polygon([(7, 3 + bob), (9, 6 + bob), (12, 7 + bob), (9, 9 + bob), (10, 12 + bob), (7, 10 + bob)], fill=GOLD)
    d.point((6, 6 + bob), fill=ICE)
    d.point((7, 7 + bob), fill=ICE)
    draw_sparkle(d, 12 - (f % 3), 2 + (f % 4), SKY if f % 2 == 0 else ICE)
    return im


def _icon_discord(f: int) -> Image.Image:
    im, d = _blank16()
    # Rounded chat bubble with nautical wave
    chamfer_rect(d, 1, 2, 14, 11, 2, SKY_DEEP)
    chamfer_rect(d, 2, 3, 13, 10, 1, ICE)
    d.polygon([(4, 11), (4, 14), (8, 11)], fill=SKY_DEEP)
    # Typing dots bounce in sequence
    for i in range(3):
        dx = 5 + i * 3
        dy = 6 - (1 if (f // 2) % 3 == i else 0)
        d.point((dx, dy), fill=PURPLE if (f // 2) % 3 == i else SKY_DEEP)
        d.point((dx, dy + 1), fill=SKY_DEEP)
    d.line((4, 9, 11, 9), fill=SKY)
    return im


def _icon_coin(f: int) -> Image.Image:
    im, d = _blank16()
    # Spinning coin: widths 12, 10, 6, 2, 6, 10, 12, 10
    widths = (12, 10, 6, 3, 6, 10, 12, 10)
    w = widths[f]
    x0 = 8 - w // 2
    x1 = x0 + w - 1
    chamfer_rect(d, x0, 2, x1, 13, 1, AMBER)
    if w >= 6:
        chamfer_rect(d, x0 + 1, 3, x1 - 1, 12, 1, GOLD)
        d.line((x0 + 2, 3, x1 - 2, 3), fill=rgba("#FEF9C3"))
        if w >= 10:
            # Anchor / C emblem
            d.line((7, 5, 7, 10), fill=AMBER)
            d.line((8, 5, 9, 5), fill=AMBER)
            d.line((8, 10, 9, 10), fill=AMBER)
            d.line((6, 7, 9, 7), fill=AMBER)
    else:
        d.line((x0, 3, x0, 12), fill=GOLD)
    if f in (0, 7):
        draw_sparkle(d, 12, 3, ICE)
    return im


def _icon_shard(f: int) -> Image.Image:
    im, d = _blank16()
    bob = round(0.8 * sin(f / 8 * 2 * pi))
    # Lilac crystal prism
    pts = [(8, 1 + bob), (12, 6 + bob), (10, 14 + bob), (6, 14 + bob), (4, 6 + bob)]
    d.polygon(pts, fill=PURPLE)
    d.polygon([(8, 1 + bob), (12, 6 + bob), (8, 8 + bob)], fill=LILAC)
    d.polygon([(8, 1 + bob), (4, 6 + bob), (8, 8 + bob), (8, 13 + bob)], fill=SKY)
    d.polygon([(8, 8 + bob), (10, 13 + bob), (6, 13 + bob)], fill=lerp(PINK, LILAC, f / 7))
    d.line((7, 4 + bob, 6, 6 + bob), fill=ICE)
    sy = 12 - f
    d.point((2 + (f % 2), max(1, sy)), fill=lerp(LILAC, TRANSPARENT, 0.25))
    d.point((13 - (f % 2), max(1, (sy + 4) % 14 + 1)), fill=SKY)
    return im


def _icon_profile(f: int) -> Image.Image:
    im, d = _blank16()
    # Diver / captain helm
    chamfer_rect(d, 3, 2, 12, 13, 2, AMBER)
    chamfer_rect(d, 4, 3, 11, 12, 2, GOLD)
    # Glass porthole
    d.ellipse((4, 5, 11, 12), fill=BRONZE)
    d.ellipse((5, 6, 10, 11), fill=HULL_DARK)
    d.line((6, 7, 8, 7), fill=SKY)
    d.point((6, 8), fill=ICE)
    # Top crest
    d.line((5, 2, 10, 2), fill=PINK)
    d.point((7, 1), fill=PINK)
    # Rising bubble
    by = 11 - (f % 6)
    d.point((12, by), fill=SKY)
    if f % 3 == 0:
        d.point((13, max(1, by - 2)), fill=MINT)
    return im


def _icon_shop(f: int) -> Image.Image:
    im, d = _blank16()
    # Mint emerald gem with animated facet shimmer
    d.polygon([(5, 2), (10, 2), (14, 7), (8, 14), (1, 7)], fill=TEAL)
    d.polygon([(5, 3), (10, 3), (13, 7), (2, 7)], fill=MINT)
    d.polygon([(2, 7), (8, 14), (6, 7)], fill=rgba("#0D9488"))
    sweep = 3 + f
    for k in range(3):
        if 2 <= sweep + k <= 12:
            d.point((sweep + k, 4 + k), fill=ICE)
    d.line((5, 3, 9, 3), fill=ICE)
    return im


def _icon_arrow(direction: str, enabled: bool, f: int) -> Image.Image:
    im, d = _blank16()
    if not enabled:
        hi, mid, deep = ACCENTS["slate"]
        shift = 0
    else:
        hi, mid, deep = ACCENTS["gold" if direction == "back" else "sky"]
        shift = (0, 0, 1, 1, 0, 0, -1, -1)[f]
    # Bold 12x9 arrow pointing right with 3px shaft & dark 1px outline
    rows = [
        ".....XX.....",
        ".....XXX....",
        "......XXX...",
        "XXXXXXXXXX..",
        "XXXXXXXXXXX.",
        "XXXXXXXXXX..",
        "......XXX...",
        ".....XXX....",
        ".....XX.....",
    ]
    ox = 2 + (shift if direction == "next" else -shift)
    oy = 3
    pts: set[tuple[int, int]] = set()
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch == "X":
                x = ox + rx
                if direction in ("prev", "back"):
                    x = 15 - x
                pts.add((x, oy + ry))
    for x, y in pts:
        for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in pts and 0 <= nx < 16 and 0 <= ny < 16:
                im.putpixel((nx, ny), INK)
    for x, y in pts:
        ry = y - oy
        col = hi if ry <= 3 else (mid if ry <= 5 else deep)
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), col)
    return im


def _icon_button(kind: str, f: int) -> Image.Image:
    im, d = _blank16()
    t = 0.5 + 0.5 * sin(f / 8 * 2 * pi)
    if kind == "close" or kind == "confirm_no":
        hi, mid, deep = ACCENTS["rose"]
        glyph = [
            "XX....XX",
            ".XX..XX.",
            "..XXXX..",
            "...XX...",
            "...XX...",
            "..XXXX..",
            ".XX..XX.",
            "XX....XX",
        ]
    else:
        hi, mid, deep = ACCENTS["mint"]
        glyph = [
            ".......XX",
            "......XXX",
            ".....XXX.",
            "XX..XXX..",
            "XXXXXX...",
            ".XXXX....",
            "..XX.....",
            ".........",
        ]
    # Chamfered button tile
    chamfer_rect(d, 1, 1, 14, 14, 2, INK)
    chamfer_rect(d, 2, 2, 13, 13, 2, lerp(deep, mid, t * 0.45))
    d.line((4, 2, 11, 2), fill=lerp(mid, hi, t))
    d.line((2, 4, 2, 11), fill=mid)
    for ry, row in enumerate(glyph):
        for rx, ch in enumerate(row):
            if ch == "X":
                x, y = 4 + rx, 4 + ry
                d.point((x, y), fill=INK if ry == 7 else (ICE if ry < 4 else hi))
    return im


def _icon_wave_filler(f: int) -> Image.Image:
    """Very subtle animated deep-sea shimmer for empty slots (never distracts)."""
    im = Image.new("RGBA", (16, 16), WELL_FILL)
    px = im.load()
    c_a = rgba("#0E192E")
    c_b = rgba("#11213C")
    c_c = rgba("#172D50")
    for y in range(16):
        for x in range(16):
            v = sin((x + f * 2) * 0.5 + sin((y - f) * 0.55) * 1.3) + cos((y + x * 0.35 + f) * 0.65)
            if v > 1.55:
                px[x, y] = c_c
            elif v > 1.10:
                px[x, y] = c_b
            elif v > 0.65:
                px[x, y] = c_a
    # Occasional tiny sea-glint drifting across the water
    gx = (f * 2 + 3) % 14 + 1
    gy = 4 + (f % 3) * 3
    px[gx, gy] = rgba("#2A4E78")
    if f % 2 == 0:
        px[gx, max(0, gy - 1)] = rgba("#1D3659")
    return im


def render_item_logical(key: str, frame: int) -> Image.Image:
    if key == "filler":
        return Image.new("RGBA", (16, 16), TRANSPARENT)
    if key == "wave_filler":
        return _icon_wave_filler(frame)
    if key == "pearl":
        return _icon_pearl(frame)
    if key == "compass":
        return _icon_compass(frame)
    if key == "rtp":
        return _icon_rtp(frame)
    if key == "crate":
        return _icon_crate(frame)
    if key == "key":
        return _icon_key(frame)
    if key == "nether":
        return _icon_nether(frame)
    if key == "spawner":
        return _icon_spawner(frame)
    if key == "vote":
        return _icon_vote(frame)
    if key == "discord":
        return _icon_discord(frame)
    if key == "coin":
        return _icon_coin(frame)
    if key == "shard":
        return _icon_shard(frame)
    if key == "profile":
        return _icon_profile(frame)
    if key == "shop":
        return _icon_shop(frame)
    if key in ("next", "next_off"):
        return _icon_arrow("next", key == "next", frame)
    if key in ("prev", "prev_off"):
        return _icon_arrow("prev", key == "prev", frame)
    if key == "back":
        return _icon_arrow("back", True, frame)
    if key in ("close", "confirm_yes", "confirm_no"):
        return _icon_button(key, frame)
    raise KeyError(f"Unknown GUI item: {key}")


def render_item_texture(key: str, upscale: int = 4, frames: int = 8) -> tuple[Image.Image, dict | None]:
    """Return (texture_png, mcmeta_or_None). Animated items are vertical strips."""
    spec = ITEM_SPECS[key]
    count = frames if spec.animated else 1
    strip = Image.new("RGBA", (16 * upscale, 16 * upscale * count), TRANSPARENT)
    for f in range(count):
        tile = render_item_logical(key, f if spec.animated else 0)
        tile_hd = tile.resize((16 * upscale, 16 * upscale), Image.Resampling.NEAREST)
        strip.paste(tile_hd, (0, f * 16 * upscale))
    mcmeta = {"animation": {"frametime": 2, "interpolate": False}} if spec.animated else None
    return strip, mcmeta
