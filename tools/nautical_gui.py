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
from .gui_scenes import draw_kraken_decor, draw_reef_overhang, draw_scene_card, draw_text_5x5, text_5x5_width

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
    theme: str = "scroll"  # scroll | kraken
    accent: str = "wood"
    plaque_accent: str = "wood"
    finial: str = "ball"
    bottom_bar: bool = False
    bar_wells: dict[tuple[int, int], str] = field(default_factory=dict)
    slot_accents: dict[tuple[int, int], str] = field(default_factory=dict)
    flat_slots: frozenset[tuple[int, int]] = frozenset()
    scenes: tuple[SceneCard, ...] = ()
    overhang_reef: bool = False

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
        draw_text_5x5(img, (bx0 + bx1) // 2, by0 + 3, "OPEN", fill=WHITE, shadow=KRAKEN_OUTLINE, center=True)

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


def render_gui_frame(spec: GuiSpec, frame: int = 0) -> Image.Image:
    img = Image.new("RGBA", (spec.width, spec.height), TRANSPARENT)
    if spec.theme == "kraken":
        _render_kraken(spec, img, frame)
    elif spec.theme == "missions":
        _render_missions(spec, img, frame)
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
# Layout catalog (30 layouts: DeluxeMenus live/demos + EconomyShopGUI v7 + Missions + Crates)
# ---------------------------------------------------------------------------


def _flat(c0: int, r0: int, c1: int, r1: int) -> frozenset[tuple[int, int]]:
    return frozenset((c, r) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1))


