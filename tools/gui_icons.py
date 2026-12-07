"""Hand-crafted 16x16 pixel-art GUI icons for CipiSMP Nautical GUI v3.9.

Every silhouette is an explicit 16x16 character grid (1 char = 1 logical pixel):
  - '.' = transparent, 'O' = unified 1px dark ink outline baked INTO the grid
    (never dilated afterwards, so zero spiky 45-degree corners or stray tentacles).
  - Symmetric icons are built from 8-char half-rows (horizontal mirror) or 8x8
    quadrants (4-way mirror) so circles, cogs, hearts, stars & gems are exact.
  - Flat 3-4 tone clusters only; alpha strictly {0, 255}; >=1px margin on all edges.
  - 8-frame animations only move deliberate interior highlights / crisp sub-sprites;
    silhouettes never warp into lumpy blobs.
"""
from __future__ import annotations

from PIL import Image

from tools.gui_palette import (
    AQUA_BEVEL,
    AQUA_CAUSTIC,
    AQUA_FILL,
    AQUA_LO,
    RGBA,
    TRANSPARENT,
    rgba,
)

INK_ICON: RGBA = rgba("#1B1326")


def _mirror_h(halves: list[str]) -> tuple[str, ...]:
    """8-char left half per row -> exact 16-char horizontally symmetric rows."""
    assert len(halves) == 16, f"expected 16 half-rows, got {len(halves)}"
    out = tuple(h + h[::-1] for h in halves)
    assert all(len(r) == 16 for r in out)
    return out


def _quad(quarter: list[str]) -> tuple[str, ...]:
    """8 strings of 8 chars (top-left quadrant) -> 4-way symmetric 16x16 grid."""
    assert len(quarter) == 8 and all(len(r) == 8 for r in quarter)
    top = tuple(h + h[::-1] for h in quarter)
    return top + top[::-1]


