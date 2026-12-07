"""CipiSMP Nautical GUI renderer v3.9 (redesigned to Jinno/Ginko studio pixel-art spec).

Visual language (hand-placed flat pixel art, ZERO gradient/AI-slop clutter):
  1. Scroll panels (Server Selector / Island Missions style):
     warm wooden posts + cream parchment + horizontal roller with gold finial balls
     + centered wooden sign plaque with flat white pixel text & 1px drop shadow.
  2. Illustrated scene cards (2x2 + raised center card on /cipimenu):
     survival house & oak tree, floating skyblock island w/ waterfall, dungeon
     bars & torch, wool parkour w/ checkered flag, sunset treasure store.
  3. Kraken Crate panel: dark plum interior wrapped by curling lilac tentacles
     with pink suckers, kelp, blue tube coral & bubbles rising each frame.
  4. Real vanilla container overrides (`generic_54.png` + `inventory.png`):
     wooden shelf + bright cyan water-glass 9x3 player inventory + glowing cyan
     hotbar tray. Read by BOTH Java and CraftEngine's BedrockGuiGenerator.

Coordinate contract (verified against CE 26.11 `item_browser` & `ChestScreen`):
  - Container pixel (cx, cy) == title-glyph PNG pixel (cx + 3, cy + 5)
    using `<shift:-11>` (raw \\uf80a) and `ascent: 18`.
  - Chest slot (col, row) 18x18 cell starts at PNG (11 + 18*col, 23 + 18*row);
    16x16 item rect at PNG (12 + 18*col, 24 + 18*row), always alpha=255.
  - Wooden shelf between chest & player inventory starts at PNG y = 18*rows + 22
    == container y = 18*rows + 17 == generic_54.png y = 126.
  - In generic_54.png bottom section: srcY = containerY + 1, so player inventory
    16x16 items sit at (8 + 18*c, 141 + 18*r) and hotbar at (8 + 18*c, 199).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, pi, sin

from PIL import Image, ImageDraw

from .font_5x5 import FONT_5X5
from .gui_palette import *  # noqa: F401,F403 — flat studio palette & primitives
from .gui_palette import RGBA, TRANSPARENT, chamfer_rect, outline_points, rgba
from .gui_icons import render_icon
from .gui_scenes import (
    draw_brass_stud,
    draw_chart_cell,
    draw_kraken_decor,
    draw_merchant_well,
    draw_panel_decor,
    draw_pennant,
    draw_reef_overhang,
    draw_rope_v,
    draw_scene_card,
    draw_text_5x5,
    text_5x5_width,
)

PANEL_W = 182  # chest panel width in PNG coords; slot wells end at x=173

# ---------------------------------------------------------------------------
# Text — FULL SMALL FONT (5x5 everywhere, matching v3.8 scoreboard & card labels)
# ---------------------------------------------------------------------------

_EXTRA_5X5: dict[str, tuple[str, ...]] = {
    ";": ("..", "..", ".#", ".#", "#."),
}


def _glyph_rows(ch: str) -> tuple[str, ...] | None:
    up = ch.upper()
    raw = _EXTRA_5X5.get(up) or FONT_5X5.get(up)
    if raw is None:
        return None
    return tuple(row.replace("#", "1").replace(".", "0") for row in raw)


def _glyph_advance(ch: str) -> int:
    if ch == " ":
        return 3
    rows = _glyph_rows(ch)
    return (len(rows[0]) + 1) if rows else 6


def text_pixel_width(text: str) -> int:
    if not text:
        return 0
    return sum(_glyph_advance(ch) for ch in text) - 1


def draw_pixel_text_left(
    img: Image.Image,
    x0: int,
    y: int,
    text: str,
    top: RGBA = WHITE,
    bottom: RGBA | None = None,
    outline: RGBA | None = None,
    shadow: RGBA | None = INK,
) -> tuple[int, int]:
    """Draw compact 5x5 small pixel text. If `bottom` is None, uses flat `top` color."""
    px = img.load()
    W, H = img.size
    bottom = top if bottom is None else bottom

    def put(xx: int, yy: int, col: RGBA) -> None:
        if 0 <= xx < W and 0 <= yy < H:
            px[xx, yy] = col

    if outline is not None:
        cur = x0
        for ch in text:
            rows = _glyph_rows(ch)
            if rows:
                for ry, row in enumerate(rows):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                put(cur + rx + dx, y + ry + dy, outline)
            cur += _glyph_advance(ch)
    if shadow is not None:
        cur = x0
        for ch in text:
            rows = _glyph_rows(ch)
            if rows:
                for ry, row in enumerate(rows):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            put(cur + rx + 1, y + ry + 1, shadow)
            cur += _glyph_advance(ch)
    cur = x0
    for ch in text:
        rows = _glyph_rows(ch)
        if rows:
            for ry, row in enumerate(rows):
                col = top if bottom == top else (
                    top if ry < 2 else bottom
                )
                for rx, bit in enumerate(row):
                    if bit == "1":
                        put(cur + rx, y + ry, col)
        cur += _glyph_advance(ch)
    return x0, x0 + text_pixel_width(text) - 1


def draw_pixel_text(
    img: Image.Image,
    cx: int,
    y: int,
    text: str,
    top: RGBA = WHITE,
    bottom: RGBA | None = None,
    outline: RGBA | None = None,
    shadow: RGBA | None = INK,
) -> tuple[int, int]:
    w = text_pixel_width(text)
    return draw_pixel_text_left(img, cx - w // 2, y, text, top=top, bottom=bottom, outline=outline, shadow=shadow)


# ---------------------------------------------------------------------------
# Slot & frame geometry
# ---------------------------------------------------------------------------


def slot_cell_origin(col: int, row: int) -> tuple[int, int]:
    return 11 + 18 * col, 23 + 18 * row


def slot_item_origin(col: int, row: int) -> tuple[int, int]:
    return 12 + 18 * col, 24 + 18 * row


def shelf_png_y(rows: int) -> int:
    return 18 * rows + 22


@dataclass(frozen=True)
class SceneCard:
    box: tuple[int, int, int, int]  # x0, y0, x1, y1 in PNG coords
    scene: str
    label: str
    label_pos: str = "top"
    rim: str = "sky"
    raised: bool = False


@dataclass(frozen=True)
class GuiSpec:
    key: str
    rows: int
    title: str
    theme: str = "scroll"  # scroll | kraken | missions | merchant
    accent: str = "wood"
    plaque_accent: str = "wood"
    finial: str = "ball"
    bottom_bar: bool = False
    bar_wells: dict[tuple[int, int], str] = field(default_factory=dict)
    slot_accents: dict[tuple[int, int], str] = field(default_factory=dict)
    flat_slots: frozenset[tuple[int, int]] = frozenset()
    scenes: tuple[SceneCard, ...] = ()
    overhang_reef: bool = False
    decor: str = ""  # v4.0 bespoke merchant/panel decor (masked away from occupied wells)

    @property
    def width(self) -> int:
        return PANEL_W + 32 if self.overhang_reef else PANEL_W

    @property
    def height(self) -> int:
        return 32 + 18 * self.rows


# ---------------------------------------------------------------------------
# Studio pixel-art components
# ---------------------------------------------------------------------------


def draw_wood_post(img: Image.Image, x0: int, x1: int, y0: int, y1: int, seam_step: int = 18) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((x0, y0, x1, y1), fill=WOOD_OUTLINE)
    if x1 - x0 < 3:
        return
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=WOOD_MID)
    d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=WOOD_HI)
    d.line((x0 + 2, y0 + 1, x0 + 2, y1 - 1), fill=WOOD_HI)
    d.line((x1 - 2, y0 + 1, x1 - 2, y1 - 1), fill=WOOD_DARK)
    d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=WOOD_DARK)
    for sy in range(y0 + seam_step - 1, y1 - 1, seam_step):
        d.line((x0 + 1, sy, x1 - 1, sy), fill=WOOD_DEEP)
        d.line((x0 + 1, sy + 1, x1 - 1, sy + 1), fill=WOOD_HI)


def draw_wood_shelf(d: ImageDraw.ImageDraw, x0: int, x1: int, y: int, height: int = 5) -> None:
    """Horizontal wooden beam with overhang & vertical plank seams."""
    d.line((x0 + 2, y, x1 - 2, y), fill=WOOD_OUTLINE)
    d.line((x0 + 1, y + 1, x1 - 1, y + 1), fill=WOOD_HI)
    if height >= 4:
        d.rectangle((x0, y + 2, x1, y + height - 2), fill=WOOD_MID)
        for sx in range(x0 + 14, x1 - 4, 18):
            d.line((sx, y + 2, sx, y + height - 2), fill=WOOD_DARK)
            if sx + 1 < x1:
                d.point((sx + 1, y + 2), fill=WOOD_HI)
        d.line((x0, y + height - 2, x1, y + height - 2), fill=WOOD_DARK)
    d.line((x0 + 1, y + height - 1, x1 - 1, y + height - 1), fill=WOOD_OUTLINE)
    d.point((x0, y + 1), fill=WOOD_OUTLINE)
    d.point((x1, y + 1), fill=WOOD_OUTLINE)
    d.point((x0, y + height - 1), fill=WOOD_OUTLINE)
    d.point((x1, y + height - 1), fill=WOOD_OUTLINE)


GOLD_BALL_ROWS = (
    "...OOO...",
    ".OHHHMMO.",
    ".OHHHMMM.",
    "OHHHHMMML",
    "OHHHMMMML",
    "OHMMMMMLL",
    ".OMMMMLL.",
    ".OMMMLLD.",
    "...OOO...",
)


def draw_gold_ball(img: Image.Image, x: int, y: int, frame: int = 0) -> None:
    px = img.load()
    cmap = {"O": WOOD_OUTLINE, "H": GOLD_HI, "M": GOLD_MID, "L": GOLD_LO, "D": GOLD_DEEP}
    for ry, row in enumerate(GOLD_BALL_ROWS):
        for rx, ch in enumerate(row):
            if ch != ".":
                px[x + rx, y + ry] = cmap[ch]
    # 1px crisp white glint shifts around upper-left highlight per frame
    glints = ((3, 2), (4, 1), (5, 2), (4, 3))
    gx, gy = glints[frame % 4]
    px[x + gx, y + gy] = WHITE


def draw_wood_sign(img: Image.Image, cx: int, y0: int, title: str, metal: bool = False) -> None:
    d = ImageDraw.Draw(img)
    tw = text_pixel_width(title)
    pw = max(62, tw + 16)
    x0, x1 = cx - pw // 2, cx - pw // 2 + pw
    y1 = y0 + 13
    if metal:
        out, hi, fill, lo, sh = KRAKEN_OUTLINE, METAL_HI, rgba("#2A213D"), METAL_LO, INK
    else:
        out, hi, fill, lo, sh = WOOD_OUTLINE, SIGN_HI, SIGN_FILL, SIGN_LO, WOOD_OUTLINE
    d.rectangle((x0, y0, x1, y1), fill=out)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=fill)
    d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=hi)
    d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=hi)
    d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=lo)
    d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=lo)
    # 2 small nails at far left/right of sign
    nail_hi = GOLD_MID if not metal else METAL_HI
    nail_lo = GOLD_DEEP if not metal else METAL_LO
    for nx in (x0 + 3, x1 - 4):
        d.point((nx, y0 + 6), fill=nail_hi)
        d.point((nx + 1, y0 + 7), fill=nail_lo)
        d.point((nx + 1, y0 + 6), fill=nail_lo)
        d.point((nx, y0 + 7), fill=nail_lo)
    draw_pixel_text(img, cx, y0 + 4, title, top=WHITE, bottom=None, outline=None, shadow=sh)


def draw_scroll_header(img: Image.Image, title: str, frame: int = 0) -> None:
    d = ImageDraw.Draw(img)
    W = PANEL_W
    # Roller cylinder
    rx0, rx1 = 9, W - 10
    d.rectangle((rx0, 6, rx1, 12), fill=ROLL_OUTLINE)
    d.line((rx0 + 1, 7, rx1 - 1, 7), fill=ROLL_HI)
    d.line((rx0 + 1, 8, rx1 - 1, 8), fill=ROLL_HI)
    d.line((rx0 + 1, 9, rx1 - 1, 9), fill=ROLL_MID)
    d.line((rx0 + 1, 10, rx1 - 1, 10), fill=ROLL_LO)
    d.line((rx0 + 1, 11, rx1 - 1, 11), fill=ROLL_LO)
    # End caps
    for cap_x in (rx0, rx1 - 1):
        d.line((cap_x, 7, cap_x, 11), fill=PARCH_SHADE)
    # Gold finial balls on both ends
    draw_gold_ball(img, 2, 5, frame)
    draw_gold_ball(img, W - 11, 5, (frame + 2) % 4)
    # Centered wooden title sign sits on top of roller
    draw_wood_sign(img, W // 2, 1, title)


def draw_parchment_cell(d: ImageDraw.ImageDraw, cx: int, cy: int) -> None:
    """Quilted cream parchment tile (Island Missions style)."""
    d.rectangle((cx, cy, cx + 17, cy + 17), fill=PARCH_SLOT)
    d.line((cx, cy, cx + 16, cy), fill=PARCH_GRID)
    d.line((cx, cy, cx, cy + 16), fill=PARCH_GRID)
    d.line((cx + 1, cy + 17, cx + 17, cy + 17), fill=PARCH_HI)
    d.line((cx + 17, cy + 1, cx + 17, cy + 17), fill=PARCH_HI)


def draw_framed_well(d: ImageDraw.ImageDraw, cx: int, cy: int, accent: str = "wood") -> None:
    """Button well with restrained colored rim (NO neon corner brackets)."""
    hi, mid, deep = RAMP.get(accent, RAMP["wood"])
    d.rectangle((cx, cy, cx + 17, cy + 17), fill=PARCH_SLOT)
    d.line((cx, cy, cx + 17, cy), fill=deep)
    d.line((cx, cy, cx, cy + 17), fill=deep)
    d.line((cx, cy + 17, cx + 17, cy + 17), fill=mid)
    d.line((cx + 17, cy, cx + 17, cy + 17), fill=mid)
    d.point((cx + 1, cy + 1), fill=hi if accent != "wood" else WOOD_HI)


def draw_aqua_cell(d: ImageDraw.ImageDraw, cx: int, cy: int, hotbar: bool = False, variant: int = 0) -> None:
    """18x18 cyan water-glass slot (item occupies cx+1..cx+16, cy+1..cy+16)."""
    fill = rgba("#1C89C6") if hotbar else AQUA_FILL
    line = rgba("#0E9BC7") if hotbar else AQUA_LINE
    d.rectangle((cx, cy, cx + 17, cy + 17), fill=fill)
    d.line((cx, cy, cx + 17, cy), fill=line)
    d.line((cx, cy, cx, cy + 17), fill=line)
    # 1px inner bevel around 16x16 item area
    d.line((cx + 1, cy + 1, cx + 15, cy + 1), fill=AQUA_BEVEL)
    d.line((cx + 1, cy + 1, cx + 1, cy + 15), fill=AQUA_BEVEL)
    d.line((cx + 2, cy + 16, cx + 16, cy + 16), fill=AQUA_LO)
    d.line((cx + 16, cy + 2, cx + 16, cy + 16), fill=AQUA_LO)
    # Varied water caustics (not stamped identically on every slot)
    v = variant % 4
    if v == 0:
        d.point((cx + 3, cy + 12), fill=AQUA_CAUSTIC)
        d.point((cx + 4, cy + 11), fill=AQUA_CAUSTIC)
        d.point((cx + 12, cy + 4), fill=AQUA_CAUSTIC)
    elif v == 1:
        d.line((cx + 10, cy + 12, cx + 12, cy + 12), fill=AQUA_CAUSTIC)
        d.point((cx + 4, cy + 5), fill=AQUA_CAUSTIC)
    elif v == 2:
        d.point((cx + 11, cy + 6), fill=AQUA_CAUSTIC)
        d.point((cx + 12, cy + 5), fill=AQUA_CAUSTIC)


# ---------------------------------------------------------------------------
# Chest title-glyph renderer
# ---------------------------------------------------------------------------


def _render_scroll(spec: GuiSpec, img: Image.Image, frame: int) -> None:
    d = ImageDraw.Draw(img)
    W = PANEL_W
    bot = shelf_png_y(spec.rows)  # 18*rows + 22

    # Parchment body (opaque so vanilla gray generic_54 & title never bleed)
    d.rectangle((8, 12, W - 9, bot), fill=PARCH_MID)
    d.line((8, 12, W - 9, 12), fill=PARCH_SHADE)
    d.line((W - 10, 13, W - 10, bot - 1), fill=PARCH_SHADE)
    d.line((9, bot - 1, W - 10, bot - 1), fill=PARCH_SHADE)
    # Sparse deliberate parchment grain in left/right margins
    for gy in range(20, bot - 6, 22):
        d.point((9, gy), fill=PARCH_GRAIN)
        d.point((W - 12, gy + 7), fill=PARCH_GRAIN)

    # Bottom action bar: warm wooden rail with framed buttons & recessed dark-wood gaps
    if spec.bottom_bar:
        bar_y = 23 + 18 * (spec.rows - 1) - 1
        d.rectangle((10, bar_y, W - 11, bot - 2), fill=WOOD_OUTLINE)
        d.rectangle((11, bar_y + 1, W - 12, bot - 3), fill=WOOD_MID)
        d.line((11, bar_y + 1, W - 12, bar_y + 1), fill=WOOD_HI)
        d.line((11, bot - 3, W - 12, bot - 3), fill=WOOD_DARK)
        for c in range(9):
            cx, cy = slot_cell_origin(c, spec.rows - 1)
            acc = spec.bar_wells.get((c, spec.rows - 1))
            if acc:
                draw_framed_well(d, cx, cy, acc)
            else:
                # Inset 16x16 dark-wood recess so wooden rail stays visible between cells
                d.rectangle((cx + 1, cy + 1, cx + 16, cy + 16), fill=WOOD_DEEP)
                d.line((cx + 1, cy + 16, cx + 16, cy + 16), fill=WOOD_DARK)

    # Regular quilted parchment grid cells (explicit slot_accents override flat_slots)
    for r in range(spec.rows):
        for c in range(9):
            acc = spec.slot_accents.get((c, r))
            if (c, r) in spec.flat_slots and not acc:
                continue
            if spec.bottom_bar and r == spec.rows - 1:
                continue
            cx, cy = slot_cell_origin(c, r)
            if acc:
                draw_framed_well(d, cx, cy, acc)
            else:
                draw_parchment_cell(d, cx, cy)

    # Illustrated scene cards
    for sc in spec.scenes:
        draw_scene_card(img, sc.box, sc.scene, sc.label, sc.label_pos, sc.rim, frame, sc.raised)

    # Wooden side posts flush with generic_54 posts (container 0..6 & 169..175)
    draw_wood_post(img, 3, 9, 11, bot)
    draw_wood_post(img, W - 10, W - 4, 11, bot)
    d.line((3, bot, W - 4, bot), fill=WOOD_OUTLINE)
    d.line((4, bot - 1, W - 5, bot - 1), fill=WOOD_HI)

    # Roller + gold finial balls + wooden sign plaque
    draw_scroll_header(img, spec.title, frame)


def _render_kraken(spec: GuiSpec, img: Image.Image, frame: int) -> None:
    d = ImageDraw.Draw(img)
    W = PANEL_W
    bot = shelf_png_y(spec.rows)
    # Dark plum interior panel (covers full width from y=4 so zero vanilla cream peeks)
    d.rectangle((3, 4, W - 4, bot), fill=KRAKEN_OUTLINE)
    d.rectangle((4, 5, W - 5, bot - 1), fill=KRAKEN_BG)
    d.line((5, 12, W - 6, 12), fill=KRAKEN_OUTLINE)
    d.line((5, 14, W - 6, 14), fill=KRAKEN_BG_HI)
    d.line((6, 16, W - 7, 16), fill=rgba("#282136"))
    d.line((6, 17, W - 7, 17), fill=rgba("#221C30"))

    # Tentacles, kelp, coral & rising animated bubbles
    draw_kraken_decor(img, spec.rows, frame)

    # Center feature wells (crate / key / open button)
    for (c, r), acc in spec.slot_accents.items():
        cx, cy = slot_cell_origin(c, r)
        hi, mid, deep = RAMP[acc]
        d.rectangle((cx - 1, cy - 1, cx + 18, cy + 18), fill=KRAKEN_OUTLINE)
        d.rectangle((cx, cy, cx + 17, cy + 17), fill=KRAKEN_SLOT)
        d.line((cx, cy, cx + 17, cy), fill=mid)
        d.line((cx, cy, cx, cy + 17), fill=mid)
        d.line((cx, cy + 17, cx + 17, cy + 17), fill=deep)
        d.line((cx + 17, cy, cx + 17, cy + 17), fill=deep)

    # Purple 'OPEN' button plaque at BOTTOM-LEFT resting on floor tentacle (Jinno reference)
    if spec.bottom_bar:
        cx, cy = slot_cell_origin(0, spec.rows - 1)
        bx0, bx1 = cx + 3, cx + 35
        by0, by1 = cy + 2, cy + 12
        d.rectangle((bx0, by0, bx1, by1), fill=KRAKEN_OUTLINE)
        d.rectangle((bx0 + 1, by0 + 1, bx1 - 1, by1 - 1), fill=LILAC_DEEP)
        d.line((bx0 + 1, by0 + 1, bx1 - 1, by0 + 1), fill=LILAC)
        d.line((bx0 + 1, by1 - 1, bx1 - 1, by1 - 1), fill=rgba("#4C1D95"))
        draw_text_5x5(img, (bx0 + bx1) // 2, by0 + 3, "WARP", fill=WHITE, shadow=KRAKEN_OUTLINE, center=True)

    # Bottom wooden lip joining shelf
    d.line((4, bot - 1, W - 5, bot - 1), fill=WOOD_HI)
    d.line((3, bot, W - 4, bot), fill=WOOD_OUTLINE)

    # Purple metal top rail + centered dark-lilac sign (Kraken Crate style)
    d.rectangle((6, 5, W - 7, 11), fill=KRAKEN_OUTLINE)
    d.line((7, 6, W - 8, 6), fill=METAL_HI)
    d.line((7, 7, W - 8, 7), fill=METAL_MID)
    d.line((7, 8, W - 8, 8), fill=METAL_LO)
    d.line((7, 9, W - 8, 9), fill=METAL_LO)
    d.line((7, 10, W - 8, 10), fill=KRAKEN_OUTLINE)
    for rx in (11, W - 14):
        d.rectangle((rx, 5, rx + 2, 11), fill=METAL_LO)
        d.line((rx, 6, rx, 10), fill=METAL_HI)
    draw_wood_sign(img, W // 2, 2, spec.title, metal=True)


def _draw_vertical_roller(img: Image.Image, x0: int, x1: int, y0: int, y1: int) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle((x0, y0, x1, y1), fill=ROLL_OUTLINE)
    d.rectangle((x0 + 1, y0, x1 - 1, y1), fill=ROLL_MID)
    d.line((x0 + 1, y0, x0 + 1, y1), fill=ROLL_HI)
    d.line((x0 + 2, y0, x0 + 2, y1), fill=ROLL_HI)
    d.line((x1 - 1, y0, x1 - 1, y1), fill=ROLL_LO)
    for sy in range(y0 + 17, y1 - 2, 18):
        d.line((x0 + 1, sy, x1 - 1, sy), fill=PARCH_SHADE)
        d.line((x0 + 1, sy + 1, x1 - 1, sy + 1), fill=ROLL_HI)


def _render_missions(spec: GuiSpec, img: Image.Image, frame: int) -> None:
    """Island Missions vertical scroll (Jinno right panel): standing left/right rollers,
    gold finials atop BOTH posts, small wooden sign hung on the upper-right roller."""
    d = ImageDraw.Draw(img)
    W = PANEL_W
    bot = shelf_png_y(spec.rows)

    d.rectangle((8, 9, W - 9, bot), fill=PARCH_MID)
    d.line((9, 9, W - 10, 9), fill=PARCH_SHADE)
    d.line((9, bot - 1, W - 10, bot - 1), fill=PARCH_SHADE)

    if spec.bottom_bar:
        bar_y = 23 + 18 * (spec.rows - 1) - 1
        d.rectangle((10, bar_y, W - 11, bot - 2), fill=WOOD_OUTLINE)
        d.rectangle((11, bar_y + 1, W - 12, bot - 3), fill=WOOD_MID)
        d.line((11, bar_y + 1, W - 12, bar_y + 1), fill=WOOD_HI)
        d.line((11, bot - 3, W - 12, bot - 3), fill=WOOD_DARK)

    for r in range(spec.rows):
        for c in range(9):
            if spec.bottom_bar and r == spec.rows - 1:
                acc = spec.bar_wells.get((c, r))
            else:
                acc = spec.slot_accents.get((c, r))
            cx, cy = slot_cell_origin(c, r)
            if acc:
                draw_framed_well(d, cx, cy, acc)
            elif spec.bottom_bar and r == spec.rows - 1:
                d.rectangle((cx + 1, cy + 1, cx + 16, cy + 16), fill=WOOD_DEEP)
                d.line((cx + 1, cy + 16, cx + 16, cy + 16), fill=WOOD_DARK)
            else:
                draw_parchment_cell(d, cx, cy)

    for sc in spec.scenes:
        draw_scene_card(img, sc.box, sc.scene, sc.label, sc.label_pos, sc.rim, frame, sc.raised)

    _draw_vertical_roller(img, 3, 9, 7, bot)
    _draw_vertical_roller(img, W - 10, W - 4, 7, bot)
    d.line((3, bot, W - 4, bot), fill=WOOD_OUTLINE)
    d.line((9, bot - 1, W - 10, bot - 1), fill=WOOD_HI)

    draw_gold_ball(img, 2, 1, frame)
    draw_gold_ball(img, W - 11, 1, (frame + 2) % 4)

    # Sign hangs just BELOW the right finial (finial y=1..9; sign y=10..23 ends at cell border,
    # item interiors start at y=24 so zero item pixels are covered).
    tw = text_pixel_width(spec.title)
    pw = max(54, tw + 14)
    cx = (W - 3) - pw // 2 - 1
    draw_wood_sign(img, cx, 10, spec.title)


def draw_walnut_post(img: Image.Image, x0: int, x1: int, y0: int, y1: int, seam_step: int = 18) -> None:
    """Carved mahogany pilaster with walnut outline, warm top-left highlight & plank seams."""
    d = ImageDraw.Draw(img)
    d.rectangle((x0, y0, x1, y1), fill=WALNUT_OUTLINE)
    if x1 - x0 < 3:
        return
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=WALNUT_MID)
    d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=WALNUT_HI)
    d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=WALNUT_DARK)
    d.line((x1 - 2, y0 + 1, x1 - 2, y1 - 1), fill=WALNUT_DARK)
    for sy in range(y0 + seam_step - 1, y1 - 1, seam_step):
        d.line((x0 + 1, sy, x1 - 1, sy), fill=WALNUT_DEEP)
        d.point((x0 + 1, sy + 1), fill=WALNUT_HI)


def draw_merchant_sign(img: Image.Image, cx: int, y0: int, title: str, frame: int = 0) -> None:
    """Arched walnut + brass harbor plaque (row 0 untouched; crest is brass studs, NOT a crown)."""
    d = ImageDraw.Draw(img)
    tw = text_pixel_width(title)
    pw = max(66, tw + 18)
    x0, x1 = cx - pw // 2, cx - pw // 2 + pw
    y1 = y0 + 13
    d.rectangle((x0 + 2, y0, x1 - 2, y1), fill=WALNUT_OUTLINE)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=WALNUT_OUTLINE)
    d.rectangle((x0 + 2, y0 + 1, x1 - 2, y1 - 1), fill=WALNUT_DARK)
    d.rectangle((x0 + 3, y0 + 2, x1 - 3, y1 - 2), fill=WALNUT_MID)
    d.line((x0 + 3, y0 + 1, x1 - 3, y0 + 1), fill=BRASS_MID)
    d.line((x0 + 3, y1 - 1, x1 - 3, y1 - 1), fill=BRASS_LO)
    for nx in (x0 + 3, x1 - 5):
        draw_brass_stud(d, nx, y0 + 5, lit=((nx + frame) % 4 == 0))
    draw_pixel_text(img, cx, y0 + 4, title, top=WHITE, bottom=None, outline=None, shadow=WALNUT_OUTLINE)


def _render_merchant(spec: GuiSpec, img: Image.Image, frame: int) -> None:
    """v4.0 'Merchant Harbor': mahogany arch + brass studs + swallowtail pennants +
    warm nautical-chart tiles + carved walnut/brass button wells + dock rail."""
    d = ImageDraw.Draw(img)
    W = PANEL_W
    bot = shelf_png_y(spec.rows)
    r_last = spec.rows - 1
    bar_y = 23 + 18 * r_last - 1 if spec.bottom_bar else bot + 1

    # Opaque walnut surround + warm chart body (blocks vanilla generic_54 cream & gray title)
    d.rectangle((8, 11, W - 9, bot), fill=WALNUT_DARK)
    d.rectangle((10, 14, W - 11, bot - 1), fill=CHART_FILL)
    d.line((10, 14, W - 11, 14), fill=CHART_WELL_LO)

    # Dock rail along bottom action row (unoccupied cells = carved dark walnut recess)
    if spec.bottom_bar:
        d.rectangle((10, bar_y, W - 11, bot - 2), fill=WALNUT_OUTLINE)
        d.rectangle((11, bar_y + 1, W - 12, bot - 3), fill=WALNUT_MID)
        d.line((11, bar_y + 1, W - 12, bar_y + 1), fill=BRASS_MID)
        d.line((11, bar_y + 2, W - 12, bar_y + 2), fill=WALNUT_HI)
        d.line((11, bot - 3, W - 12, bot - 3), fill=WALNUT_DEEP)
        for sx in range(20, W - 16, 18):
            d.line((sx, bar_y + 3, sx, bot - 4), fill=WALNUT_DARK)

    for r in range(spec.rows):
        for c in range(9):
            cx, cy = slot_cell_origin(c, r)
            acc = spec.slot_accents.get((c, r))
            if acc is None and r == r_last:
                acc = spec.bar_wells.get((c, r))
            if acc:
                draw_merchant_well(d, cx, cy, acc)
            elif spec.bottom_bar and r == r_last:
                d.rectangle((cx, cy, cx + 17, cy + 17), fill=WALNUT_MID)
                d.rectangle((cx + 1, cy + 1, cx + 16, cy + 16), fill=WALNUT_DEEP)
                d.line((cx + 1, cy + 1, cx + 16, cy + 1), fill=WALNUT_OUTLINE)
                d.line((cx + 1, cy + 16, cx + 16, cy + 16), fill=WALNUT_DARK)
            else:
                draw_chart_cell(d, cx, cy, stud=((c + r) % 3 == 0))

    for sc in spec.scenes:
        draw_scene_card(img, sc.box, sc.scene, sc.label, sc.label_pos, sc.rim, frame, sc.raised)

    # Bespoke v4.0 scene art (warps / rtp / AuraSkills / confirm), strictly masked off wells
    if spec.decor:
        draw_panel_decor(
            img, spec.decor, spec.rows, frame,
            occupied=set(spec.slot_accents) | set(spec.bar_wells),
        )

    # Mahogany side pilasters (start y=7 so container corners x=0..2 & 174..175, y=2..15 stay opaque)
    draw_walnut_post(img, 3, 9, 7, bot)
    draw_walnut_post(img, W - 10, W - 4, 7, bot)
    draw_rope_v(d, 9, 15, bot - 3)
    draw_rope_v(d, W - 10, 15, bot - 3)
    for sy in (12, bot - 6):
        draw_brass_stud(d, 5, sy, lit=((sy // 6 + frame) % 4 == 0))
        draw_brass_stud(d, W - 8, sy, lit=((sy // 6 + frame + 2) % 4 == 0))
    d.line((3, bot, W - 4, bot), fill=WALNUT_OUTLINE)
    d.line((4, bot - 1, W - 5, bot - 1), fill=WALNUT_HI)

    # Arched harbor lintel + brass finials + animated crimson & teal swallowtail pennants
    d.rectangle((6, 5, W - 7, 12), fill=WALNUT_OUTLINE)
    d.line((7, 6, W - 8, 6), fill=WALNUT_HI)
    d.rectangle((7, 7, W - 8, 10), fill=WALNUT_MID)
    d.line((7, 11, W - 8, 11), fill=BRASS_LO)
    d.line((7, 12, W - 8, 12), fill=WALNUT_OUTLINE)
    draw_gold_ball(img, 2, 4, frame)
    draw_gold_ball(img, W - 11, 4, (frame + 2) % 4)
    draw_pennant(img, 14, 9, 9, 12, (CRIMSON_HI, CRIMSON_MID, CRIMSON_LO), frame=frame)
    # +1 phase on right pennant yields 4 unique (left, right) tip pairs: (0,1),(1,0),(0,-1),(-1,0)
    draw_pennant(img, W - 23, 9, 9, 12, (TEAL_HI, TEAL_MID, TEAL_LO), frame=(frame + 1) % 4, mirror=True)
    for rx in (27, W - 30):
        draw_brass_stud(d, rx, 7, lit=((rx + frame) % 3 == 0))
    draw_merchant_sign(img, W // 2, 1, spec.title, frame)


def render_gui_frame(spec: GuiSpec, frame: int = 0) -> Image.Image:
    img = Image.new("RGBA", (spec.width, spec.height), TRANSPARENT)
    if spec.theme == "kraken":
        _render_kraken(spec, img, frame)
    elif spec.theme == "missions":
        _render_missions(spec, img, frame)
    elif spec.theme == "merchant":
        _render_merchant(spec, img, frame)
    else:
        _render_scroll(spec, img, frame)
    if spec.overhang_reef:
        # PNG x=176 -> container x=173: strictly outside all 9 slot wells (end at PNG 173).
        img.alpha_composite(draw_reef_overhang(spec.rows, frame), (PANEL_W - 6, 0))
    # Clear everything below chest bottom edge: wooden shelf & cyan player
    # inventory come from generic_54.png so there is zero double-draw seam.
    d = ImageDraw.Draw(img)
    sy = shelf_png_y(spec.rows) + 1
    if sy < spec.height:
        d.rectangle((0, sy, spec.width - 1, spec.height - 1), fill=TRANSPARENT)
    return img


# ---------------------------------------------------------------------------
# Layout catalog (36 layouts: DeluxeMenus live/demos + EconomyShopGUI v7 + Missions + Crates + AuraSkills)
# ---------------------------------------------------------------------------


def _flat(c0: int, r0: int, c1: int, r1: int) -> frozenset[tuple[int, int]]:
    return frozenset((c, r) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1))


def build_layouts() -> dict[str, GuiSpec]:
    layouts: dict[str, GuiSpec] = {}

    # 1. /cipimenu (6 rows) — Captain's Chart Table: native 182px width (flush with vanilla
    #    inventory; NO right overhang), NO floating collage cards, NO invisible click overlays.
    #    Every button is a real single-slot item on a mirror-symmetric 4-3-4-3 rhythm + dock rail;
    #    continuous muted sea-chart art sits underneath and is hard-masked away from all wells.
    layouts["menu_main"] = GuiSpec(
        key="menu_main",
        rows=6,
        title="CIPI SMP",
        theme="merchant",
        bottom_bar=True,
        decor="captain_hub",
        slot_accents={
            # Row 1: Jelajah & progres (10 Warps, 12 RTP, 14 Aura Skills, 16 Crates)
            (1, 1): "gold", (3, 1): "gold", (5, 1): "gold", (7, 1): "gold",
            # Row 2: Ekonomi & store (20 Pasar, 22 Cipi Store, 24 Spawner)
            (2, 2): "gold", (4, 2): "gold", (6, 2): "gold",
            # Row 3: Komunitas & bantuan (28 Vote, 30 Panduan, 32 Aturan, 34 Discord)
            (1, 3): "gold", (3, 3): "gold", (5, 3): "gold", (7, 3): "gold",
            # Row 4: Akun & preferensi (38 Profil, 40 Pengaturan, 42 Shards) — quiet slate bevel
            (2, 4): "slate", (4, 4): "slate", (6, 4): "slate",
        },
        bar_wells={(0, 5): "gold", (8, 5): "rose"},  # 45 Dompet, center anchor medallion, 53 Tutup
    )

    # 2. Sub-menu (4 rows) — Island Missions parchment grid + bottom bar
    layouts["menu_sub"] = GuiSpec(
        key="menu_sub",
        rows=4,
        title="NAVIGASI CIPI",
        theme="scroll",
        bottom_bar=True,
        bar_wells={(0, 3): "gold", (4, 3): "sky", (8, 3): "rose"},
    )

    # 3. Store (4 rows) — 3 illustrated product cards + buy wells + bottom bar
    layouts["menu_store"] = GuiSpec(
        key="menu_store",
        rows=4,
        title="CIPI STORE",
        theme="scroll",
        bottom_bar=True,
        flat_slots=_flat(0, 0, 8, 1),
        scenes=(
            SceneCard((12, 19, 63, 55), "ranks", "RANKS", "bottom", "pink"),
            SceneCard((66, 19, 117, 55), "keys", "KEYS", "bottom", "gold"),
            SceneCard((120, 19, 171, 55), "spawner", "SPAWNER", "bottom", "lilac"),
        ),
        slot_accents={(1, 2): "pink", (4, 2): "gold", (7, 2): "lilac"},
        bar_wells={(0, 3): "gold", (4, 3): "lilac", (8, 3): "rose"},
        overhang_reef=True,
    )

    # 4. EconomyShopGUI /shop main menu. ESGUI 'main-menu.gui-rows: N' = N CONTENT rows + 1 nav row:
    #    live main-menu.gui-rows: 3 -> 27 section slots + 9 nav slots = 36 total (4 rows) -> shop_sections;
    #    main-menu.gui-rows: 2 -> 18 section slots + 9 nav slots = 27 total (3 rows) -> shop_sections_3.
    layouts["shop_sections"] = GuiSpec(
        key="shop_sections",
        rows=4,
        title="MERCHANT HARBOR",
        theme="merchant",
        decor="shop_home",
        bottom_bar=True,
        # Live main-menu: 7 sections at 1-indexed slots 11..17 -> row 1 cols 1..7;
        # main-menu-nav-bar keys 1,3,5,7,9 -> bottom row cols 0,2,4,6,8.
        slot_accents={(c, 1): ("gold" if c == 4 else "sky") for c in range(1, 8)},
        bar_wells={(0, 3): "gold", (2, 3): "slate", (4, 3): "rose", (6, 3): "gold", (8, 3): "rose"},
    )
    layouts["shop_sections_3"] = GuiSpec(
        key="shop_sections_3",
        rows=3,
        title="MERCHANT HARBOR",
        theme="merchant",
        decor="shop_home",
        bottom_bar=True,
        slot_accents={(c, 1): ("gold" if c == 4 else "sky") for c in range(1, 8)},
        bar_wells={(0, 2): "gold", (2, 2): "slate", (4, 2): "rose", (6, 2): "gold", (8, 2): "rose"},
    )

    # 5a. EconomyShopGUI live category pages: pages.*.gui-rows = CONTENT rows + 1 nav row.
    # gui-rows: 2 -> 18 content + 9 nav = 27 total (3 rows: products row 1 cols 1..7, nav row 2)
    layouts["shop_category_3"] = GuiSpec(
        key="shop_category_3",
        rows=3,
        title="MERCHANT HARBOR",
        theme="merchant",
        bottom_bar=True,
        slot_accents={(c, 1): ("gold" if c == 4 else "mint") for c in range(1, 8)},
        bar_wells={(0, 2): "gold", (2, 2): "sky", (4, 2): "gold", (6, 2): "sky", (8, 2): "pink"},
    )
    # Live categories (all 6 + Test) use gui-rows: 3 -> 27 content + 9 nav = 36 total (4 rows)
    layouts["shop_category_4"] = GuiSpec(
        key="shop_category_4",
        rows=4,
        title="MERCHANT HARBOR",
        theme="merchant",
        bottom_bar=True,
        slot_accents={(c, 1): ("gold" if c == 4 else "mint") for c in range(1, 8)},
        bar_wells={(0, 3): "gold", (2, 3): "sky", (4, 3): "gold", (6, 3): "sky", (8, 3): "pink"},
    )

    # 5b. EconomyShopGUI dense product page (6 rows: 45 warm chart tiles + mahogany nav rail)
    layouts["shop_section"] = GuiSpec(
        key="shop_section",
        rows=6,
        title="MERCHANT HARBOR",
        theme="merchant",
        bottom_bar=True,
        # Matches live EconomyShopGUI shops-nav-bar (1-indexed slots 1..9 -> cols 0..8):
        # col0 saldo, col2 prev, col4 back, col6 next, col8 shop info
        bar_wells={(0, 5): "gold", (2, 5): "sky", (4, 5): "gold", (6, 5): "sky", (8, 5): "pink"},
    )

    # 5c. EconomyShopGUI /sellgui (6 rows: rows 0..4 player sell area, shulker info at bottom col 4)
    layouts["sellgui"] = GuiSpec(
        key="sellgui",
        rows=6,
        title="JUAL DI DERMAGA",
        theme="merchant",
        bottom_bar=True,
        bar_wells={(4, 5): "rose"},
    )

    # 6. Buy/Sell/Buy-Stacks confirmation (3 rows — EXACT live 0-indexed buy-screen/sell-screen
    # slots + 1-indexed transaction-screens-nav-bar on bottom row):
    #   slot 4 (col4,row0)  : OPEN_BUY_STACKS / SELL_ALL / BACK
    #   slots 9,10,11       : -32, -16, -1 (pink candles, stack-size kept!)
    #   slot 13 (col4,row1) : selected item
    #   slots 15,16,17      : +1, +8, +16 (lime candles, stack-size kept!)
    #   slot 21 (nav 4)     : BACK | slot 22 (nav 5): TOGGLE_MODE | slot 23: CONFIRM_TRANSACTION
    layouts["confirm"] = GuiSpec(
        key="confirm",
        rows=3,
        title="TIMBANGAN NIAGA",
        theme="merchant",
        decor="confirm",
        bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (0, 1): "rose", (1, 1): "rose", (2, 1): "rose",
            (4, 1): "sky",
            (6, 1): "mint", (7, 1): "mint", (8, 1): "mint",
        },
        bar_wells={(3, 2): "rose", (4, 2): "sky", (5, 2): "mint"},
    )

    # 7. Kraken Crate (3 rows / size 27) — dark panel + animated bubbles; WARP -> warp crates
    layouts["menu_crate"] = GuiSpec(
        key="menu_crate",
        rows=3,
        title="CIPI CRATES",
        theme="kraken",
        bottom_bar=True,
        slot_accents={
            (4, 1): "gold", (2, 1): "lilac", (6, 1): "lilac",
            (6, 2): "sky", (8, 2): "rose",
        },
    )

    # 8. Island Missions vertical scroll (Jinno right panel: 4 & 6 rows)
    layouts["missions"] = GuiSpec(
        key="missions",
        rows=4,
        title="MISSIONS",
        theme="missions",
        bottom_bar=True,
        bar_wells={(0, 3): "gold", (4, 3): "mint", (8, 3): "rose"},
    )
    layouts["missions_6"] = GuiSpec(
        key="missions_6",
        rows=6,
        title="MISSIONS",
        theme="missions",
        bottom_bar=True,
        bar_wells={(0, 5): "gold", (2, 5): "sky", (4, 5): "mint", (6, 5): "sky", (8, 5): "rose"},
        overhang_reef=True,
    )

    # 9. Live CipiSMP DeluxeMenus panels — slot wells match the exact live YAML slots 1:1
    layouts["menu_rtp"] = GuiSpec(
        key="menu_rtp", rows=3, title="GERBANG DIMENSI", theme="merchant", decor="rtp", bottom_bar=True,
        slot_accents={(4, 0): "gold", (2, 1): "rose", (4, 1): "mint", (6, 1): "lilac"},
        bar_wells={(4, 2): "sky"},
    )
    layouts["menu_warps"] = GuiSpec(
        key="menu_warps", rows=3, title="PETA PELABUHAN", theme="merchant", decor="warps", bottom_bar=True,
        slot_accents={(4, 0): "gold", (1, 1): "gold", (3, 1): "rose", (5, 1): "sky", (7, 1): "lilac"},
        bar_wells={(4, 2): "rose"},
    )
    layouts["menu_rules"] = GuiSpec(
        key="menu_rules", rows=3, title="PERATURAN", bottom_bar=True,
        slot_accents={(4, 0): "rose", (2, 1): "mint", (4, 1): "gold", (6, 1): "sky"},
        bar_wells={(4, 2): "rose"},
    )
    layouts["menu_settings"] = GuiSpec(
        key="menu_settings", rows=3, title="PENGATURAN", bottom_bar=True,
        slot_accents={(4, 0): "sky", (2, 1): "gold", (3, 1): "mint", (4, 1): "sky", (5, 1): "lilac", (6, 1): "gold"},
        bar_wells={(4, 2): "rose"},
    )
    layouts["menu_socials"] = GuiSpec(
        key="menu_socials", rows=3, title="SOSIAL & STORE", bottom_bar=True,
        slot_accents={(4, 0): "sky", (2, 1): "sky", (6, 1): "gold"},
        bar_wells={(4, 2): "rose"},
    )
    layouts["menu_vote"] = GuiSpec(
        key="menu_vote", rows=3, title="VOTE HARIAN", bottom_bar=True,
        slot_accents={(4, 0): "gold", (4, 1): "gold"},
        bar_wells={(4, 2): "rose"},
    )
    layouts["menu_guide"] = GuiSpec(
        key="menu_guide", rows=4, title="PANDUAN SERVER", bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (3, 1): "sky", (4, 1): "mint", (5, 1): "sky",
            (3, 2): "rose", (4, 2): "gold", (5, 2): "mint",
        },
        bar_wells={(4, 3): "rose"},
    )
    layouts["menu_stats"] = GuiSpec(
        key="menu_stats", rows=4, title="STATISTIK", bottom_bar=True,
        slot_accents={
            (4, 0): "sky",
            (3, 1): "gold", (4, 1): "rose", (5, 1): "mint",
            (2, 2): "gold", (3, 2): "lilac", (4, 2): "rose", (5, 2): "slate", (6, 2): "sky",
        },
        bar_wells={(4, 3): "rose"},
    )
    layouts["menu_shopkey"] = GuiSpec(
        key="menu_shopkey", rows=5, title="KEY HARBOR", theme="merchant", bottom_bar=True,
        slot_accents={
            (4, 0): "lilac",
            **{c_1: "sky" for c_1 in ((c, 1) for c in range(2, 7))},
            (2, 2): "mint", (3, 2): "rose", (4, 2): "gold", (5, 2): "sky", (6, 2): "lilac",
            **{c_3: "gold" for c_3 in ((c, 3) for c in range(2, 7))},
        },
        bar_wells={(4, 4): "rose"},
    )
    layouts["menu_shopneth"] = GuiSpec(
        key="menu_shopneth", rows=6, title="NETHERITE FORGE", theme="merchant", bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (2, 1): "lilac", (3, 1): "lilac", (4, 1): "pink", (5, 1): "lilac", (6, 1): "lilac",
            (4, 2): "slate",
            (1, 3): "lilac", (2, 3): "lilac", (3, 3): "lilac", (4, 3): "pink", (5, 3): "lilac", (6, 3): "lilac",
        },
        bar_wells={(4, 5): "rose"},
    )
    layouts["menu_shopspawner"] = GuiSpec(
        key="menu_shopspawner", rows=6, title="SPAWNER DOCK", theme="merchant", bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (0, 1): "slate", (0, 2): "slate", (0, 3): "slate",
            **{k: "mint" for k in ((c, 1) for c in range(1, 8))},
            **{k: "sky" for k in ((c, 2) for c in range(1, 8))},
            **{k: "lilac" for k in ((c, 3) for c in range(1, 8))},
            (4, 4): "pink",
        },
        bar_wells={(4, 5): "rose"},
    )

    # 9b. AuraSkills (Slate) — exact default slot maps + native item_model on nav buttons.
    # /skills (45): your_skills 0, stats 8; combat 11..14, gathering 20..24, mystic 28..33; close 44;
    # optional hub-back added by patcher at slot 36 (4,0) -> 'cipimenu'.
    layouts["aura_skills"] = GuiSpec(
        key="aura_skills",
        rows=5,
        title="AURA SKILLS",
        theme="merchant",
        decor="skills",
        bottom_bar=True,
        flat_slots=_flat(0, 1, 8, 3),
        slot_accents={
            (0, 0): "sky", (8, 0): "lilac",
            **{(c, 1): "rose" for c in range(2, 6)},
            **{(c, 2): "mint" for c in range(2, 7)},
            **{(c, 3): "lilac" for c in range(1, 7)},
        },
        bar_wells={(0, 4): "gold", (8, 4): "rose"},
    )
    # AuraSkills /stats internal menu (36): skull 13, back 27; upper_left 12,11,10; upper_right 14,15,16; lower 21,22,23
    layouts["aura_stats"] = GuiSpec(
        key="aura_stats",
        rows=4,
        title="STAT AURA",
        theme="merchant",
        decor="stats_aura",
        bottom_bar=True,
        flat_slots=_flat(0, 1, 8, 2),
        slot_accents={
            (4, 1): "gold",
            (3, 1): "rose", (2, 1): "rose", (1, 1): "gold",
            (5, 1): "mint", (6, 1): "sky", (7, 1): "lilac",
            (3, 2): "mint", (4, 2): "sky", (5, 2): "slate",
        },
        bar_wells={(0, 3): "rose"},
    )
    # AuraSkills level_progression (54): top rail 0..4, 24-node S-track, bottom rail 45,46,52,53
    layouts["aura_progression"] = GuiSpec(
        key="aura_progression",
        rows=6,
        title="PETA LEVEL AURA",
        theme="merchant",
        decor="progression",
        bottom_bar=True,
        flat_slots=_flat(0, 1, 8, 4),
        slot_accents={
            (0, 0): "sky", (1, 0): "gold", (2, 0): "mint", (3, 0): "rose", (4, 0): "gold",
        },
        bar_wells={(0, 5): "rose", (1, 5): "rose", (7, 5): "sky", (8, 5): "sky"},
    )
    # AuraSkills abilities (36): back 27, passives 11..15 (2..6,1), mana ability 22 (4,2)
    layouts["aura_abilities"] = GuiSpec(
        key="aura_abilities",
        rows=4,
        title="KEMAMPUAN AURA",
        theme="merchant",
        decor="abilities",
        bottom_bar=True,
        flat_slots=_flat(0, 1, 8, 2),
        slot_accents={**{(c, 1): "sky" for c in range(2, 7)}, (4, 2): "lilac"},
        bar_wells={(0, 3): "rose"},
    )
    # AuraSkills sources (54): grid (1..8, 1..4) capped 28/page; back 45, prev 48, sorter 49, next 50
    layouts["aura_sources"] = GuiSpec(
        key="aura_sources",
        rows=6,
        title="SUMBER XP AURA",
        theme="merchant",
        decor="sources",
        bottom_bar=True,
        flat_slots=_flat(0, 0, 8, 4),
        bar_wells={(0, 5): "rose", (3, 5): "sky", (4, 5): "gold", (5, 5): "sky"},
    )
    # AuraSkills stat_info (54): stat (8,0), traits (8,1..5), modifiers (1..6, 1..4), back (0,5), divider col 7
    layouts["aura_stat_info"] = GuiSpec(
        key="aura_stat_info",
        rows=6,
        title="RINCIAN STAT",
        theme="merchant",
        decor="stat_info",
        bottom_bar=True,
        flat_slots=_flat(0, 0, 7, 5),
        slot_accents={(8, 0): "gold", **{(8, r): ("sky" if r % 2 else "lilac") for r in range(1, 6)}},
        bar_wells={(0, 5): "rose"},
    )

    # 10. Generic parchment grids 1..6 rows (uniform Island Missions tiles, zero slot assumptions)
    for rows in (1, 2, 3, 4, 5, 6):
        layouts[f"generic_{rows}"] = GuiSpec(
            key=f"generic_{rows}",
            rows=rows,
            title="CIPI SMP",
            theme="scroll",
            bottom_bar=False,
        )
    return layouts


# ---------------------------------------------------------------------------
# Vanilla container reskins (Java + CraftEngine BedrockGuiGenerator)
# ---------------------------------------------------------------------------


def render_generic_54() -> Image.Image:
    """256x256 replacement for assets/minecraft/textures/gui/container/generic_54.png.

    Top 0..125: default parchment/wood chest for any uncustomized chest size 1..6
    (shelf drawn above every split = 17 + 18*rows). Bottom 126..221: shared wooden
    shelf + cyan water-glass 9x3 player inventory + glowing cyan hotbar tray.
    """
    img = Image.new("RGBA", (256, 256), TRANSPARENT)
    d = ImageDraw.Draw(img)
    W = 176
    # --- Top default chest area (0..125) ---
    d.rectangle((0, 0, W - 1, 125), fill=PARCH_MID)
    # Top edge: roller + finials so vanilla chests also match
    d.rectangle((0, 0, W - 1, 4), fill=ROLL_OUTLINE)
    d.line((1, 1, W - 2, 1), fill=ROLL_HI)
    d.line((1, 2, W - 2, 2), fill=ROLL_MID)
    d.line((1, 3, W - 2, 3), fill=ROLL_LO)
    # Side wooden posts
    draw_wood_post(img, 0, 6, 0, 125)
    draw_wood_post(img, W - 7, W - 1, 0, 125)
    # Quilted slot grid for all 6 possible rows (each chest height crops it)
    for r in range(6):
        for c in range(9):
            draw_parchment_cell(d, 7 + 18 * c, 17 + 18 * r)
    # Bottom lip right above each possible split (single shelf comes from 126..130)
    for rows in range(1, 7):
        split = 17 + 18 * rows
        if split <= 125:
            d.rectangle((7, split - 2, W - 8, split - 1), fill=WOOD_HI)
            d.line((0, split - 1, W - 1, split - 1), fill=WOOD_OUTLINE)
            d.line((0, split, W - 1, split), fill=TRANSPARENT)

    # --- Shared player inventory + hotbar (126..221) ---
    # Wooden shelf (5px: 126..130) aligns with custom title glyphs at PNG 18*rows+22
    d.rectangle((0, 126, W - 1, 221), fill=WOOD_MID)
    draw_wood_shelf(d, 0, W - 1, 126, height=5)
    # Warm wooden gap band (131..139) behind where vanilla 'Inventory' label used to be
    d.rectangle((7, 131, W - 8, 139), fill=WOOD_MID)
    d.line((7, 131, W - 8, 131), fill=WOOD_DEEP)
    d.line((7, 132, W - 8, 132), fill=WOOD_DARK)
    d.line((7, 138, W - 8, 138), fill=WOOD_HI)
    # Side wooden posts flanking cyan grid
    draw_wood_post(img, 0, 6, 131, 195)
    draw_wood_post(img, W - 7, W - 1, 131, 195)
    # Cyan water-glass 9x3 inventory cells: item rect = (8+18c, 141+18r)
    d.rectangle((6, 139, W - 7, 195), fill=AQUA_OUTLINE)
    for r in range(3):
        for c in range(9):
            draw_aqua_cell(d, 7 + 18 * c, 140 + 18 * r, hotbar=False, variant=c + r * 2)
    # Glowing cyan hotbar tray: item rect = (8+18c, 199); overhangs posts slightly
    chamfer_rect(d, 0, 196, W - 1, 219, 2, AQUA_OUTLINE)
    chamfer_rect(d, 1, 197, W - 2, 218, 1, AQUA_TRAY)
    d.line((3, 197, W - 4, 197), fill=AQUA_HI)
    d.line((3, 218, W - 4, 218), fill=AQUA_HI)
    for c in range(9):
        draw_aqua_cell(d, 7 + 18 * c, 198, hotbar=True, variant=c + 1)
    # Fully clear below tray & chamfered corners (no stray wood pixels!)
    d.rectangle((0, 220, 255, 255), fill=TRANSPARENT)
    for nx, ny in ((0, 218), (1, 218), (0, 219), (1, 219), (W - 1, 218), (W - 2, 218), (W - 1, 219), (W - 2, 219)):
        img.putpixel((nx, ny), TRANSPARENT)
    return img


def crop_generic_54(gen: Image.Image, rows: int) -> Image.Image:
    """Exact crop Java ChestScreen & CE BedrockGuiGenerator produce for `rows`."""
    split = 17 + 18 * rows
    out = Image.new("RGBA", (176, 114 + 18 * rows), TRANSPARENT)
    out.paste(gen.crop((0, 0, 176, split)), (0, 0))
    out.paste(gen.crop((0, 126, 176, 222)), (0, split))
    return out


def render_survival_inventory() -> Image.Image:
    """256x256 replacement for assets/minecraft/textures/gui/container/inventory.png."""
    img = Image.new("RGBA", (256, 256), TRANSPARENT)
    d = ImageDraw.Draw(img)
    W, H = 176, 166
    d.rectangle((0, 0, W - 1, H - 1), fill=PARCH_MID)
    # Top roller + wood frame
    d.rectangle((0, 0, W - 1, 4), fill=ROLL_OUTLINE)
    d.line((1, 1, W - 2, 1), fill=ROLL_HI)
    d.line((1, 2, W - 2, 2), fill=ROLL_MID)
    d.line((1, 3, W - 2, 3), fill=ROLL_LO)
    draw_wood_post(img, 0, 5, 0, 78)
    draw_wood_post(img, W - 6, W - 1, 0, 78)
    # Player doll alcove (x=26..74, y=8..74): recessed warm parchment
    d.rectangle((25, 7, 75, 75), fill=PARCH_GRID)
    d.rectangle((26, 8, 74, 74), fill=rgba("#E8D5A4"))
    # Armor, crafting, result, offhand slots (parchment cells at item-1)
    for i in range(4):
        draw_parchment_cell(d, 7, 7 + 18 * i)
    for cx, cy in ((97, 17), (115, 17), (97, 35), (115, 35)):
        draw_parchment_cell(d, cx, cy)
    draw_framed_well(d, 153, 27, "gold")
    draw_parchment_cell(d, 79, 61)
    # Crisp 2px wooden crafting arrow
    for k in range(7):
        d.point((137 + k, 25 + k), fill=WOOD_DARK)
        d.point((138 + k, 25 + k), fill=WOOD_MID)
        d.point((137 + k, 37 - k), fill=WOOD_DARK)
        d.point((138 + k, 37 - k), fill=WOOD_MID)
    # Wooden shelf above main inventory (y=77..81)
    draw_wood_shelf(d, 0, W - 1, 77, height=5)
    # Wooden band + cyan 9x3 main inventory (items at 8+18c, 84+18r)
    d.rectangle((0, 82, W - 1, 138), fill=WOOD_MID)
    draw_wood_post(img, 0, 5, 82, 139)
    draw_wood_post(img, W - 6, W - 1, 82, 139)
    d.rectangle((6, 82, W - 7, 139), fill=AQUA_OUTLINE)
    for r in range(3):
        for c in range(9):
            draw_aqua_cell(d, 7 + 18 * c, 83 + 18 * r, hotbar=False, variant=c + r * 2)
    # Glowing cyan hotbar tray (items at 8+18c, 142)
    chamfer_rect(d, 0, 139, W - 1, H - 1, 2, AQUA_OUTLINE)
    chamfer_rect(d, 1, 140, W - 2, H - 2, 1, AQUA_TRAY)
    d.line((3, 140, W - 4, 140), fill=AQUA_HI)
    d.line((3, H - 2, W - 4, H - 2), fill=AQUA_HI)
    for c in range(9):
        draw_aqua_cell(d, 7 + 18 * c, 141, hotbar=True, variant=c + 1)
    # Clean chamfered bottom corners (cut=2 triangle)
    for nx, ny in ((0, H - 2), (0, H - 1), (1, H - 1), (W - 1, H - 2), (W - 1, H - 1), (W - 2, H - 1)):
        img.putpixel((nx, ny), TRANSPARENT)
    return img


def _draw_standard_lower_inventory(img: Image.Image) -> None:
    """Shared 176x166 lower half (shelf y=77, inv items y=84+18r, hotbar items y=142)."""
    d = ImageDraw.Draw(img)
    W, H = 176, 166
    draw_wood_shelf(d, 0, W - 1, 77, height=5)
    d.rectangle((0, 82, W - 1, 138), fill=WOOD_MID)
    draw_wood_post(img, 0, 5, 82, 139)
    draw_wood_post(img, W - 6, W - 1, 82, 139)
    d.rectangle((6, 82, W - 7, 139), fill=AQUA_OUTLINE)
    for r in range(3):
        for c in range(9):
            draw_aqua_cell(d, 7 + 18 * c, 83 + 18 * r, hotbar=False, variant=c + r * 2)
    chamfer_rect(d, 0, 139, W - 1, H - 1, 2, AQUA_OUTLINE)
    chamfer_rect(d, 1, 140, W - 2, H - 2, 1, AQUA_TRAY)
    d.line((3, 140, W - 4, 140), fill=AQUA_HI)
    d.line((3, H - 2, W - 4, H - 2), fill=AQUA_HI)
    for c in range(9):
        draw_aqua_cell(d, 7 + 18 * c, 141, hotbar=True, variant=c + 1)
    for nx, ny in ((0, H - 2), (0, H - 1), (1, H - 1), (W - 1, H - 2), (W - 1, H - 1), (W - 2, H - 1)):
        img.putpixel((nx, ny), TRANSPARENT)


def _draw_standard_upper_panel(img: Image.Image) -> ImageDraw.ImageDraw:
    d = ImageDraw.Draw(img)
    W = 176
    d.rectangle((0, 0, W - 1, 76), fill=PARCH_MID)
    d.rectangle((0, 0, W - 1, 4), fill=ROLL_OUTLINE)
    d.line((1, 1, W - 2, 1), fill=ROLL_HI)
    d.line((1, 2, W - 2, 2), fill=ROLL_MID)
    d.line((1, 3, W - 2, 3), fill=ROLL_LO)
    draw_wood_post(img, 0, 5, 0, 76)
    draw_wood_post(img, W - 6, W - 1, 0, 76)
    d.rectangle((6, 5, W - 7, 15), fill=WALNUT_DARK)
    d.line((7, 15, W - 8, 15), fill=BRASS_LO)
    return d


def render_crafting_table() -> Image.Image:
    """256x256 warm nautical reskin for container/crafting_table.png (exact vanilla slot UVs)."""
    img = Image.new("RGBA", (256, 256), TRANSPARENT)
    d = _draw_standard_upper_panel(img)
    # 3x3 crafting grid: item rect (30+18c, 17+18r) -> cell (29+18c, 16+18r)
    for r in range(3):
        for c in range(3):
            draw_parchment_cell(d, 29 + 18 * c, 16 + 18 * r)
    # Output well: item rect (124, 35) -> cell (123, 34) with outer walnut/brass bracket
    d.rectangle((120, 31, 144, 55), fill=WALNUT_OUTLINE)
    d.rectangle((121, 32, 143, 54), fill=WALNUT_MID)
    draw_merchant_well(d, 123, 34, "gold")
    # Brass crafting arrow x=90..112, y=35
    d.line((91, 35, 106, 35), fill=WALNUT_OUTLINE)
    d.line((91, 34, 105, 34), fill=BRASS_MID)
    d.line((91, 36, 105, 36), fill=BRASS_LO)
    for k in range(5):
        d.point((106 + k, 31 + k), fill=WALNUT_OUTLINE)
        d.point((106 + k, 39 - k), fill=WALNUT_OUTLINE)
        if k < 4:
            d.point((106 + k, 32 + k), fill=BRASS_MID)
            d.point((106 + k, 38 - k), fill=BRASS_MID)
    # Left margin miniature knotwork compass
    draw_rope_v(d, 16, 20, 66)
    draw_brass_stud(d, 14, 18, lit=True)
    draw_brass_stud(d, 14, 65, lit=False)
    _draw_standard_lower_inventory(img)
    return img


def render_furnace_container(kind: str = "furnace") -> Image.Image:
    """256x256 warm reskin for furnace / blast_furnace / smoker (identical vanilla slot UVs:
    input item (56,17), fuel item (56,53), output item (116,35))."""
    img = Image.new("RGBA", (256, 256), TRANSPARENT)
    d = _draw_standard_upper_panel(img)
    acc = {"furnace": "gold", "blast_furnace": "rose", "smoker": "mint"}.get(kind, "gold")
    draw_framed_well(d, 55, 16, "sky")    # input (56,17)
    draw_framed_well(d, 55, 52, acc)      # fuel (56,53)
    d.rectangle((113, 32, 137, 56), fill=WALNUT_OUTLINE)
    d.rectangle((114, 33, 136, 55), fill=WALNUT_MID)
    draw_merchant_well(d, 115, 34, acc)   # output (116,35)
    # Flame gauge recess under input (vanilla flame icon ~ x=56..70, y=36..50)
    d.rectangle((55, 36, 71, 50), fill=WALNUT_DEEP)
    for fx in range(57, 70, 3):
        fh = 5 + (fx % 5)
        d.line((fx, 49, fx, 49 - fh), fill=BRASS_MID if fx % 2 else CRIMSON_MID)
    # Progress arrow recess (x=79..105, y=34..42)
    d.rectangle((78, 33, 107, 42), fill=WALNUT_DEEP)
    d.line((80, 37, 101, 37), fill=BRASS_LO)
    d.line((80, 36, 99, 36), fill=BRASS_MID)
    d.point((102, 35), fill=BRASS_MID); d.point((103, 36), fill=BRASS_HI)
    d.point((103, 38), fill=BRASS_MID); d.point((102, 39), fill=BRASS_LO)
    _draw_standard_lower_inventory(img)
    return img


# ---------------------------------------------------------------------------
# Animated 16x16 GUI item icons (flat ramps + 1px hard outline, alpha 0/255)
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
    "pearl": ItemSpec("pearl", "heart_of_the_sea", "&#F472B6&lᴄɪᴘɪ ꜱᴛᴏʀᴇ", ("&#64748BRank, key & perk eksklusif", "", "&#D97706Klik untuk membuka!")),
    "compass": ItemSpec("compass", "compass", "&#0284C7&lᴡᴀʀᴘꜱ & ᴛᴇʟᴇᴘᴏʀᴛ", ("&#64748BJelajahi dunia CipiSMP", "", "&#D97706Klik untuk memilih lokasi!")),
    "rtp": ItemSpec("rtp", "ender_pearl", "&#0F766E&lʀᴀɴᴅᴏᴍ ᴛᴇʟᴇᴘᴏʀᴛ", ("&#64748BCari lokasi survival baru", "", "&#0F766EKlik untuk teleport!")),
    "crate": ItemSpec("crate", "barrel", "&#D97706&lᴄʀᴀᴛᴇꜱ & ᴋᴇʏꜱ", ("&#64748BBuka peti harta laut", "", "&#D97706Klik untuk melihat crate!")),
    "key": ItemSpec("key", "tripwire_hook", "&#D97706&lᴋᴜɴᴄɪ ɴᴀᴜᴛɪᴄᴀʟ", ("&#64748BKunci spesial CipiSMP", "", "&#D97706Klik untuk membeli!")),
    "nether": ItemSpec("nether", "magma_cream", "&#E11D48&lɴᴇᴛʜᴇʀ ꜱʜᴏᴘ", ("&#64748BBarang langka dari Nether", "", "&#D97706Klik untuk belanja!")),
    "spawner": ItemSpec("spawner", "iron_bars", "&#7C3AED&lꜱᴘᴀᴡɴᴇʀ ꜱʜᴏᴘ", ("&#64748BSpawner mob & farm otomatis", "", "&#D97706Klik untuk belanja!")),
    "vote": ItemSpec("vote", "nether_star", "&#D97706&lᴠᴏᴛᴇ ʀᴇᴡᴀʀᴅꜱ", ("&#64748BDukung server & dapatkan hadiah", "", "&#D97706Klik untuk link vote!")),
    "discord": ItemSpec("discord", "feather", "&#0284C7&lᴅɪꜱᴄᴏʀᴅ ᴄɪᴘɪ", ("&#64748BGabung komunitas & giveaway", "", "&#0284C7Klik untuk undangan!")),
    "coin": ItemSpec("coin", "gold_ingot", "&#D97706&lʙᴀʟᴀɴᴄᴇ", ("&#64748BSaldo: &#D97706$%vault_eco_balance_formatted%",)),
    "shard": ItemSpec("shard", "amethyst_shard", "&#7C3AED&lꜱʜᴀʀᴅꜱ", ("&#64748BKumpulkan & tukar shards",)),
    "profile": ItemSpec("profile", "golden_helmet", "&#334155&lᴘʀᴏꜰɪʟ ᴘᴇʟᴀʏᴀʀ", ("&#64748BPemain: &#334155%player_name%", "&#64748BRank: %luckperms_prefix%")),
    "shop": ItemSpec("shop", "emerald", "&#0F766E&lꜱᴇʀᴠᴇʀ ꜱʜᴏᴘ", ("&#64748BBeli & jual kebutuhan survival", "", "&#0F766EKlik untuk belanja!")),
    "next": ItemSpec("next", "arrow", "&#0284C7&lʜᴀʟᴀᴍᴀɴ ʙᴇʀɪᴋᴜᴛ", ("&#64748BKlik untuk lanjut",)),
    "prev": ItemSpec("prev", "arrow", "&#0284C7&lʜᴀʟᴀᴍᴀɴ ꜱᴇʙᴇʟᴜᴍɴʏᴀ", ("&#64748BKlik untuk kembali",)),
    "next_off": ItemSpec("next_off", "arrow", "&#94A3B8ʜᴀʟᴀᴍᴀɴ ᴀᴋʜɪʀ", (), animated=False),
    "prev_off": ItemSpec("prev_off", "arrow", "&#94A3B8ʜᴀʟᴀᴍᴀɴ ᴘᴇʀᴛᴀᴍᴀ", (), animated=False),
    "back": ItemSpec("back", "spectral_arrow", "&#D97706&lᴋᴇᴍʙᴀʟɪ", ("&#64748BKembali ke menu sebelumnya",)),
    "close": ItemSpec("close", "barrier", "&#E11D48&lᴛᴜᴛᴜᴘ", ("&#64748BTutup menu ini",)),
    "confirm_yes": ItemSpec("confirm_yes", "lime_dye", "&#0F766E&lᴋᴏɴꜰɪʀᴍᴀꜱɪ", ("&#64748BKlik untuk setuju",)),
    "confirm_no": ItemSpec("confirm_no", "red_dye", "&#E11D48&lʙᴀᴛᴀʟ", ("&#64748BKlik untuk batal",)),
    "filler": ItemSpec("filler", "gray_stained_glass_pane", " ", (), animated=False, hidden_tooltip=True),
    "wave_filler": ItemSpec("wave_filler", "blue_stained_glass_pane", " ", (), animated=True, hidden_tooltip=True),
    "book": ItemSpec("book", "written_book", "&#D97706&lʙᴜᴋᴜ ᴘᴀɴᴅᴜᴀɴ", ("&#64748BPeraturan, panduan & info hadiah",)),
    "settings": ItemSpec("settings", "comparator", "&#0284C7&lᴘᴇɴɢᴀᴛᴜʀᴀɴ", ("&#64748BUbah preferensi akun kamu",)),
    "sword": ItemSpec("sword", "netherite_sword", "&#E11D48&lᴘᴠᴘ & ᴛᴇᴍᴘᴜʀ", ("&#64748BArena duel & statistik kill",)),
    "bed": ItemSpec("bed", "light_blue_bed", "&#0284C7&lᴀꜰᴋ ᴢᴏɴᴇ", ("&#64748BIstirahat aman sambil AFK",)),
    "trophy": ItemSpec("trophy", "bell", "&#D97706&lʟᴇᴀᴅᴇʀʙᴏᴀʀᴅ", ("&#64748BPeringkat & rank teratas",)),
    "heart": ItemSpec("heart", "red_dye", "&#E11D48&lʜᴀᴛɪ", ("&#64748BStatistik nyawa & hati",)),
    "clock": ItemSpec("clock", "clock", "&#0284C7&lᴡᴀᴋᴛᴜ ᴍᴀɪɴ", ("&#64748BTotal waktu bermain kamu",)),
    "skull": ItemSpec("skull", "skeleton_skull", "&#475569&lᴋᴇᴍᴀᴛɪᴀɴ", ("&#64748BJumlah kematian kamu",)),
    "end_eye": ItemSpec("end_eye", "ender_eye", "&#7C3AED&lᴛʜᴇ ᴇɴᴅ", ("&#64748BDimensi The End & crystal",)),
    "chat": ItemSpec("chat", "writable_book", "&#0284C7&lᴄʜᴀᴛ & ᴘᴇꜱᴀɴ", ("&#64748BAturan chat & pesan pribadi",)),
    "anchor": ItemSpec("anchor", "lodestone", "&#D97706&lᴘᴇʟᴀʙᴜʜᴀɴ ᴄɪᴘɪ", ("&#64748BJangkar kuningan pelaut Nusantara",)),
    "skill": ItemSpec("skill", "experience_bottle", "&#C084FC&lᴀᴜʀᴀ ꜱᴋɪʟʟꜱ", ("&#64748BPower: &#FDE047%auraskills_power%", "", "&#D97706Klik untuk buka /skills!")),
    "mana": ItemSpec("mana", "light_blue_dye", "&#38BDF8&lᴍᴀɴᴀ ᴀᴜʀᴀ", ("&#64748BMana: &#67E8F9%auraskills_mana_int%/%auraskills_mana_max_int%",)),
    "food": ItemSpec("food", "cooked_cod", "&#D97706&lʀᴀꜱɪᴜɴ ᴘᴇʟᴀᴜᴛ", ("&#64748BEnergi & kekenyangan pelayaran",)),
    "map": ItemSpec("map", "filled_map", "&#0F766E&lᴘᴇᴛᴀ & ꜱᴜᴍʙᴇʀ xᴘ", ("&#64748BDaftar sumber XP & rute level",)),
    "sort": ItemSpec("sort", "hopper", "&#0284C7&lᴜʀᴜᴛᴋᴀɴ", ("&#64748BUbah urutan tampilan daftar",)),
}


def render_item_logical(key: str, frame: int) -> Image.Image:
    """16x16 hand-crafted pixel-grid icon (see tools/gui_icons.py)."""
    return render_icon(key, frame)


def render_item_texture(key: str, upscale: int = 4, frames: int = 8) -> tuple[Image.Image, dict | None]:
    spec = ITEM_SPECS[key]
    count = frames if spec.animated else 1
    strip = Image.new("RGBA", (16 * upscale, 16 * upscale * count), TRANSPARENT)
    for f in range(count):
        tile = render_item_logical(key, f if spec.animated else 0)
        tile_hd = tile.resize((16 * upscale, 16 * upscale), Image.Resampling.NEAREST)
        strip.paste(tile_hd, (0, f * 16 * upscale))
    mcmeta = {"animation": {"frametime": 2, "interpolate": False}} if spec.animated else None
    return strip, mcmeta