def build_layouts() -> dict[str, GuiSpec]:
    layouts: dict[str, GuiSpec] = {}

    # 1. /cipimenu (6 rows) — Server Selector: 4 large illustrated cards + compact raised STORE
    layouts["menu_main"] = GuiSpec(
        key="menu_main",
        rows=6,
        title="CIPI SMP MENU",
        theme="scroll",
        bottom_bar=True,
        flat_slots=_flat(0, 0, 8, 4),
        scenes=(
            SceneCard((12, 18, 81, 62), "survival", "WARPS", "top", "mint"),
            SceneCard((100, 18, 169, 62), "island", "RTP", "top", "sky"),
            SceneCard((12, 65, 81, 109), "parkour", "VOTE", "bottom", "gold"),
            SceneCard((100, 65, 169, 109), "dungeon", "SPAWNER", "bottom", "slate"),
            SceneCard((63, 47, 118, 81), "store", "STORE", "top", "rose", raised=True),
        ),
        slot_accents={(4, 0): "gold", (4, 4): "sky"},  # GUIDE above STORE, SETTINGS below STORE
        bar_wells={(0, 5): "gold", (2, 5): "gold", (4, 5): "lilac", (6, 5): "sky", (8, 5): "rose"},
        overhang_reef=True,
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

    # 4. EconomyShopGUI sections (4 rows & 3 rows)
    layouts["shop_sections"] = GuiSpec(
        key="shop_sections",
        rows=4,
        title="KATEGORI SHOP",
        theme="scroll",
        bottom_bar=True,
        bar_wells={(0, 3): "gold", (4, 3): "mint", (8, 3): "rose"},
    )
    layouts["shop_sections_3"] = GuiSpec(
        key="shop_sections_3",
        rows=3,
        title="KATEGORI SHOP",
        theme="scroll",
        bottom_bar=True,
        # Live main-menu: 7 sections at 1-indexed slots 11..17 -> row 1 cols 1..7;
        # main-menu-nav-bar keys 1,3,5,7,9 -> bottom row cols 0,2,4,6,8.
        slot_accents={(c, 1): ("gold" if c == 4 else "sky") for c in range(1, 8)},
        bar_wells={(0, 2): "gold", (2, 2): "slate", (4, 2): "rose", (6, 2): "gold", (8, 2): "rose"},
    )

    # 5a. EconomyShopGUI live category pages (3 rows: pages.page1.gui-rows=3 on all 6 real
    # categories; 7 products at 1-indexed slots 11..17 -> row 1 cols 1..7; nav on row 2)
    layouts["shop_category_3"] = GuiSpec(
        key="shop_category_3",
        rows=3,
        title="SERVER SHOP",
        theme="scroll",
        bottom_bar=True,
        slot_accents={(c, 1): ("gold" if c == 4 else "mint") for c in range(1, 8)},
        bar_wells={(0, 2): "gold", (2, 2): "sky", (4, 2): "gold", (6, 2): "sky", (8, 2): "pink"},
    )
    # Test category omits gui-rows; max 1-indexed slot 27 -> 3 item rows + 1 nav row = 4 rows
    layouts["shop_category_4"] = GuiSpec(
        key="shop_category_4",
        rows=4,
        title="SERVER SHOP",
        theme="scroll",
        bottom_bar=True,
        slot_accents={(c, 1): ("gold" if c == 4 else "mint") for c in range(1, 8)},
        bar_wells={(0, 3): "gold", (2, 3): "sky", (4, 3): "gold", (6, 3): "sky", (8, 3): "pink"},
    )

    # 5b. EconomyShopGUI dense product page (6 rows: 45 cream product tiles + wooden nav bar)
    layouts["shop_section"] = GuiSpec(
        key="shop_section",
        rows=6,
        title="SERVER SHOP",
        theme="scroll",
        bottom_bar=True,
        # Matches live EconomyShopGUI shops-nav-bar (1-indexed slots 1..9 -> cols 0..8):
        # col0 saldo, col2 prev, col4 back, col6 next, col8 shop info
        bar_wells={(0, 5): "gold", (2, 5): "sky", (4, 5): "gold", (6, 5): "sky", (8, 5): "pink"},
    )

    # 5c. EconomyShopGUI /sellgui (6 rows: rows 0..4 player sell area, shulker info at bottom col 4)
    layouts["sellgui"] = GuiSpec(
        key="sellgui",
        rows=6,
        title="JUAL CEPAT",
        theme="scroll",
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
        title="KONFIRMASI",
        theme="scroll",
        bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (0, 1): "rose", (1, 1): "rose", (2, 1): "rose",
            (4, 1): "sky",
            (6, 1): "mint", (7, 1): "mint", (8, 1): "mint",
        },
        bar_wells={(3, 2): "rose", (4, 2): "sky", (5, 2): "mint"},
    )

    # 7. Kraken Crate (3 rows / size 27) — dark panel + animated bubbles
    layouts["menu_crate"] = GuiSpec(
        key="menu_crate",
        rows=3,
        title="CIPI CRATES",
        theme="kraken",
        bottom_bar=True,
        slot_accents={(4, 1): "gold", (2, 1): "lilac", (6, 1): "lilac"},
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
        key="menu_rtp", rows=3, title="TELEPORT ACAK", bottom_bar=True,
        slot_accents={(4, 0): "gold", (2, 1): "rose", (4, 1): "mint", (6, 1): "lilac"},
        bar_wells={(4, 2): "sky"},
    )
    layouts["menu_warps"] = GuiSpec(
        key="menu_warps", rows=3, title="WARPS SERVER", bottom_bar=True,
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
        key="menu_shopkey", rows=5, title="KEY SHOP", bottom_bar=True,
        slot_accents={
            (4, 0): "lilac",
            **{c_1: "sky" for c_1 in ((c, 1) for c in range(2, 7))},
            (2, 2): "mint", (3, 2): "rose", (4, 2): "gold", (5, 2): "sky", (6, 2): "lilac",
            **{c_3: "gold" for c_3 in ((c, 3) for c in range(2, 7))},
        },
        bar_wells={(4, 4): "rose"},
    )
    layouts["menu_shopneth"] = GuiSpec(
        key="menu_shopneth", rows=6, title="NETHERITE SHOP", bottom_bar=True,
        slot_accents={
            (4, 0): "gold",
            (2, 1): "lilac", (3, 1): "lilac", (4, 1): "pink", (5, 1): "lilac", (6, 1): "lilac",
            (4, 2): "slate",
            (1, 3): "lilac", (2, 3): "lilac", (3, 3): "lilac", (4, 3): "pink", (5, 3): "lilac", (6, 3): "lilac",
        },
        bar_wells={(4, 5): "rose"},
    )
    layouts["menu_shopspawner"] = GuiSpec(
        key="menu_shopspawner", rows=6, title="SPAWNER SHOP", bottom_bar=True,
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
}