def _grid(rows: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    t = tuple(rows)
    assert len(t) == 16, f"grid must have 16 rows, got {len(t)}"
    assert all(len(r) == 16 for r in t), f"row length != 16: {[len(r) for r in t]}"
    return t


def paint(rows: tuple[str, ...], palette: dict[str, str | RGBA]) -> Image.Image:
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    resolved: dict[str, RGBA] = {"O": INK_ICON}
    for k, v in palette.items():
        resolved[k] = v if isinstance(v, tuple) else rgba(v)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch not in resolved:
                raise KeyError(f"char {ch!r} missing from palette at ({x},{y})")
            im.putpixel((x, y), resolved[ch])
    return im


def swap_char(rows: tuple[str, ...], mapping: dict[str, str]) -> tuple[str, ...]:
    table = str.maketrans(mapping)
    return tuple(r.translate(table) for r in rows)


def replace_at(rows: tuple[str, ...], pts: dict[tuple[int, int], str]) -> tuple[str, ...]:
    mutable = [list(r) for r in rows]
    for (x, y), ch in pts.items():
        if 0 <= x < 16 and 0 <= y < 16:
            mutable[y][x] = ch
    return tuple("".join(r) for r in mutable)


def mirror_cols(rows: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(r[::-1] for r in rows)


def shift_x(rows: tuple[str, ...], dx: int) -> tuple[str, ...]:
    if dx == 0:
        return rows
    out = []
    for r in rows:
        if dx > 0:
            out.append("." * dx + r[: 16 - dx])
        else:
            out.append(r[-dx:] + "." * (-dx))
    return tuple(out)


# ---------------------------------------------------------------------------
# Palettes (flat hi / mid / lo / deep clusters, shared dark ink 'O')
# ---------------------------------------------------------------------------
GOLD_P = {"h": "#FFF7AE", "m": "#FACC15", "d": "#D97706", "s": "#92400E", "w": "#FFFFFF"}
SKY_P = {"h": "#BAE6FD", "m": "#38BDF8", "d": "#0284C7", "s": "#075985", "w": "#FFFFFF"}
SLATE_P = {"h": "#E2E8F0", "m": "#94A3B8", "d": "#64748B", "s": "#475569", "w": "#F8FAFC"}
ROSE_P = {"h": "#FDA4AF", "m": "#F43F5E", "d": "#BE123C", "s": "#881337", "w": "#FFFFFF"}
MINT_P = {"h": "#99F6E4", "m": "#2DD4BF", "d": "#0D9488", "s": "#115E59", "w": "#FFFFFF"}
WOOD_P = {"h": "#D69A63", "m": "#9A5A32", "d": "#6E3A1E", "s": "#472312"}

# ===========================================================================
# 1. SETTINGS — 4-way symmetric 8-tooth brass & steel cog (zero jagged teeth)
# ===========================================================================
# Quadrant (8x8) mirrors on BOTH axes -> cardinal teeth at N/S/E/W (2px wide inner,
# clean 4px outer caps) + 2x2 diagonal lugs, smooth ring, centered 2x2 axle bore.
SETTINGS_Q = [
    "........",
    ".......O",
    "....OOOh",
    "...Ohmhh",
    "..OOhmmm",
    "..OhmmOO",
    ".OhmmOSS",
    ".OhmmOSO",
]
SETTINGS_BASE = _quad(SETTINGS_Q)
# Inner 4x4 around (7,7): make a clean 2x2 dark bore with steel bevel on all 4 sides.
def _settings_rows(f: int) -> tuple[str, ...]:
    # Clockwise glint on 8 brass rim pixels (never touches outline 'O')
    rim = [(7, 2), (11, 4), (12, 7), (11, 11), (8, 13), (4, 11), (3, 8), (4, 4)]
    rx, ry = rim[f % 8]
    rows = replace_at(SETTINGS_BASE, {(rx, ry): "w"})
    # Steel inner hub bevel shifts subtly with light direction
    if f % 4 in (0, 1):
        pts = {(6, 6): "S", (6, 7): "S", (9, 8): "d", (9, 9): "d"}
    else:
        pts = {(6, 6): "S", (7, 6): "S", (8, 9): "d", (9, 9): "d"}
    return replace_at(rows, pts)


SETTINGS_PAL = {**GOLD_P, "S": "#E2E8F0", "d": "#64748B", "w": "#FFFFFF"}

# ===========================================================================
# 2. DISC BUILDERS — perfect 14x14 & 12x12 circles from 8x8 quadrants
# ===========================================================================
DISC14_Q = [
    "........",
    ".....OOO",
    "...OOhhd",
    "..Ohhmdd",
    ".Ohmmddd",
    ".Ohmdddd",
    ".Omddddd",
    ".Omddddd",
]
DISC14 = _quad(DISC14_Q)

FACE12_Q = [
    "........",
    "........",
    ".....OOO",
    "....Owwd",
    "...Owwdd",
    "..Owwddd",
    "..Owdddd",
    "..Owdddd",
]
FACE12 = _quad(FACE12_Q)


def _rot90(x: int, y: int, k: int) -> tuple[int, int]:
    for _ in range(k % 4):
        x, y = 15 - y, x
    return x, y


def _dial_base() -> tuple[str, ...]:
    pts: dict[tuple[int, int], str] = {}
    for y in range(16):
        for x in range(16):
            ch = DISC14[y][x]
            if ch in (".", "O"):
                continue
            r2 = (x - 7.5) ** 2 + (y - 7.5) ** 2
            if r2 <= 16.0:
                pts[(x, y)] = "W" if (x + y <= 15 and r2 <= 12.5) else "P"
            elif r2 <= 20.25:
                pts[(x, y)] = "s"
            else:
                pts[(x, y)] = "h" if ch == "h" else ("m" if ch == "m" else "d")
    # Cardinal ticks inset at r~3.5 on the cream dial in bronze
    for tx, ty in ((7, 4), (8, 4), (7, 11), (8, 11), (4, 7), (4, 8), (11, 7), (11, 8)):
        pts[(tx, ty)] = "t"
    return replace_at(DISC14, pts)


# Symmetric N-S needle: red north triangle, slate south triangle, 2x2 ink pivot
_NEEDLE_N_R = {(7, 4), (8, 4), (6, 5), (7, 5), (8, 5), (9, 5), (6, 6), (7, 6), (8, 6), (9, 6), (6, 7), (9, 7)}
_NEEDLE_N_S = {(15 - x, 15 - y) for x, y in _NEEDLE_N_R}
_NEEDLE_NE_R = {(10, 5), (9, 5), (10, 6), (9, 6), (8, 6), (9, 7)}
_NEEDLE_NE_S = {(15 - x, 15 - y) for x, y in _NEEDLE_NE_R}


def _compass_rows(f: int) -> tuple[str, ...]:
    rows = _dial_base()
    k = (f // 2) % 4
    base_r = _NEEDLE_N_R if f % 2 == 0 else _NEEDLE_NE_R
    base_s = _NEEDLE_N_S if f % 2 == 0 else _NEEDLE_NE_S
    pts: dict[tuple[int, int], str] = {}
    for x, y in base_r:
        pts[_rot90(x, y, k)] = "R"
    for x, y in base_s:
        pts[_rot90(x, y, k)] = "S"
    for px_, py_ in ((7, 7), (8, 7), (7, 8), (8, 8)):
        pts[(px_, py_)] = "O"
    return replace_at(rows, pts)


COMPASS_PAL = {**GOLD_P, "W": "#FFFBEB", "P": "#FDE68A", "t": "#B45309", "R": "#E11D48", "S": "#475569"}


_HAND_N = {(7, 5), (8, 5), (7, 6), (8, 6), (7, 7), (8, 7)}
_HAND_NE = {(10, 6), (9, 6), (10, 7), (9, 7), (8, 7)}


def _clock_rows(f: int) -> tuple[str, ...]:
    # 12x12 gold pocket-watch face shifted to y=3..14 (center 7.5, 8.5) + crown at y=1..2
    pts: dict[tuple[int, int], str] = {}
    for x in range(5, 11):
        pts[(x, 1)] = "O"
    pts[(5, 2)] = "O"
    for x in range(6, 10):
        pts[(x, 2)] = "m"
    pts[(10, 2)] = "O"
    for y in range(3, 15):
        for x in range(16):
            ch = FACE12[y - 1][x]
            if ch == "O":
                pts[(x, y)] = "O"
            if ch in (".", "O"):
                continue
            r2 = (x - 7.5) ** 2 + (y - 8.5) ** 2
            if r2 <= 9.0:
                pts[(x, y)] = "W" if (x + y <= 16 and r2 <= 6.5) else "P"
            elif r2 <= 12.5:
                pts[(x, y)] = "s"
            else:
                pts[(x, y)] = "h" if (x + y <= 16) else "d"
    for tx, ty in ((7, 5), (8, 5), (7, 12), (8, 12), (4, 8), (4, 9), (11, 8), (11, 9)):
        pts[(tx, ty)] = "t"
    base_hand = _HAND_N if f % 2 == 0 else _HAND_NE
    k = (f // 2) % 4
    for x, y in base_hand:
        hx, hy = x, y
        for _ in range(k):
            hx, hy = 15 - hy, hx + 1
        pts[(hx, hy)] = "O"
    for px_, py_ in ((7, 8), (8, 8), (7, 9), (8, 9)):
        pts[(px_, py_)] = "R"
    base = ("." * 16,) + FACE12[:15]
    return replace_at(base, pts)


CLOCK_PAL = {**GOLD_P, "W": "#FFFBEB", "P": "#FDE68A", "t": "#B45309", "R": "#E11D48"}

# ===========================================================================
# 3. SYMMETRIC SPRITES (horizontal mirror -> zero lopsided pixels)
# ===========================================================================
HEART = _mirror_h([
    "........",
    "........",
    "........",
    "..OOO...",
    ".OhhhOO.",
    ".OwwhhhO",
    ".Owhmmmm",
    ".Ohmmmmm",
    ".Ommmmmm",
    "..Ommmmm",
    "...Ommmm",
    "....Ommm",
    ".....Omm",
    "......Om",
    ".......O",
    "........",
])

VOTE_STAR = _mirror_h([
    "........",
    ".......O",
    "......Oh",
    "......Ow",
    ".....Ohm",
    ".OOOOOhm",
    ".Owwwhhm",
    "..OOhhhm",
    "...OOhmm",
    "....Ohmm",
    "....OmmO",
    "...OmmmO",
    "..OmmmO.",
    "..OOOO..",
    "........",
    "........",
])

EMERALD = _mirror_h([
    "........",
    "........",
    ".....OOO",
    "....Owwh",
    "...Owhhm",
    "..Owhmmm",
    "..Omdddd",
    "...Ommdd",
    "....Omdd",
    ".....Omd",
    ".....Omd",
    "......Om",
    "......OO",
    "........",
    "........",
    "........",
])

SHARD = _mirror_h([
    "........",
    ".......O",
    "......Ow",
    ".....Owl",
    "....Owll",
    "...Owlld",
    "...Owlld",
    "...Owlld",
    "...Owlld",
    "...Owlld",
    "...Owlld",
    "....Olld",
    ".....Old",
    "......OO",
    "........",
    "........",
])

TROPHY = _mirror_h([
    "........",
    "...OOOOO",
    ".OOOOwhh",
    ".OhO.Owm",
    ".OhO.Owm",
    ".OOhOOmm",
    "...OOOhm",
    ".....Omm",
    "......Om",
    "......Om",
    ".....Odm",
    "...OOOOO",
    "...Owhhh",
    "...Ossss",
    "...OOOOO",
    "........",
])

SKULL = _mirror_h([
    "........",
    "........",
    "....OOOO",
    "..OOwwww",
    ".Owwwwww",
    ".Owwwwww",
    ".Owoooww",
    ".Owoooww",
    ".Owwoowo",
    "..OwwwwO",
    "...OwwOO",
    "...OwdwO",
    "...OwdwO",
    "...OOOOO",
    "........",
    "........",
])

PROFILE_HELM = _mirror_h([
    "........",
    "........",
    "....OOOO",
    "..OOddhh",
    ".OddhhmG",
    ".OmmmmGG",
    ".Ommmmmm",
    ".OmOOOOO",
    ".OmOwwii",
    ".OmOwiii",
    ".OmOiiii",
    ".OmmOOOO",
    "..Ommmdd",
    "...Odddd",
    "....OOOO",
    "........",
])

PEARL_SHELL = _mirror_h([
    "........",
    "........",
    "......OO",
    ".....Oww",
    "....Owww",
    "....Owww",
    "..O.Owww",
    ".OpOOwww",
    ".OppOOOO",
    ".Opppppp",
    "..Oppppp",
    "..Oppppp",
    "...Opppp",
    "..OOOOOO",
    ".....OOO",
    "........",
])

BOOK = _mirror_h([
    "........",
    "........",
    "..OOOOOO",
    ".Orrrrrr",
    ".Orwwrrr",
    ".OrwOrrr",
    ".Orwrrrr",
    ".OrwrrrG",
    ".Orwrrrr",
    ".Orwrrrr",
    ".Orwrrrr",
    ".Orwrrrr",
    ".OrwOrrr",
    ".OOOOPPP",
    "..OOOOOO",
    "........",
])

SPAWNER = _mirror_h([
    "........",
    "..OOOOOO",
    ".OSSSSSS",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".OSvvvvv",
    ".Odddddd",
    "..OOOOOO",
    "........",
])

CRATE_CLOSED = _mirror_h([
    "........",
    "........",
    "........",
    "..OOOOOO",
    ".Owwmmmm",
    ".OGmmmmm",
    ".OGmmmmG",
    ".OOOOOOO",
    ".OGmmmOG",
    ".OGmmmOO",
    ".OGmmmmO",
    ".OGmmmmO",
    ".OGmmmmm",
    ".OGddddd",
    "..OOOOOO",
    "........",
])

RTP_ORB = DISC14
END_ORB = DISC14

# ===========================================================================
# 4. NON-SYMMETRIC / DIRECTIONAL SPRITES (hand-mapped 16x16)
# ===========================================================================
# Right arrow: vertically symmetric around y=7.5, 3px shaft, crisp 9px chevron head
ARROW_RIGHT = _grid([
    "................",
    "................",
    "................",
    "........OO......",
    "........OhO.....",
    "........OhhO....",
    "..OOOOOOOhhhO...",
    "..OhhhhhhhhmmO..",
    "..OmmmmmmmmmmO..",
    "..OOOOOOOdddO...",
    "........OddO....",
    "........OdO.....",
    "........OO......",
    "................",
    "................",
    "................",
])

# Close / Confirm buttons: 14x14 beveled square (x,y 1..14)
BTN_SQUARE = _mirror_h([
    "........",
    "..OOOOOO",
    ".Ohhhhhh",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Ohmmmmm",
    ".Odddddd",
    "..OOOOOO",
    "........",
])
# Symmetric X: 2px diagonal arms from (4,4)/(11,4) to center (7,7)/(8,8)
X_MARK = _grid([
    "................",
    "................",
    "................",
    "................",
    "....OO....OO....",
    "....OwO..OwO....",
    ".....OwOOwO.....",
    "......OwwO......",
    "......OwwO......",
    ".....OwOOwO.....",
    "....OwO..OwO....",
    "....OO....OO....",
    "................",
    "................",
    "................",
    "................",
])
CHECK_MARK = _grid([
    "................",
    "................",
    "................",
    "................",
    "..........OOO...",
    ".........OwwO...",
    "........OwwO....",
    "...OO..OwwO.....",
    "..OwwOOwwO......",
    "...OwwOO........",
    "....OOO.........",
    "................",
    "................",
    "................",
    "................",
    "................",
])

# Final key: bow x=1..6 y=4..10 (7x7), shaft x=6..13 y=6..8, teeth x=10..11 & 12..13 y=9..11
KEY = _grid([
    "................",
    "................",
    "................",
    "...OOOO.........",
    "..OhhmmO........",
    ".OhwOOmmOOOOOOO.",
    ".OwO..OhhhhhhhO.",
    ".OwO..OmmmmmmmO.",
    ".OhwOOmmOOOOOOO.",
    "..OhhmmOOmO.OmO.",
    "...OOOO.OmO.OmO.",
    "........OdO.OdO.",
    ".........O...O..",
    "................",
    "................",
    "................",
])

SWORD = _grid([
    "................",
    "............OOO.",
    "...........OwiO.",
    "..........OwiO..",
    ".........OwiO...",
    "........OwiO....",
    ".......OwiO.....",
    "......OwiO......",
    "....OOwiOO......",
    "...OGGGGGgO.....",
    "....OggGGGgO....",
    "...OhdOOgOO.....",
    "..OOhdOOO.......",
    ".OGGOdO.........",
    "..OOOOO.........",
    "................",
])

BED = _grid([
    "................",
    "................",
    "................",
    "................",
    "................",
    ".OOO............",
    ".OmdO...........",
    ".OmdOOOOO.......",
    ".OmdOwwwwOOOOOO.",
    ".OmdOwwwwbbbbbO.",
    ".OOOOOOOOsssssO.",
    ".ObbbbbbbbDDDDO.",
    ".OOOOOOOOOOOOOO.",
    ".OmO........OmO.",
    ".OOO........OOO.",
    "................",
])

DISCORD = _mirror_h([
    "........",
    "........",
    "...OO...",
    "..ObbO..",
    "...ObbOO",
    "..Obbbbb",
    ".Obbwwwb",
    ".Obbwwwb",
    ".Obbbwwb",
    ".Obbbbbb",
    ".ObOwwww",
    "..OOOOOO",
    "..ObO...",
    "..OOO...",
    "........",
    "........",
])

CHAT = _grid([
    "................",
    "................",
    "................",
    "..OOOOOOOOOOO...",
    ".OhhhhhhhhhhmO..",
    ".OhmmmmmmmmmmdO.",
    ".OmwwOwwOwwOmdO.",
    ".OmwwOwwOwwOmdO.",
    ".OmmmmmmmmmmddO.",
    ".OmmmOOOOOOOOO..",
    ".OmmO...........",
    ".OmO............",
    "..O.............",
    "................",
    "................",
    "................",
])

FLAME_A = _mirror_h([
    "........",
    ".......O",
    "......Or",
    "......Or",
    ".....Oro",
    ".....Ory",
    "....Oryy",
    "...Oroyy",
    "..Oroyyy",
    "..Oroyyy",
    ".Orooyyy",
    ".OOOOOOO",
    ".OnNNnNN",
    ".Obbbbbb",
    "..OOOOOO",
    "........",
])
FLAME_B = _mirror_h([
    "........",
    "......OO",
    ".....Orr",
    ".....Oro",
    "....Orrr",
    "....Oroy",
    "....Oryy",
    "...Oryyy",
    "..Oroyyy",
    "..Oroyyy",
    ".Orooyyy",
    ".OOOOOOO",
    ".OnNNnNN",
    ".Obbbbbb",
    "..OOOOOO",
    "........",
])

# ===========================================================================
# Renderers (8-frame loops, frame 0 != frame 2 guaranteed)
# ===========================================================================
def _glint_sweep(rows: tuple[str, ...], f: int, track: list[tuple[int, int]], base: str = "h") -> tuple[str, ...]:
    """Light 1-2 interior pixels along a fixed highlight path; never touches 'O'."""
    pts: dict[tuple[int, int], str] = {}
    n = len(track)
    for k in (0, -1):
        x, y = track[(f + k) % n]
        if rows[y][x] not in (".", "O"):
            pts[(x, y)] = "w" if k == 0 else base
    return replace_at(rows, pts)


def _icon_settings(f: int) -> Image.Image:
    return paint(_settings_rows(f), SETTINGS_PAL)


def _icon_compass(f: int) -> Image.Image:
    return paint(_compass_rows(f), COMPASS_PAL)


def _icon_clock(f: int) -> Image.Image:
    return paint(_clock_rows(f), CLOCK_PAL)


def _icon_heart(f: int) -> Image.Image:
    # Beat: top-left shine grows on beat frames, plus 1px upward bob at peak
    dy = -1 if f in (2, 3) else 0
    rows = HEART
    if dy:
        rows = rows[1:] + ("." * 16,)
    pts = {(3, 6): "w"} if f in (1, 2, 3, 4) else {(3 + 0, 6): "h"}
    if dy:
        pts = {(x, y - 1): c for (x, y), c in pts.items() if y - 1 >= 0}
    return paint(replace_at(rows, pts), {**ROSE_P})


def _icon_vote(f: int) -> Image.Image:
    track = [(7, 3), (6, 4), (6, 5), (4, 6), (3, 6), (5, 7), (6, 8), (7, 3)]
    return paint(_glint_sweep(VOTE_STAR, f, track), GOLD_P)


def _icon_shop(f: int) -> Image.Image:
    track = [(6, 3), (5, 4), (4, 5), (5, 5), (6, 4), (7, 3), (6, 3), (5, 4)]
    return paint(_glint_sweep(EMERALD, f, track), MINT_P)


def _icon_shard(f: int) -> Image.Image:
    pal = {"w": "#F5D0FE", "i": "#E9D5FF", "l": "#C084FC", "d": "#7C3AED", "h": "#FFFFFF"}
    track = [(7, 2), (6, 3), (5, 4), (4, 5), (4, 6), (4, 7), (5, 4), (6, 3)]
    rows = _glint_sweep(SHARD, f, track, base="i")
    tx, ty = track[f % 8]
    rows = replace_at(rows, {(tx, ty): "h"})
    return paint(rows, pal)


def _icon_trophy(f: int) -> Image.Image:
    track = [(5, 2), (6, 3), (6, 4), (6, 5), (6, 6), (6, 7), (7, 8), (5, 2)]
    return paint(_glint_sweep(TROPHY, f, track), GOLD_P)


def _icon_skull(f: int) -> Image.Image:
    pal = {"w": "#F8FAFC", "d": "#CBD5E1", "o": "#1E293B", "r": "#FB7185"}
    rows = SKULL
    if f in (2, 3, 4, 5):
        # Subtle red ember inside bottom of BOTH eye sockets (symmetric!)
        rows = replace_at(rows, {(4, 7): "r", (5, 7): "r", (10, 7): "r", (11, 7): "r"})
    return paint(rows, pal)


def _icon_profile(f: int) -> Image.Image:
    pal = {**GOLD_P, "G": "#FDE047", "i": "#7DD3FC", "w": "#E0F2FE", "m": "#FACC15"}
    vx = (6, 6, 7, 8, 9, 9, 8, 7)[f % 8]
    pts = {(x, y): "i" for x in range(6, 10) for y in (8, 9)}
    pts[(vx, 8)] = "w"
    if f % 2 == 0:
        pts[(max(6, vx - 1), 9)] = "w"
    return paint(replace_at(PROFILE_HELM, pts), pal)


_SHELL_RIDGES = {
    8: "llpp",
    9: "llppppllpppp",
    10: "llppllppllpp",
    11: "lpplpplppl",
    12: "dddddddd",
}


def _icon_pearl(f: int) -> Image.Image:
    pal = {
        "w": "#FFFFFF", "c": "#E0F2FE", "i": "#BAE6FD",
        "l": "#F9A8D4", "p": "#F472B6", "d": "#DB2777",
    }
    pts: dict[tuple[int, int], str] = {}
    for y in range(2, 8):
        for x in range(4, 12):
            if PEARL_SHELL[y][x] == "w":
                if x <= 6 and y <= 4:
                    pts[(x, y)] = "w"
                elif x >= 9 or y >= 6:
                    pts[(x, y)] = "i"
                else:
                    pts[(x, y)] = "c"
    for y, pat in _SHELL_RIDGES.items():
        x0 = (16 - len(pat)) // 2
        for dx, ch in enumerate(pat):
            if PEARL_SHELL[y][x0 + dx] == "p":
                pts[(x0 + dx, y)] = ch
    # Shell top rim highlight on left lobe
    pts[(2, 7)] = "l"
    track = [(6, 3), (7, 3), (8, 3), (6, 4), (7, 4), (8, 4), (6, 3), (7, 3)]
    gx, gy = track[f % 8]
    pts[(gx, gy)] = "w"
    return paint(replace_at(PEARL_SHELL, pts), pal)


def _icon_book(f: int) -> Image.Image:
    pal = {**WOOD_P, "r": "#E11D48", "w": "#FDA4AF", "G": "#FACC15", "P": "#FEF3C7"}
    pts = {}
    # Gold bookmark tip peeks 1px further at bottom on even/odd phases (stays inside y<=13)
    if f % 4 in (1, 2):
        pts[(12, 11)] = "G"
    else:
        pts[(12, 11)] = "r"
    pts[(8, 6)] = "G"
    pts[(7, 7)] = "G"; pts[(8, 7)] = "w" if f % 4 in (1, 2) else "G"; pts[(9, 7)] = "G"
    pts[(8, 8)] = "G"
    pts[(4, 5)] = "G" if f < 4 else "w"
    return paint(replace_at(BOOK, pts), pal)


def _icon_spawner(f: int) -> Image.Image:
    pal = {
        "S": "#CBD5E1", "B": "#94A3B8", "d": "#475569", "v": "#18122B",
        "l": "#A855F7", "L": "#F0ABFC", "p": "#7E22CE", "w": "#FAE8FF",
    }
    pts: dict[tuple[int, int], str] = {}
    # Mini purple mob-flame in the center 4x4 window (x=6..9, y=6..9)
    flame = [
        "lLLp",
        "LwLl",
        "lLLl",
        "pllp",
    ]
    shift = f % 4
    for dy, row in enumerate(flame):
        for dx, ch in enumerate(row):
            c = ch
            if ch == "L" and (dx + dy + shift) % 3 == 0:
                c = "w"
            elif ch == "l" and (dx * 2 + dy + shift) % 4 == 0:
                c = "L"
            pts[(6 + dx, 6 + dy)] = c
    # Upper flame tongue inside top-center cell (y=4)
    pts[(7, 4)] = "L" if f % 2 == 0 else "l"
    pts[(8, 4)] = "l" if f % 2 == 0 else "L"
    # Iron cage bars IN FRONT: vertical x=5 & x=10, horizontal y=5 & y=10
    for i in range(3, 13):
        pts[(5, i)] = "B"
        pts[(10, i)] = "B"
        pts[(i, 5)] = "B"
        pts[(i, 10)] = "B"
    for bx, by in ((5, 5), (5, 10), (10, 5), (10, 10)):
        pts[(bx, by)] = "S"
    return paint(replace_at(SPAWNER, pts), pal)


def _icon_crate(f: int) -> Image.Image:
    pal = {**WOOD_P, "w": "#EAB308", "G": "#FDE047", "g": "#FACC15", "m": "#9A5A32", "d": "#6E3A1E"}
    pts = {(7, 8): "w" if f % 4 in (1, 2) else "g", (8, 8): "w" if f % 4 in (1, 2) else "g"}
    if f in (2, 3, 4, 5):
        for x in range(3, 13):
            if CRATE_CLOSED[7][x] == "O":
                pts[(x, 7)] = "G"
    return paint(replace_at(CRATE_CLOSED, pts), pal)


_SWIRL_ARM = {(5, 5), (4, 5), (4, 6), (6, 4)}


def _icon_rtp(f: int) -> Image.Image:
    pal = {**SKY_P, "t": "#0D9488", "T": "#CCFBF1", "c": "#14B8A6"}
    pts: dict[tuple[int, int], str] = {}
    for y in range(3, 13):
        for x in range(3, 13):
            if DISC14[y][x] in (".", "O"):
                continue
            r2 = (x - 7.5) ** 2 + (y - 7.5) ** 2
            pts[(x, y)] = "c" if r2 <= 12.5 else "d"
    spin = (f // 2) % 4
    for k in range(4):
        col = "w" if k == spin else "T"
        for x, y in _SWIRL_ARM:
            rx, ry = _rot90(x, y, k)
            pts[(rx, ry)] = col
    for cx_, cy_ in ((7, 7), (8, 7), (7, 8), (8, 8)):
        pts[(cx_, cy_)] = "w" if f % 2 == 0 else "T"
    return paint(replace_at(RTP_ORB, pts), pal)


def _icon_end_eye(f: int) -> Image.Image:
    pal = {"h": "#A7F3D0", "m": "#10B981", "d": "#047857", "g": "#FDE047", "p": "#064E3B", "w": "#FFFFFF"}
    pts: dict[tuple[int, int], str] = {}
    # Gold/green Eye of Ender iris (horizontal almond in center)
    for y in range(6, 10):
        for x in range(4, 12):
            if (x, y) in ((4, 6), (11, 6), (4, 9), (11, 9)):
                continue
            pts[(x, y)] = "g" if y in (6, 9) else "h"
    dx = (-1, 0, 1, 1, 1, 0, -1, -1)[f % 8]
    for y in range(6, 10):
        pts[(7 + dx, y)] = "p"
        pts[(8 + dx, y)] = "p"
    pts[(6, 7)] = "w"
    return paint(replace_at(END_ORB, pts), pal)


def _icon_arrow(direction: str, enabled: bool, f: int) -> Image.Image:
    rows = ARROW_RIGHT if direction == "next" else mirror_cols(ARROW_RIGHT)
    if enabled:
        dx = (0, 1, 1, 1, 0, -1, -1, -1)[f % 8]
        if direction != "next":
            dx = -dx
        rows = shift_x(rows, dx)
    pal = SKY_P if enabled else SLATE_P
    if direction == "back":
        pal = GOLD_P
    if not enabled:
        pal = {"h": "#CBD5E1", "m": "#94A3B8", "d": "#64748B", "w": "#E2E8F0"}
    return paint(rows, pal)


def _icon_button(kind: str, f: int) -> Image.Image:
    pal = MINT_P if kind == "confirm_yes" else ROSE_P
    mark = CHECK_MARK if kind == "confirm_yes" else X_MARK
    rows = list(BTN_SQUARE)
    if f % 4 in (1, 2):
        # Crisp top-edge bevel shine pulses between h and w (stays inside bevel)
        r2 = list(rows[2])
        for x in range(4, 10):
            r2[x] = "w"
        rows[2] = "".join(r2)
    merged = tuple(rows)
    pts = {(x, y): mark[y][x] for y in range(16) for x in range(16) if mark[y][x] == "w"}
    # Mark outline pixels stay dark ink 'O' so the white glyph reads crisply
    for y in range(16):
        for x in range(16):
            if mark[y][x] == "O":
                pts[(x, y)] = "O"
    return paint(replace_at(merged, pts), pal)


def _icon_key(f: int) -> Image.Image:
    track = [(7, 6), (8, 6), (9, 6), (10, 6), (11, 6), (12, 6), (3, 4), (2, 5)]
    return paint(_glint_sweep(KEY, f, track), GOLD_P)


def _icon_sword(f: int) -> Image.Image:
    pal = {
        "c": "#E0F2FE", "w": "#FFFFFF", "i": "#93C5FD", "m": "#60A5FA",
        "G": "#FDE047", "g": "#EAB308", "h": "#B45309", "d": "#78350F",
    }
    track = [(12, 2), (11, 3), (10, 4), (9, 5), (8, 6), (7, 7), (6, 8), (11, 3)]
    base = swap_char(SWORD, {"w": "c"})
    return paint(_glint_sweep(base, f, track, base="c"), pal)


def _icon_bed(f: int) -> Image.Image:
    pal = {
        "m": "#9A5A32", "d": "#6E3A1E", "w": "#F8FAFC",
        "b": "#38BDF8", "s": "#7DD3FC", "D": "#0369A1",
    }
    track = [(3, 11), (4, 11), (5, 11), (6, 11), (7, 11), (8, 11), (9, 11), (6, 11)]
    return paint(_glint_sweep(BED, f, track, base="b"), pal)


def _icon_nether(f: int) -> Image.Image:
    pal = {
        "r": "#E11D48", "o": "#F97316", "y": "#FDE047", "w": "#FFF7AE",
        "n": "#7F1D1D", "N": "#991B1B", "b": "#450A0A",
    }
    rows = FLAME_A if f // 2 % 2 == 0 else FLAME_B
    if f % 2 == 1:
        rows = replace_at(rows, {(6, 6): "w"})
    return paint(rows, pal)


def _icon_discord(f: int) -> Image.Image:
    pal = {"b": "#5865F2", "w": "#FFFFFF", "h": "#A5B4FC"}
    rows = DISCORD
    pts: dict[tuple[int, int], str] = {}
    if f in (1, 2):
        # Horn-tip shine before the blink
        pts[(3, 3)] = "h"
        pts[(12, 3)] = "h"
    if f in (3, 4):
        # Friendly blink: eyes become 1-row happy arcs (symmetric)
        for x in (4, 5, 6, 9, 10, 11):
            pts[(x, 6)] = "b"
            pts[(x, 7)] = "b"
        for x in (5, 6, 9, 10):
            pts[(x, 8)] = "b"
        for x in (4, 5, 10, 11):
            pts[(x, 7)] = "w"
    return paint(replace_at(rows, pts), pal)


def _icon_chat(f: int) -> Image.Image:
    pal = {**SKY_P}
    active = (1, 2, 3, 3, 3, 2, 1, 1)[f % 8]
    pts = {}
    for i, dx in enumerate((4, 7, 10)):
        col = "w" if i < active else "d"
        pts[(dx, 6)] = col; pts[(dx + 1, 6)] = col
        pts[(dx, 7)] = col; pts[(dx + 1, 7)] = col
    return paint(replace_at(CHAT, pts), pal)


def _icon_wave_filler(f: int) -> Image.Image:
    im = Image.new("RGBA", (16, 16), AQUA_FILL)
    px = im.load()
    for i in range(16):
        px[i, 0] = AQUA_BEVEL
        px[0, i] = AQUA_BEVEL
        px[i, 15] = AQUA_LO
        px[15, i] = AQUA_LO
    for bx, by in ((2, 10), (8, 4), (11, 12)):
        for k in range(3):
            x = (bx + f + k) % 14 + 1
            y = by - k
            if 1 <= y <= 14:
                px[x, y] = AQUA_CAUSTIC
    return im


# ===========================================================================
# v4.0 ADDITIONS — anchor, skill (AuraSkills), mana, food, map, sort
# ===========================================================================

ANCHOR_H = [
    "........",
    ".....OOO",
    "....OOhw",
    "....OOhm",
    ".....OOO",
    "......Oh",
    "...OOOOO",
    "...Ohhhh",
    "...OOOOO",
    "......Oh",
    "...O..Oh",
    "..OOO.Oh",
    ".OhhOOhh",
    ".OOOOOOO",
    "..OOOOOO",
    "........",
]
ANCHOR_BASE = swap_char(_mirror_h(ANCHOR_H), {"h": "m", "w": "h"})
# Shade right half (top-left light / bottom-right brass shade) while keeping silhouette & O symmetric.
ANCHOR_SHADED = tuple(
    r[:8] + r[8:].translate(str.maketrans({"m": "d", "h": "m"}))
    for r in ANCHOR_BASE
)


def _icon_anchor(f: int) -> Image.Image:
    glints = [(6, 2), (7, 2), (4, 7), (5, 7), (6, 7), (7, 10), (3, 12), (12, 12)]
    pts: dict[tuple[int, int], str] = {(7, 2): "h", (8, 2): "m"}
    gx, gy = glints[f % 8]
    if ANCHOR_SHADED[gy][gx] not in (".", "O"):
        pts[(gx, gy)] = "w"
    return paint(replace_at(ANCHOR_SHADED, pts), {**GOLD_P, "s": GOLD_P["s"]})


SKILL_Q = [
    "........",
    "........",
    ".......O",
    "......Oh",
    "....OOhm",
    "..OOOhmm",
    ".Ohhhhmm",
    ".Ohwwwww",
]
SKILL_BASE = _quad(SKILL_Q)


def _icon_skill(f: int) -> Image.Image:
    pal = {"h": "#C084FC", "m": "#8B5CF6", "w": "#FDE047", "c": "#67E8F9", "W": "#FFFFFF"}
    rows = swap_char(SKILL_BASE, {"w": "c"})
    # Pulsing gold core 4x4 + rotating cardinal white sparkles (all strictly interior)
    core = [(x, y) for y in (6, 7, 8, 9) for x in (6, 7, 8, 9)]
    pts = {p: ("w" if (f + p[0] + p[1]) % 3 else "W") for p in core}
    sparks = [((7, 3), (8, 3)), ((11, 7), (11, 8)), ((7, 12), (8, 12)), ((4, 7), (4, 8))]
    for i, pair in enumerate(sparks):
        if (f // 2) % 4 == i:
            for p in pair:
                if rows[p[1]][p[0]] not in (".", "O"):
                    pts[p] = "W"
    return paint(replace_at(rows, pts), pal)


MANA_H = [
    "........",
    "........",
    ".......O",
    "......Oh",
    "......Oh",
    ".....Ohc",
    "....Ohcc",
    "...Ohccc",
    "...Owcmm",
    "..Ohcccm",
    "..Occcmm",
    "..Occmmm",
    "...Ocmmm",
    "....Ommm",
    ".....OOO",
    "........",
]
MANA_BASE = _mirror_h(MANA_H)


def _icon_mana(f: int) -> Image.Image:
    pal = {"h": "#A5F3FC", "c": "#22D3EE", "m": "#0284C7", "w": "#FFFFFF", "l": "#67E8F9"}
    track = [(4, 8), (5, 8), (5, 9), (6, 9), (6, 10), (7, 10), (7, 11), (8, 11)]
    pts: dict[tuple[int, int], str] = {(4, 8): "l", (5, 8): "h"}
    tx, ty = track[f % 8]
    pts[(tx, ty)] = "w"
    # Gentle inner tide band rises/falls 1px inside lower half
    band_y = 10 + (1 if f % 4 in (1, 2) else 0)
    for x in range(3, 13):
        if MANA_BASE[band_y][x] in ("c", "m"):
            pts[(x, band_y)] = "c"
    return paint(replace_at(MANA_BASE, pts), pal)


FOOD = _grid([
    "................",
    "................",
    "................",
    "......OOOOOO....",
    "...OOOOhhhhOOO..",
    "..OmmOOddddddO..",
    ".OmhhOdddddpwO..",
    ".OmmhOddddddpO..",
    ".OmmhOddddddO...",
    "..OmmOOmmmmmmO..",
    "...OOOOmmmmOOO..",
    "......OOOOOO....",
    "................",
    "................",
    "................",
    "................",
])


def _icon_food(f: int) -> Image.Image:
    pal = {"h": "#FDE68A", "m": "#D97706", "d": "#F59E0B", "p": INK_ICON, "w": "#FFFFFF", "l": "#FEF3C7"}
    pts: dict[tuple[int, int], str] = {}
    sweep = (7, 8, 9, 10, 9, 8, 7, 6)[f % 8]
    for dy in (7, 8):
        pts[(sweep, dy)] = "l"
        if sweep + 1 <= 10:
            pts[(sweep + 1, dy)] = "h"
    return paint(replace_at(FOOD, pts), pal)


MAP = _grid([
    "................",
    "................",
    "...OOOOOOOOOO...",
    "..OhhhhhhhhhwO..",
    "..OhmccmmmccwO..",
    "..OhmcccmmcwwO..",
    "..OhmmccrccmwO..",
    "..OhmccrrrcmwO..",
    "..OhmcmmrcmmwO..",
    "..OhccmmmccmwO..",
    "..OhmcccmcmmwO..",
    "..OhmmmcmmmcwO..",
    "..OdmmmmmmmmdO..",
    "..OOOOOOOOOOOO..",
    "...OOOOOOOOOO...",
    "................",
])


def _icon_map(f: int) -> Image.Image:
    pal = {
        "h": "#FFF8E2", "m": "#F3E3B8", "d": "#C6A76D", "w": "#E7D29E",
        "c": "#38BDF8", "r": "#E11D48", "g": "#FACC15", "G": "#FFF7AE",
    }
    route = [(8, 10), (7, 9), (6, 8), (6, 7), (7, 6)]
    pts: dict[tuple[int, int], str] = {}
    for i, (x, y) in enumerate(route):
        if MAP[y][x] in ("m", "w", "c"):
            pts[(x, y)] = "G" if i == (f % len(route)) else "g"
    return paint(replace_at(MAP, pts), pal)


SORT_H = [
    "........",
    "........",
    ".OOOOOOO",
    ".Ohhhhhh",
    ".OOOOOOO",
    "..Ommmmm",
    "...Ommmm",
    "....Ommm",
    ".....Omm",
    ".....OOm",
    "......Oh",
    "......Oh",
    "......Oh",
    "......OO",
    "........",
    "........",
]
SORT_BASE = _mirror_h(SORT_H)


def _icon_sort(f: int) -> Image.Image:
    pal = {**SLATE_P, "g": "#FACC15", "G": "#FFF7AE"}
    pts: dict[tuple[int, int], str] = {}
    dy = (0, 0, 1, 1, 2, 2, 1, 0)[f % 8]
    for y, xs in ((6 + dy, (6, 7, 8, 9)), (7 + dy, (7, 8))):
        for x in xs:
            if SORT_BASE[y][x] not in (".", "O"):
                pts[(x, y)] = "G" if y == 7 + dy else "g"
    # Static lower chevron tip at spout entrance so all 8 frames read as 'sort down'
    pts[(7, 9)] = "g"
    pts[(8, 9)] = "g"
    return paint(replace_at(SORT_BASE, pts), pal)


_RENDERERS = {
    "anchor": _icon_anchor,
    "skill": _icon_skill,
    "mana": _icon_mana,
    "food": _icon_food,
    "map": _icon_map,
    "sort": _icon_sort,
    "settings": _icon_settings,
    "compass": _icon_compass,
    "clock": _icon_clock,
    "heart": _icon_heart,
    "vote": _icon_vote,
    "shop": _icon_shop,
    "shard": _icon_shard,
    "trophy": _icon_trophy,
    "skull": _icon_skull,
    "profile": _icon_profile,
    "pearl": _icon_pearl,
    "book": _icon_book,
    "spawner": _icon_spawner,
    "crate": _icon_crate,
    "rtp": _icon_rtp,
    "end_eye": _icon_end_eye,
    "key": _icon_key,
    "sword": _icon_sword,
    "bed": _icon_bed,
    "nether": _icon_nether,
    "discord": _icon_discord,
    "chat": _icon_chat,
    "wave_filler": _icon_wave_filler,
}


def render_icon(key: str, frame: int) -> Image.Image:
    if key == "filler":
        return Image.new("RGBA", (16, 16), TRANSPARENT)
    if key in _RENDERERS:
        return _RENDERERS[key](frame)
    if key == "coin":
        return _icon_coin(frame)
    if key in ("next", "next_off"):
        return _icon_arrow("next", key == "next", frame)
    if key in ("prev", "prev_off"):
        return _icon_arrow("prev", key == "prev", frame)
    if key == "back":
        return _icon_arrow("back", True, frame)
    if key in ("close", "confirm_no", "confirm_yes"):
        return _icon_button(key, frame)
    raise KeyError(f"Unknown GUI item: {key}")


# Coin: symmetric 12x12 gold coin with embossed '$' + spin widths (12, 10, 6, 2, 6, 10, 12, 10)
COIN_FACE = _quad([
    "........",
    "........",
    ".....OOO",
    "...OOhhd",
    "..Owhmdd",
    "..Ohmddd",
    "..Ohdddd",
    "..Ohdddd",
])


def _coin_rows(f: int) -> tuple[str, ...]:
    w = (12, 10, 6, 4, 6, 10, 12, 10)[f % 8]
    if w == 12:
        rows = COIN_FACE
        pts = {}
        # Flat warm gold face so the embossed '$' pops cleanly
        for y in range(3, 13):
            for x in range(3, 13):
                if COIN_FACE[y][x] in ("h", "m", "d"):
                    pts[(x, y)] = "m"
        dollar = [
            "..dd..",
            ".dddd.",
            ".dd...",
            "..dd..",
            "...dd.",
            ".dddd.",
            "..dd..",
        ]
        for ey, er in enumerate(dollar):
            for ex, ch in enumerate(er):
                if ch == "d":
                    pts[(5 + ex, 4 + ey)] = "d"
        # Top-left specular rim pixels
        pts[(4, 4)] = "h"; pts[(5, 3)] = "h"; pts[(6, 3)] = "h"
        if f == 0:
            pts[(4, 4)] = "w"; pts[(5, 3)] = "w"
        return replace_at(rows, pts)
    # Narrowed spin frames: crop symmetric center columns from COIN_FACE (no subpixel noise)
    x0 = 8 - w // 2
    out = []
    for y in range(16):
        seg = COIN_FACE[y][x0 : x0 + w]
        if w >= 4 and any(c != "." for c in seg) and "O" not in seg:
            seg = "O" + seg[1:-1] + "O"
        elif w == 2:
            seg = "Om" if any(c != "." for c in seg) else ".."
            if y in (2, 13):
                seg = "OO"
        out.append("." * x0 + seg + "." * (16 - x0 - w))
    rows = tuple(out)
    if f in (2, 3, 4):
        rows = replace_at(rows, {(x0 + 1, 4): "w", (x0 + 1, 5): "w"})
    return rows


def _icon_coin(f: int) -> Image.Image:
    return paint(_coin_rows(f), GOLD_P)