def _blank16() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    return im, ImageDraw.Draw(im)


def _finish_icon(im: Image.Image, outline: RGBA = INK) -> Image.Image:
    """Wrap all non-transparent icon pixels in a hard 1px dark outline."""
    px = im.load()
    pts = {(x, y) for y in range(16) for x in range(16) if px[x, y][3] > 0}
    outline_points(im, pts, outline=outline)
    return im


def _glint(d: ImageDraw.ImageDraw, x: int, y: int, col: RGBA = WHITE) -> None:
    """Crisp 4px hard-edged sparkle (alpha 255 only)."""
    d.point((x, y), fill=col)
    d.point((x - 1, y), fill=col)
    d.point((x + 1, y), fill=col)
    d.point((x, y - 1), fill=col)
    d.point((x, y + 1), fill=col)


def _icon_pearl(f: int) -> Image.Image:
    im, d = _blank16()
    # Shell base
    chamfer_rect(d, 3, 9, 12, 13, 1, PINK_DEEP)
    d.line((4, 9, 11, 9), fill=PINK)
    for x in (5, 8, 10):
        d.point((x, 11), fill=LILAC)
        d.point((x, 12), fill=LILAC_MID)
    # Pearl (flat 3-tone sphere)
    d.rectangle((6, 3, 9, 8), fill=SKY)
    d.rectangle((5, 4, 10, 7), fill=SKY)
    d.rectangle((5, 4, 9, 6), fill=ICE)
    d.point((6, 4), fill=WHITE)
    d.point((7, 4), fill=WHITE)
    d.line((6, 8, 9, 8), fill=LILAC_MID)
    if f in (1, 2, 3):
        _glint(d, 11, 3, GOLD_HI)
    elif f in (5, 6):
        _glint(d, 4, 6, WHITE)
    return _finish_icon(im)


def _icon_compass(f: int) -> Image.Image:
    im, d = _blank16()
    d.ellipse((2, 2, 13, 13), fill=GOLD_LO)
    d.ellipse((3, 3, 12, 12), fill=GOLD_MID)
    d.arc((2, 2, 13, 13), 180, 300, fill=GOLD_HI)
    d.ellipse((4, 4, 11, 11), fill=rgba("#FEF9E6"))
    d.ellipse((5, 5, 10, 10), fill=WHITE)
    ang = -pi / 2 + 0.6 * sin(f / 8 * 2 * pi)
    cx, cy = 7.5, 7.5
    for k in range(1, 4):
        nx, ny = round(cx + k * cos(ang)), round(cy + k * sin(ang))
        bx, by = round(cx - k * cos(ang)), round(cy - k * sin(ang))
        d.point((nx, ny), fill=ROSE_MID)
        d.point((bx, by), fill=SKY_DEEP)
    d.point((7, 7), fill=GOLD_LO)
    d.point((8, 8), fill=GOLD_DEEP)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_rtp(f: int) -> Image.Image:
    im, d = _blank16()
    # Crisp swirling water/ender orb (hard bands, no per-pixel noise)
    d.ellipse((2, 2, 13, 13), fill=SKY_DEEP)
    d.ellipse((3, 3, 12, 12), fill=SKY_MID)
    d.ellipse((5, 5, 10, 10), fill=MINT_DEEP)
    d.ellipse((6, 6, 9, 9), fill=MINT)
    arms = [
        [(5, 3), (4, 4), (3, 6)],
        [(12, 5), (12, 7), (11, 9)],
        [(10, 12), (8, 12), (6, 11)],
        [(3, 10), (3, 8), (4, 6)],
    ]
    for i in range(4):
        for x, y in arms[(i + f // 2) % 4]:
            d.point((x, y), fill=MINT if i % 2 == 0 else ICE)
    d.point((7, 6), fill=WHITE)
    return _finish_icon(im)


def _icon_crate(f: int) -> Image.Image:
    im, d = _blank16()
    lift = (0, 1, 2, 2, 2, 1, 0, 0)[f]
    if lift > 0:
        d.rectangle((4, 7, 11, 9), fill=GOLD_MID)
        d.line((5, 7, 10, 7), fill=GOLD_HI)
    # Chest base
    d.rectangle((2, 8, 13, 14), fill=WOOD_DARK)
    d.rectangle((3, 9, 12, 13), fill=WOOD_MID)
    d.line((3, 9, 12, 9), fill=WOOD_HI)
    d.line((3, 13, 12, 13), fill=WOOD_DARK)
    for sx in (3, 12):
        d.line((sx, 9, sx, 13), fill=GOLD_LO)
    # Lid
    ly = 7 - lift
    d.rectangle((2, ly - 3, 13, ly + 1), fill=WOOD_DARK)
    d.rectangle((3, ly - 2, 12, ly), fill=WOOD_MID)
    d.line((3, ly - 2, 12, ly - 2), fill=WOOD_HI)
    d.line((2, ly + 1, 13, ly + 1), fill=GOLD_LO)
    # Lock
    d.rectangle((7, 7, 8, 10), fill=GOLD_MID)
    d.point((7, 8), fill=GOLD_HI)
    d.point((8, 9), fill=WOOD_OUTLINE)
    if f in (2, 3, 4):
        _glint(d, 11, 3, GOLD_HI)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_key(f: int) -> Image.Image:
    im, d = _blank16()
    d.ellipse((2, 2, 8, 8), fill=GOLD_MID)
    d.ellipse((3, 3, 7, 7), fill=GOLD_HI)
    d.rectangle((4, 4, 6, 6), fill=TRANSPARENT)
    for k in range(6):
        x, y = 7 + k, 7 + k
        d.point((x, y), fill=GOLD_MID)
        if k < 4:
            d.point((x, y - 1), fill=GOLD_HI)
    d.line((10, 12, 10, 14), fill=GOLD_MID)
    d.line((12, 12, 12, 14), fill=GOLD_MID)
    if f % 2 == 0:
        pos = min(12, 4 + (f // 2) * 2)
        d.point((pos, pos - 1), fill=WHITE)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_nether(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((3, 11, 12, 14), fill=rgba("#7C2D12"))
    d.line((4, 11, 11, 11), fill=ROSE_DEEP)
    d.line((4, 13, 11, 13), fill=GOLD_LO)
    hset = [(6, 8, 5, 7), (7, 5, 8, 6), (5, 7, 6, 8), (8, 6, 7, 5)][f % 4]
    for i, h in enumerate(hset):
        x = 4 + i * 2
        top = 11 - h - (1 if (f // 4 + i) % 2 else 0)
        d.line((x, max(2, top), x, 10), fill=rgba("#EA580C"))
        d.line((x + 1, max(3, top + 2), x + 1, 10), fill=ROSE_MID)
        d.point((x, 9), fill=GOLD_MID)
        if i == 1:
            d.point((x, max(2, top)), fill=GOLD_HI)
    return _finish_icon(im)


def _icon_spawner(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((2, 2, 13, 13), fill=SLATE_DEEP)
    d.rectangle((3, 3, 12, 12), fill=rgba("#0F0B1E"))
    ang = f / 8 * 2 * pi
    wx = round(7.5 + 2.2 * cos(ang))
    wy = round(7.5 + 2.2 * sin(ang))
    d.rectangle((6, 6, 9, 9), fill=LILAC_DEEP)
    d.point((wx, wy), fill=LILAC)
    d.point((wx, wy - 1), fill=ICE)
    for bx in (3, 6, 9, 12):
        d.line((bx, 2, bx, 13), fill=SLATE_HI)
    for by in (2, 7, 13):
        d.line((2, by, 13, by), fill=SLATE)
    return _finish_icon(im)


def _icon_vote(f: int) -> Image.Image:
    im, d = _blank16()
    bob = -1 if f in (1, 2, 3) else (1 if f in (5, 6, 7) else 0)
    outer = [(7, 2 + bob), (9, 6 + bob), (13, 6 + bob), (10, 9 + bob), (11, 13 + bob), (7, 11 + bob), (4, 13 + bob), (5, 9 + bob), (2, 6 + bob), (6, 6 + bob)]
    d.polygon(outer, fill=GOLD_MID)
    d.polygon([(7, 3 + bob), (8, 6 + bob), (11, 7 + bob), (9, 9 + bob), (7, 9 + bob), (5, 7 + bob)], fill=GOLD_HI)
    d.line((8, 10 + bob, 10, 12 + bob), fill=GOLD_LO)
    d.point((7, 6 + bob), fill=WHITE)
    if f in (2, 3):
        _glint(d, 12, 2, WHITE)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_discord(f: int) -> Image.Image:
    im, d = _blank16()
    chamfer_rect(d, 1, 3, 14, 11, 2, SKY_MID)
    d.line((4, 3, 11, 3), fill=SKY)
    d.line((3, 10, 12, 10), fill=SKY_DEEP)
    d.polygon([(4, 11), (4, 14), (8, 11)], fill=SKY_MID)
    for i in range(3):
        dx = 5 + i * 3
        dy = 6 - (1 if (f // 2) % 3 == i else 0)
        d.rectangle((dx, dy, dx + 1, dy + 1), fill=WHITE)
    return _finish_icon(im)


def _icon_coin(f: int) -> Image.Image:
    im, d = _blank16()
    widths = (12, 10, 6, 3, 6, 10, 12, 10)
    w = widths[f]
    x0, x1 = 8 - w // 2, 8 - w // 2 + w - 1
    chamfer_rect(d, x0, 2, x1, 13, 1, GOLD_LO)
    if w >= 6:
        chamfer_rect(d, x0 + 1, 3, x1 - 1, 12, 1, GOLD_MID)
        d.line((x0 + 2, 3, x1 - 2, 3), fill=GOLD_HI)
        if w >= 10:
            d.line((7, 5, 7, 10), fill=GOLD_LO)
            d.line((8, 5, 9, 5), fill=GOLD_LO)
            d.line((8, 10, 9, 10), fill=GOLD_LO)
    else:
        d.line((x0 + 1, 3, x0 + 1, 12), fill=GOLD_HI)
    if f in (0, 7):
        _glint(d, 12, 3, WHITE)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_shard(f: int) -> Image.Image:
    im, d = _blank16()
    bob = -1 if f in (1, 2, 3) else (1 if f in (5, 6, 7) else 0)
    pts = [(8, 1 + bob), (12, 6 + bob), (10, 13 + bob), (6, 13 + bob), (4, 6 + bob)]
    d.polygon(pts, fill=LILAC_MID)
    d.polygon([(8, 1 + bob), (12, 6 + bob), (8, 7 + bob)], fill=LILAC)
    d.polygon([(8, 1 + bob), (4, 6 + bob), (8, 7 + bob), (8, 12 + bob)], fill=SKY)
    d.polygon([(8, 7 + bob), (10, 12 + bob), (6, 12 + bob)], fill=PINK)
    d.line((7, 3 + bob, 6, 5 + bob), fill=ICE)
    return _finish_icon(im, KRAKEN_OUTLINE)


def _icon_profile(f: int) -> Image.Image:
    im, d = _blank16()
    chamfer_rect(d, 3, 3, 12, 13, 2, GOLD_MID)
    d.line((5, 3, 10, 3), fill=GOLD_HI)
    d.line((4, 12, 11, 12), fill=GOLD_LO)
    d.line((5, 2, 10, 2), fill=PINK)
    d.point((7, 1), fill=PINK_MID)
    d.ellipse((4, 5, 11, 12), fill=GOLD_DEEP)
    d.ellipse((5, 6, 10, 11), fill=SKY_DEEP)
    d.line((6, 7, 8, 7), fill=SKY)
    d.point((6, 8), fill=ICE)
    by = 10 - (f % 5)
    d.point((13, by), fill=SKY_MID if f % 2 == 0 else SKY)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_shop(f: int) -> Image.Image:
    im, d = _blank16()
    d.polygon([(5, 2), (10, 2), (14, 7), (8, 14), (1, 7)], fill=MINT_MID)
    d.polygon([(5, 3), (10, 3), (13, 6), (2, 6)], fill=MINT)
    d.polygon([(2, 7), (7, 13), (6, 7)], fill=MINT_DEEP)
    d.line((5, 3, 9, 3), fill=ICE)
    sweep = 3 + f
    if 3 <= sweep <= 11:
        d.point((sweep, 4), fill=WHITE)
        d.point((sweep - 1, 5), fill=WHITE)
    return _finish_icon(im)


ARROW_ROWS = (
    ".....XX.....",
    ".....XXX....",
    "......XXX...",
    "XXXXXXXXXX..",
    "XXXXXXXXXXX.",
    "XXXXXXXXXX..",
    "......XXX...",
    ".....XXX....",
    ".....XX.....",
)


def _icon_arrow(direction: str, enabled: bool, f: int) -> Image.Image:
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    hi, mid, deep = RAMP["slate"] if not enabled else RAMP["gold" if direction == "back" else "sky"]
    shift = 0 if not enabled else (0, 0, 1, 1, 0, 0, -1, -1)[f]
    ox = 2 + (shift if direction == "next" else -shift)
    oy = 3
    pts: set[tuple[int, int]] = set()
    for ry, row in enumerate(ARROW_ROWS):
        for rx, ch in enumerate(row):
            if ch == "X":
                x = ox + rx
                if direction in ("prev", "back"):
                    x = 15 - x
                pts.add((x, oy + ry))
    for x, y in pts:
        ry = y - oy
        col = hi if ry <= 3 else (mid if ry <= 5 else deep)
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), col)
    outline_points(im, pts, outline=INK if enabled else SLATE_DEEP)
    return im


def _icon_button(kind: str, f: int) -> Image.Image:
    im, d = _blank16()
    if kind in ("close", "confirm_no"):
        hi, mid, deep = RAMP["rose"]
        glyph = ("XX....XX", ".XX..XX.", "..XXXX..", "...XX...", "...XX...", "..XXXX..", ".XX..XX.", "XX....XX")
    else:
        hi, mid, deep = RAMP["mint"]
        glyph = (".......XX", "......XXX", ".....XXX.", "XX..XXX..", "XXXXXX...", ".XXXX....", "..XX.....", ".........")
    chamfer_rect(d, 1, 1, 14, 14, 2, deep)
    chamfer_rect(d, 2, 2, 13, 13, 2, mid)
    d.line((4, 2, 11, 2), fill=hi if f % 4 < 2 else mid)
    d.line((2, 4, 2, 11), fill=hi)
    d.line((3, 13, 12, 13), fill=deep)
    for ry, row in enumerate(glyph):
        for rx, ch in enumerate(row):
            if ch == "X":
                d.point((4 + rx, 4 + ry), fill=WHITE if ry < 6 else ICE)
    outline_points(im, {(x, y) for y in range(16) for x in range(16) if im.getpixel((x, y))[3] > 0}, outline=INK)
    return im


def _icon_wave_filler(f: int) -> Image.Image:
    """Crisp animated cyan water tile matching the cyan player inventory."""
    im = Image.new("RGBA", (16, 16), AQUA_FILL)
    d = ImageDraw.Draw(im)
    d.line((0, 0, 15, 0), fill=AQUA_BEVEL)
    d.line((0, 0, 0, 15), fill=AQUA_BEVEL)
    d.line((0, 15, 15, 15), fill=AQUA_LO)
    d.line((15, 0, 15, 15), fill=AQUA_LO)
    # Diagonal 3px caustic dashes drifting 1px per frame (16px wrap)
    for base_x, base_y in ((2, 10), (8, 4), (11, 12)):
        for k in range(3):
            x = (base_x + f + k) % 14 + 1
            y = base_y - k
            if 1 <= y <= 14:
                d.point((x, y), fill=AQUA_CAUSTIC)
    return im


def _icon_book(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((2, 2, 13, 14), fill=WOOD_DARK)
    d.rectangle((3, 2, 13, 13), fill=ROSE_DEEP)
    d.rectangle((3, 3, 12, 12), fill=rgba("#FEF9E6"))
    d.line((7, 3, 7, 12), fill=WOOD_HI)
    for ly in (5, 7, 9):
        d.line((4, ly, 6, ly), fill=SLATE)
        d.line((8, ly, 11, ly), fill=SLATE)
    d.rectangle((3, 2, 12, 2), fill=ROSE_MID)
    d.line((9, 12, 9, 14), fill=GOLD_MID)
    if f % 4 in (1, 2):
        _glint(d, 12, 4, GOLD_HI)
    return _finish_icon(im)


def _icon_settings(f: int) -> Image.Image:
    im, d = _blank16()
    # 8-tooth brass & steel gear; highlight tooth rotates each frame
    d.rectangle((4, 4, 11, 11), fill=SLATE)
    d.rectangle((3, 5, 12, 10), fill=SLATE)
    d.rectangle((5, 3, 10, 12), fill=SLATE)
    teeth = [(6, 1), (10, 2), (13, 6), (12, 10), (9, 13), (5, 13), (2, 9), (2, 5)]
    for i, (tx, ty) in enumerate(teeth):
        col = GOLD_HI if (i + f) % 8 in (0, 1) else GOLD_MID
        d.rectangle((tx, ty, tx + 1, ty + 1), fill=col)
    d.ellipse((5, 5, 10, 10), fill=GOLD_LO)
    d.ellipse((6, 6, 9, 9), fill=SKY_MID)
    d.point((7, 7), fill=ICE)
    return _finish_icon(im)


def _icon_sword(f: int) -> Image.Image:
    im, d = _blank16()
    for i in range(3, 12):
        d.point((i + 1, 12 - i + 1), fill=SLATE_HI)
        d.point((i + 1, 12 - i + 2), fill=SLATE)
        d.point((i + 2, 12 - i + 1), fill=SLATE_DEEP)
    d.line((3, 10, 6, 13), fill=GOLD_MID)
    d.line((4, 12, 6, 10), fill=GOLD_HI)
    d.point((2, 13), fill=WOOD_DARK)
    d.point((3, 14), fill=WOOD_MID)
    gx, gy = ((11, 4), (10, 5), (8, 7), (6, 9))[f // 2 % 4]
    _glint(d, gx, gy, ROSE if f % 2 == 0 else WHITE)
    return _finish_icon(im)


def _icon_bed(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((2, 10, 3, 14), fill=WOOD_DARK)
    d.rectangle((12, 9, 13, 14), fill=WOOD_DARK)
    d.rectangle((2, 8, 13, 12), fill=SKY_DEEP)
    d.rectangle((2, 7, 5, 9), fill=WHITE)
    d.rectangle((6, 8, 13, 11), fill=SKY_MID)
    d.line((6, 8, 13, 8), fill=ICE)
    zz = f % 4
    draw_text_5x5(im, 11, 3 - (1 if zz >= 2 else 0), "Z", fill=ICE, shadow=None, center=True)
    return _finish_icon(im)


def _icon_trophy(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((4, 3, 11, 7), fill=GOLD_MID)
    d.rectangle((5, 3, 10, 4), fill=GOLD_HI)
    d.rectangle((5, 8, 10, 9), fill=GOLD_LO)
    d.line((2, 4, 3, 7), fill=GOLD_LO)
    d.line((12, 4, 13, 7), fill=GOLD_LO)
    d.rectangle((7, 9, 8, 12), fill=GOLD_MID)
    d.rectangle((5, 12, 10, 14), fill=WOOD_DARK)
    d.line((5, 12, 10, 12), fill=GOLD_LO)
    if f % 4 in (1, 2):
        _glint(d, 12, 2, WHITE)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_heart(f: int) -> Image.Image:
    im, d = _blank16()
    rows = (".XX..XX.", "XXXXXXX.", "XXXXXXXX", "XXXXXXXX", ".XXXXXX.", "..XXXX..", "...XX...")
    oy = 3 if f % 4 in (1, 2) else 4
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch == "X":
                col = PINK if ry <= 1 else (ROSE_MID if ry <= 4 else ROSE_DEEP)
                if rx == 2 and ry == 1:
                    col = WHITE
                d.point((4 + rx, oy + ry), fill=col)
    return _finish_icon(im)


def _icon_clock(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((7, 1, 8, 2), fill=GOLD_LO)
    d.ellipse((2, 3, 13, 14), fill=GOLD_MID)
    d.ellipse((3, 4, 12, 13), fill=rgba("#FEF9E6"))
    hands = [((7, 5), (7, 8)), ((8, 6), (10, 8)), ((9, 9), (7, 8)), ((5, 10), (7, 8))]
    (hx, hy), (cx, cy) = hands[f // 2 % 4]
    d.line((cx, cy, hx, hy), fill=SLATE_DEEP)
    d.point((cx, cy), fill=ROSE_MID)
    d.point((5, 5), fill=WHITE)
    return _finish_icon(im, WOOD_OUTLINE)


def _icon_skull(f: int) -> Image.Image:
    im, d = _blank16()
    d.rectangle((4, 3, 11, 10), fill=rgba("#E2E8F0"))
    d.rectangle((3, 5, 12, 9), fill=rgba("#E2E8F0"))
    d.line((4, 3, 11, 3), fill=WHITE)
    d.rectangle((5, 6, 6, 8), fill=SLATE_DEEP)
    d.rectangle((9, 6, 10, 8), fill=SLATE_DEEP)
    d.point((7, 9), fill=SLATE)
    d.point((8, 9), fill=SLATE)
    d.rectangle((5, 11, 10, 13), fill=rgba("#CBD5E1"))
    for tx in (6, 8, 10):
        d.line((tx, 11, tx, 13), fill=WHITE)
    if f % 4 == 2:
        d.point((5, 7), fill=ROSE_MID)
    return _finish_icon(im)


def _icon_end_eye(f: int) -> Image.Image:
    im, d = _blank16()
    d.ellipse((2, 2, 13, 13), fill=rgba("#4C1D95"))
    d.ellipse((3, 3, 12, 12), fill=LILAC_MID)
    d.rectangle((5, 6, 10, 9), fill=MINT_DEEP)
    d.rectangle((6, 6, 9, 9), fill=MINT)
    shift_x = (0, 1, 0, -1)[f // 2 % 4]
    d.point((7 + shift_x, 7), fill=SLATE_DEEP)
    d.point((8 + shift_x, 7), fill=SLATE_DEEP)
    if f % 2 == 0:
        _glint(d, 12, 4, PINK)
    return _finish_icon(im)


def _icon_chat(f: int) -> Image.Image:
    im, d = _blank16()
    chamfer_rect(d, 2, 3, 13, 11, 1, SKY_MID)
    d.line((3, 3, 12, 3), fill=ICE)
    d.polygon([(4, 11), (7, 11), (4, 14)], fill=SKY_DEEP)
    dots = f // 2 % 4
    for i, dx in enumerate((5, 8, 11)):
        d.point((dx, 7), fill=WHITE if i < dots or dots == 0 else SKY_DEEP)
    return _finish_icon(im)


def render_item_logical(key: str, frame: int) -> Image.Image:
    if key == "filler":
        return Image.new("RGBA", (16, 16), TRANSPARENT)
    if key == "wave_filler":
        return _icon_wave_filler(frame)
    table = {
        "pearl": _icon_pearl,
        "compass": _icon_compass,
        "rtp": _icon_rtp,
        "crate": _icon_crate,
        "key": _icon_key,
        "nether": _icon_nether,
        "spawner": _icon_spawner,
        "vote": _icon_vote,
        "discord": _icon_discord,
        "coin": _icon_coin,
        "shard": _icon_shard,
        "profile": _icon_profile,
        "shop": _icon_shop,
        "book": _icon_book,
        "settings": _icon_settings,
        "sword": _icon_sword,
        "bed": _icon_bed,
        "trophy": _icon_trophy,
        "heart": _icon_heart,
        "clock": _icon_clock,
        "skull": _icon_skull,
        "end_eye": _icon_end_eye,
        "chat": _icon_chat,
    }
    if key in table:
        return table[key](frame)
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
    spec = ITEM_SPECS[key]
    count = frames if spec.animated else 1
    strip = Image.new("RGBA", (16 * upscale, 16 * upscale * count), TRANSPARENT)
    for f in range(count):
        tile = render_item_logical(key, f if spec.animated else 0)
        tile_hd = tile.resize((16 * upscale, 16 * upscale), Image.Resampling.NEAREST)
        strip.paste(tile_hd, (0, f * 16 * upscale))
    mcmeta = {"animation": {"frametime": 2, "interpolate": False}} if spec.animated else None
    return strip, mcmeta
