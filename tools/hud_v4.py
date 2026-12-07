"""CipiSMP v4.0 Two-Tier RPG HUD (original Nautical-Medieval pixel art).

Tier A (ZERO extra plugin — ships inside the main CraftEngine cipi_gui pack):
  Exact-size vanilla HUD sprite overrides under assets/minecraft/textures/gui/sprites/hud/:
    hotbar.png (182x22), hotbar_selection.png (24x23), hotbar_offhand_left/right.png (29x24),
    experience_bar_background/progress.png (182x5), heart/* (9x9), food_* (9x9), armor_* (9x9), air*.png (9x9).
  Alpha is strictly {0, 255}; no nine-slice .mcmeta files are touched. Positions stay vanilla,
  so it never desyncs on Java OR Geyser/Bedrock. Text actionbar comes from AuraSkills.

Tier B (OPTIONAL BetterHud add-on — separate ZIP so it never fights CraftEngine hosting):
  - Top-left 'Captain Card': player head, rank, name, XYZ, world, level & Vault balance.
  - Above-hotbar 'Harbor Watch' MMORPG plate: red HP ([health]/[max_health]), cyan AuraSkills Mana
    (PAPI task -> [number:cipi_mana]/[number:cipi_mana_max] via class: placeholder listener),
    amber Food ([food]/20), and teal-mint Level ([level]) + skill XP bar.
  - BetterHud's built-in CraftEngineCompatibility merges its build ZIP into CraftEngine when
    merge-with-external-resources: true & enable-self-host: false (no second pack server!).
"""
from __future__ import annotations

from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from .gui_palette import (
    AQUA_OUTLINE,
    BRASS_DEEP,
    BRASS_HI,
    BRASS_LO,
    BRASS_MID,
    CHART_WELL,
    CHART_WELL_HI,
    CHART_WELL_LO,
    CRIMSON_HI,
    CRIMSON_LO,
    CRIMSON_MID,
    ICE,
    INK,
    LILAC,
    MINT,
    ROPE_HI,
    ROPE_LO,
    ROPE_MID,
    TEAL_HI,
    TEAL_LO,
    TEAL_MID,
    TRANSPARENT,
    WALNUT_DARK,
    WALNUT_DEEP,
    WALNUT_HI,
    WALNUT_MID,
    WALNUT_OUTLINE,
    WHITE,
    RGBA,
    chamfer_rect,
    rgba,
)
from .gui_scenes import draw_brass_stud, draw_rope_v, draw_text_5x5

VANILLA_HUD_REL = "assets/minecraft/textures/gui/sprites/hud"

# Exact vanilla canvas contract (verified against 1.21.4..26.3 gui/sprites/hud).
VANILLA_HUD_SIZES: dict[str, tuple[int, int]] = {
    "hotbar.png": (182, 22),
    "hotbar_selection.png": (24, 23),
    "hotbar_offhand_left.png": (29, 24),
    "hotbar_offhand_right.png": (29, 24),
    "experience_bar_background.png": (182, 5),
    "experience_bar_progress.png": (182, 5),
    "air.png": (9, 9),
    "air_bursting.png": (9, 9),
    "armor_empty.png": (9, 9),
    "armor_half.png": (9, 9),
    "armor_full.png": (9, 9),
    "food_empty.png": (9, 9),
    "food_full.png": (9, 9),
    "food_half.png": (9, 9),
    "food_empty_hunger.png": (9, 9),
    "food_full_hunger.png": (9, 9),
    "food_half_hunger.png": (9, 9),
    **{
        f"heart/{name}.png": (9, 9)
        for name in (
            "container", "container_blinking", "container_hardcore", "container_hardcore_blinking",
            "full", "half", "full_blinking", "half_blinking",
            "hardcore_full", "hardcore_half", "hardcore_full_blinking", "hardcore_half_blinking",
            "poisoned_full", "poisoned_half", "poisoned_full_blinking", "poisoned_half_blinking",
            "withered_full", "withered_half", "withered_full_blinking", "withered_half_blinking",
            "absorbing_full", "absorbing_half",
            "frozen_full", "frozen_half", "frozen_full_blinking", "frozen_half_blinking",
        )
    },
}


def _paint_grid(rows: tuple[str, ...] | list[str], pal: dict[str, RGBA]) -> Image.Image:
    im = Image.new("RGBA", (len(rows[0]), len(rows)), TRANSPARENT)
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[x, y] = pal[ch]
    return im


# 9x9 hand-placed heart (1px safe margin on all sides)
_HEART = (
    ".........",
    ".OOO.OOO.",
    "OhhhOhhmO",
    "OhwhhhmmO",
    "OhhhhmmmO",
    ".OhhhmmO.",
    "..OhmmO..",
    "...OmO...",
    ".........",
)
# Exact 9-char symmetric hollow heart rows (explicit, no string tricks)
_HEART_EMPTY = (
    ".........",
    ".OOO.OOO.",
    "OdddOdddO",
    "OdwdddwdO",
    "OdddddddO",
    ".OdddddO.",
    "..OdddO..",
    "...OdO...",
    ".........",
)


def _heart_variant(kind: str) -> Image.Image:
    pal = {
        "O": WALNUT_OUTLINE, "d": WALNUT_DEEP, "w": WALNUT_DARK,
        "h": CRIMSON_HI, "m": CRIMSON_MID, "W": WHITE,
    }
    if "poisoned" in kind:
        pal.update(h=rgba("#BEF264"), m=rgba("#65A30D"))
    elif "withered" in kind:
        pal.update(h=rgba("#64748B"), m=rgba("#1E293B"))
    elif "absorbing" in kind:
        pal.update(h=BRASS_HI, m=BRASS_MID)
    elif "frozen" in kind:
        pal.update(h=ICE, m=rgba("#0284C7"))
    elif "hardcore" in kind:
        pal.update(h=rgba("#FB7185"), m=rgba("#9F1239"))
    if "blinking" in kind and "container" not in kind:
        pal.update(h=WHITE, m=rgba("#FECDD3"))
    if kind.startswith("container"):
        return _paint_grid(_HEART_EMPTY, pal)
    half = "half" in kind
    out: list[str] = []
    for y, row in enumerate(_HEART):
        chars = list(row)
        for x, ch in enumerate(row):
            if half and x >= 4 and ch in ("h", "m", "W"):
                chars[x] = "w" if ch == "m" else "d"
            elif ch == "W" or (x == 3 and y == 3 and ch == "h"):
                chars[x] = "W"
        out.append("".join(chars))
    return _paint_grid(tuple(out), pal)


_FOOD = (
    ".........",
    ".....OOO.",
    "....OhaoO",
    "...OhhaoO",
    "..OhaaoO.",
    ".OhaaoO..",
    "OhoooO...",
    ".ObwO....",
    "..OO.....",
)
_FOOD_HALF = tuple(
    "".join(("d" if x <= 3 and ch in ("h", "a") else ("w" if x <= 3 and ch == "o" else ch)) for x, ch in enumerate(r))
    for r in _FOOD
)
_FOOD_EMPTY = (
    ".........",
    ".....OOO.",
    "....OddwO",
    "...Oddd wO".replace(" ", ""),
    "..OdddwO.",
    ".OdddwO..",
    "OwdwwO...",
    ".ObwO....",
    "..OO.....",
)

_ARMOR = (
    ".........",
    ".OO...OO.",
    "OhhO.OhmO",
    "OhhhOhmmO",
    ".OhhhhmO.",
    ".OhbhbmO.",
    ".OhhhhmO.",
    ".OOOOOOO.",
    ".........",
)
_ARMOR_HALF = tuple(
    "".join(("d" if x >= 5 and ch in ("h", "b") else ("w" if x >= 5 and ch == "m" else ch)) for x, ch in enumerate(r))
    for r in _ARMOR
)
_ARMOR_EMPTY = (
    ".........",
    ".OO...OO.",
    "OddO.OdwO",
    "OdddOdw dO".replace(" ", ""),
    ".OdddwdO.",
    ".OdwdwdO.",
    ".OdddwdO.",
    ".OOOOOOO.",
    ".........",
)

# Clean symmetric 9x9 bubble
_BUBBLE = (
    ".........",
    "...OOO...",
    "..OWchO..",
    ".OWcchmO.",
    ".OcccmmO.",
    ".OccmmmO.",
    "..OmmmO..",
    "...OOO...",
    ".........",
)


def render_vanilla_hud_sprites() -> dict[str, Image.Image]:
    """Return {relative_path_under_hud: exact-size RGBA image} with alpha in {0,255}."""
    out: dict[str, Image.Image] = {}

    # 1. Hotbar 182x22: item i sits at (3 + 20*i, 3) [16x16]
    hb = Image.new("RGBA", (182, 22), TRANSPARENT)
    d = ImageDraw.Draw(hb)
    chamfer_rect(d, 0, 0, 181, 21, 2, WALNUT_OUTLINE)
    d.rectangle((2, 1, 179, 20), fill=WALNUT_MID)
    d.line((2, 1, 179, 1), fill=BRASS_MID)
    d.line((2, 20, 179, 20), fill=WALNUT_DEEP)
    for i in range(9):
        cx = 2 + 20 * i  # cell 2..21 -> interior item 3..18, plus right border 19..21 shared
        d.rectangle((cx, 2, cx + 17, 19), fill=WALNUT_DEEP)
        d.line((cx, 2, cx + 16, 2), fill=WALNUT_OUTLINE)
        d.line((cx, 2, cx, 18), fill=WALNUT_OUTLINE)
        d.rectangle((cx + 1, 3, cx + 16, 18), fill=CHART_WELL)
        d.line((cx + 1, 18, cx + 16, 18), fill=CHART_WELL_HI)
        d.line((cx + 16, 3, cx + 16, 18), fill=CHART_WELL_HI)
        d.line((cx + 1, 3, cx + 15, 3), fill=CHART_WELL_LO)
        if i < 8:
            d.point((cx + 19, 10), fill=BRASS_MID)
            d.point((cx + 19, 11), fill=BRASS_LO)
    out["hotbar.png"] = hb

    # 2. Selection 24x23: brass 4-corner nautical reticle (center transparent)
    sel = Image.new("RGBA", (24, 23), TRANSPARENT)
    sd = ImageDraw.Draw(sel)
    for x0, y0, sx, sy in ((0, 0, 1, 1), (17, 0, -1, 1), (0, 16, 1, -1), (17, 16, -1, -1)):
        pts = [(0, 0), (6, 0), (6, 1), (2, 1), (2, 2), (1, 2), (1, 6), (0, 6)]
        for px0, py0 in pts:
            x, y = x0 + sx * px0, y0 + sy * py0
            sd.point((x, y), fill=BRASS_HI if py0 == 0 and px0 < 4 else BRASS_MID)
    sd.line((10, 0, 13, 0), fill=BRASS_HI)
    sd.point((11, 1), fill=BRASS_MID); sd.point((12, 1), fill=BRASS_MID)
    sd.line((10, 22, 13, 22), fill=BRASS_LO)
    out["hotbar_selection.png"] = sel

    # 3. Offhand sheaths 29x24 (open interior around vanilla offhand item at (7,4))
    for side in ("left", "right"):
        oh = Image.new("RGBA", (29, 24), TRANSPARENT)
        od = ImageDraw.Draw(oh)
        if side == "left":
            od.line((4, 0, 28, 0), fill=WALNUT_OUTLINE); od.line((4, 23, 28, 23), fill=WALNUT_OUTLINE)
            od.line((0, 4, 0, 19), fill=WALNUT_OUTLINE)
            for k in range(4):
                od.point((k, 3 - k), fill=WALNUT_OUTLINE); od.point((k, 20 + k), fill=WALNUT_OUTLINE)
                od.point((k + 1, 3 - k), fill=BRASS_LO); od.point((k + 1, 19 + k), fill=WALNUT_DARK)
        else:
            od.line((0, 0, 24, 0), fill=WALNUT_OUTLINE); od.line((0, 23, 24, 23), fill=WALNUT_OUTLINE)
            od.line((28, 4, 28, 19), fill=WALNUT_OUTLINE)
            for k in range(4):
                od.point((28 - k, 3 - k), fill=WALNUT_OUTLINE); od.point((28 - k, 20 + k), fill=WALNUT_OUTLINE)
                od.point((27 - k, 3 - k), fill=BRASS_LO); od.point((27 - k, 19 + k), fill=WALNUT_DARK)
        out[f"hotbar_offhand_{side}.png"] = oh

    # 4. XP bar 182x5: walnut/brass channel + teal-mint Aura progress
    xbg = Image.new("RGBA", (182, 5), TRANSPARENT)
    xd = ImageDraw.Draw(xbg)
    xd.rectangle((0, 1, 181, 3), fill=WALNUT_OUTLINE)
    xd.line((1, 1, 180, 1), fill=BRASS_LO)
    xd.line((1, 2, 180, 2), fill=WALNUT_DEEP)
    xd.line((1, 3, 180, 3), fill=WALNUT_DARK)
    out["experience_bar_background.png"] = xbg
    xp = Image.new("RGBA", (182, 5), TRANSPARENT)
    xpd = ImageDraw.Draw(xp)
    for x in range(1, 181):
        xpd.point((x, 1), fill=TEAL_HI)
        xpd.point((x, 2), fill=MINT if x % 20 else BRASS_HI)
        xpd.point((x, 3), fill=TEAL_MID if x % 20 else BRASS_MID)
    out["experience_bar_progress.png"] = xp

    # 5. Hearts / Food / Armor / Air 9x9
    for rel, size in VANILLA_HUD_SIZES.items():
        if rel.startswith("heart/"):
            out[rel] = _heart_variant(rel.removeprefix("heart/").removesuffix(".png"))
    food_pal = {
        "O": WALNUT_OUTLINE, "h": rgba("#FDE68A"), "a": rgba("#F59E0B"), "o": rgba("#B45309"),
        "b": rgba("#FEF3C7"), "w": WHITE, "d": WALNUT_DEEP,
    }
    for name, grid in (("full", _FOOD), ("half", _FOOD_HALF), ("empty", _FOOD_EMPTY)):
        out[f"food_{name}.png"] = _paint_grid(grid, food_pal)
        hp2 = {**food_pal, "h": rgba("#D9F99D"), "a": rgba("#84CC16"), "o": rgba("#4D7C0F")}
        out[f"food_{name}_hunger.png"] = _paint_grid(grid, hp2)
    armor_pal = {"O": WALNUT_OUTLINE, "h": rgba("#E2E8F0"), "m": rgba("#94A3B8"), "b": BRASS_MID, "d": WALNUT_DEEP, "w": WALNUT_DARK}
    out["armor_full.png"] = _paint_grid(_ARMOR, armor_pal)
    out["armor_half.png"] = _paint_grid(_ARMOR_HALF, armor_pal)
    out["armor_empty.png"] = _paint_grid(_ARMOR_EMPTY, armor_pal)
    bub_pal = {"O": AQUA_OUTLINE, "W": WHITE, "c": ICE, "h": rgba("#38BDF8"), "m": rgba("#0369A1")}
    out["air.png"] = _paint_grid(_BUBBLE, bub_pal)
    burst = Image.new("RGBA", (9, 9), TRANSPARENT)
    bd = ImageDraw.Draw(burst)
    for bx, by in ((2, 2), (6, 2), (2, 6), (6, 6), (4, 1), (4, 7)):
        bd.point((bx, by), fill=ICE)
    bd.point((3, 3), fill=WHITE); bd.point((5, 3), fill=rgba("#38BDF8"))
    out["air_bursting.png"] = burst

    for rel, size in VANILLA_HUD_SIZES.items():
        im = out[rel]
        assert im.size == size, (rel, im.size, size)
        assert set(im.getchannel("A").tobytes()) <= {0, 255}, rel
    return out


# ---------------------------------------------------------------------------
# Tier B — Optional BetterHud original pixel-art assets & YAML
# ---------------------------------------------------------------------------

BH_BAR_W = 86
BH_BAR_H = 5
BH_SPLIT = 25


def render_captain_card() -> Image.Image:
    """136x48 original Nautical-Medieval captain card (walnut, brass studs, rope pillar, compass)."""
    W, H = 136, 48
    im = Image.new("RGBA", (W, H), TRANSPARENT)
    d = ImageDraw.Draw(im)
    chamfer_rect(d, 0, 0, W - 1, H - 1, 2, WALNUT_OUTLINE)
    d.rectangle((2, 1, W - 3, H - 2), fill=WALNUT_MID)
    d.line((2, 1, W - 3, 1), fill=WALNUT_HI)
    d.line((2, H - 2, W - 3, H - 2), fill=WALNUT_DEEP)
    d.line((2, 2, W - 3, 2), fill=BRASS_MID)
    # Inner parchment chart panel right of head window
    d.rectangle((25, 4, W - 17, H - 5), fill=WALNUT_DEEP)
    d.rectangle((26, 5, W - 18, H - 6), fill=CHART_WELL)
    d.line((26, 5, W - 18, 5), fill=CHART_WELL_LO)
    # Lower coordinate strip inside chart panel
    d.rectangle((26, 32, W - 18, H - 6), fill=WALNUT_DARK)
    d.line((26, 32, W - 18, 32), fill=BRASS_LO)
    # Left rope pillar + 18x18 portrait window (head 16x16 at 4..19, 6..21) + mini HP/MP pips below
    draw_rope_v(d, 1, 4, H - 5)
    d.rectangle((3, 5, 22, 24), fill=WALNUT_OUTLINE)
    d.rectangle((4, 6, 21, 23), fill=BRASS_LO)
    d.rectangle((5, 6, 20, 21), fill=rgba("#1E293B"))
    d.line((5, 6, 20, 6), fill=BRASS_MID)
    # Mini vitality / mana pips under portrait (x=4..21, y=27..37)
    d.rectangle((3, 27, 22, 32), fill=WALNUT_OUTLINE)
    d.rectangle((4, 28, 21, 31), fill=CRIMSON_MID)
    d.line((4, 28, 21, 28), fill=CRIMSON_HI)
    d.rectangle((3, 34, 22, 39), fill=WALNUT_OUTLINE)
    d.rectangle((4, 35, 21, 38), fill=rgba("#0284C7"))
    d.line((4, 35, 21, 35), fill=ICE)
    for sx, sy in ((3, 3), (W - 6, 3), (3, H - 6), (W - 6, H - 6)):
        draw_brass_stud(d, sx, sy, lit=(sx < 10 and sy < 10))
    # Right compass rose medallion (cx=127, cy=15)
    cx, cy = W - 9, 15
    d.rectangle((cx - 6, cy - 6, cx + 6, cy + 6), fill=WALNUT_OUTLINE)
    d.rectangle((cx - 5, cy - 5, cx + 5, cy + 5), fill=WALNUT_DARK)
    d.line((cx, cy - 4, cx, cy + 4), fill=BRASS_MID)
    d.line((cx - 4, cy, cx + 4, cy), fill=BRASS_LO)
    d.point((cx, cy - 3), fill=CRIMSON_HI); d.point((cx, cy - 2), fill=CRIMSON_MID)
    d.point((cx, cy + 3), fill=ICE)
    d.point((cx, cy), fill=BRASS_HI)
    # Small anchor ticks bottom-right
    d.line((cx - 2, 36, cx + 2, 36), fill=BRASS_MID)
    d.line((cx, 34, cx, 40), fill=BRASS_MID)
    d.point((cx - 2, 39), fill=BRASS_MID); d.point((cx + 2, 39), fill=BRASS_MID)
    return im


def render_bars_back() -> Image.Image:
    """204x32 'Harbor Watch' MMORPG plate centered above hotbar:
    - HP well:   x=16..103 (fill x=17..102 -> 86x5), y=4..10   (fill y=5..9)
    - Mana well: x=16..103 (fill x=17..102 -> 86x5), y=12..18  (fill y=13..17)
    - Right stack Food (x=118..161, y=4..10) & PWR/XP readout well (x=118..199)
    - Full-width XP channel: x=16..189 (fill 17..188 -> 172x3) at y=23..27
    """
    W, H = 204, 32
    im = Image.new("RGBA", (W, H), TRANSPARENT)
    d = ImageDraw.Draw(im)
    chamfer_rect(d, 0, 4, W - 1, H - 1, 2, WALNUT_OUTLINE)
    d.rectangle((2, 5, W - 3, H - 2), fill=WALNUT_MID)
    d.line((2, 5, W - 3, 5), fill=WALNUT_HI)
    d.line((2, 6, W - 3, 6), fill=BRASS_LO)
    d.line((2, H - 2, W - 3, H - 2), fill=WALNUT_DEEP)

    def well(x0: int, y0: int, x1: int, y1: int, rim: RGBA) -> None:
        d.rectangle((x0, y0, x1, y1), fill=WALNUT_OUTLINE)
        d.line((x0, y0, x1, y0), fill=rim)
        d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=WALNUT_DEEP)
        d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=WALNUT_DARK)

    well(16, 4, 103, 10, CRIMSON_MID)
    well(16, 12, 103, 18, TEAL_MID)
    well(118, 4, 161, 10, BRASS_MID)    # food fill 119..160 -> 42x5 (split 21)
    well(118, 12, 199, 18, LILAC)       # AuraSkills POWER numeric inset
    well(16, 23, 189, 27, BRASS_LO)     # XP fill 17..188 -> 172x3 (split 25)
    # Left heart & droplet emblems (x=4..13)
    d.point((7, 6), fill=CRIMSON_HI); d.point((9, 6), fill=CRIMSON_HI)
    d.rectangle((6, 7, 10, 8), fill=CRIMSON_MID); d.point((8, 9), fill=CRIMSON_LO)
    d.point((8, 13), fill=ICE); d.rectangle((7, 14, 9, 16), fill=rgba("#38BDF8")); d.point((8, 17), fill=rgba("#0369A1"))
    # Drumstick emblem beside food well (x=107..115)
    d.point((111, 6), fill=rgba("#FDE68A")); d.rectangle((110, 7, 112, 8), fill=rgba("#F59E0B")); d.point((109, 9), fill=WHITE)
    # Star emblem beside power well
    d.line((111, 13, 111, 17), fill=LILAC); d.line((109, 15, 113, 15), fill=LILAC); d.point((111, 15), fill=WHITE)
    # Right brass level shield (x=192..200, y=4..10)
    d.rectangle((192, 4, 200, 10), fill=WALNUT_OUTLINE)
    d.rectangle((193, 5, 199, 9), fill=BRASS_DEEP)
    d.line((193, 5, 199, 5), fill=BRASS_HI)
    # End studs & center keel tick
    for sx in (3, W - 6):
        draw_brass_stud(d, sx, H - 6, lit=(sx == 3))
    d.line((W // 2 - 2, H - 1, W // 2 + 2, H - 1), fill=BRASS_MID)
    return im


def _bar_fill(w: int, h: int, hi: RGBA, mid: RGBA, lo: RGBA, tick: RGBA | None = None) -> Image.Image:
    im = Image.new("RGBA", (w, h), TRANSPARENT)
    d = ImageDraw.Draw(im)
    for x in range(w):
        d.point((x, 0), fill=hi)
        for y in range(1, h - 1):
            d.point((x, y), fill=tick if (tick and x % 12 == 11 and y == h - 2) else mid)
        d.point((x, h - 1), fill=lo)
    return im


def render_betterhud_assets() -> dict[str, Image.Image]:
    assets = {
        "captain_card.png": render_captain_card(),
        "bars_back.png": render_bars_back(),
        "hp_fill.png": _bar_fill(BH_BAR_W, BH_BAR_H, CRIMSON_HI, CRIMSON_MID, CRIMSON_LO, rgba("#FDA4AF")),
        "mana_fill.png": _bar_fill(BH_BAR_W, BH_BAR_H, ICE, rgba("#38BDF8"), rgba("#0369A1"), WHITE),
        "food_fill.png": _bar_fill(42, BH_BAR_H, rgba("#FDE68A"), rgba("#F59E0B"), rgba("#B45309")),
        "xp_fill.png": _bar_fill(172, 3, TEAL_HI, MINT, TEAL_MID, BRASS_HI),
        "mini_hp_fill.png": _bar_fill(17, 3, CRIMSON_HI, CRIMSON_MID, CRIMSON_LO),
        "mini_mana_fill.png": _bar_fill(17, 3, ICE, rgba("#38BDF8"), rgba("#0369A1")),
    }
    for name, im in assets.items():
        assert set(im.getchannel("A").tobytes()) <= {0, 255}, name
    return assets


def betterhud_configs() -> dict[str, object]:
    """Verified BetterHud master schema (LayoutGroup / TextLayout / ListenerManager / BukkitBootstrap)."""
    huds = {
        "cipi_captain": {
            "layouts": {
                "1": {"name": "cipi_captain_card", "gui": {"x": 0, "y": 0}, "pixel": {"x": 6, "y": 6}},
            }
        },
        "cipi_bars": {
            "layouts": {
                "1": {"name": "cipi_harbor_bars", "gui": {"x": 50, "y": 100}, "pixel": {"x": -102, "y": -60}},
                "2": {"name": "cipi_harbor_numbers", "gui": {"x": 50, "y": 100}, "pixel": {"x": -102, "y": -60}},
            }
        },
    }
    layouts = {
        "cipi_captain_card": {
            "align": "left",
            "images": {
                "1": {"name": "cipi_captain_card", "x": 0, "y": 0, "layer": 0},
                "2": {"name": "cipi_mini_hp", "x": 4, "y": 28, "layer": 1},
                "3": {"name": "cipi_mini_mana", "x": 4, "y": 35, "layer": 1},
            },
            "heads": {
                "1": {"name": "player", "type": "standard", "align": "center", "x": 13, "y": 14, "scale": 2.0, "layer": 1},
            },
            "texts": {
                "1": {
                    "name": "text", "pattern": "<#FFF7D6>[string:cipi_name]",
                    "x": 29, "y": 7, "scale": 0.85, "align": "left", "outline": True, "layer": 2,
                },
                "2": {
                    "name": "text", "pattern": "<#FDE047>RANK <#FFFFFF>[string:cipi_rank]",
                    "x": 29, "y": 15, "scale": 0.65, "align": "left", "outline": True, "layer": 2,
                },
                "3": {
                    "name": "text", "pattern": "<#FDE68A>$[string:cipi_balance]",
                    "x": 29, "y": 23, "scale": 0.70, "align": "left", "outline": True, "layer": 2,
                },
                "4": {
                    "name": "text", "pattern": "<#A7F3D0>LV <#FFFFFF>[level]",
                    "x": 126, "y": 24, "scale": 0.60, "align": "center", "outline": True, "layer": 2,
                },
                "5": {
                    "name": "text", "pattern": "<#E2E8F0>[string:cipi_world] <#94A3B8>| <#FFFFFF>[string:cipi_xyz]",
                    "x": 29, "y": 35, "scale": 0.60, "align": "left", "outline": True, "layer": 2,
                },
            },
        },
        "cipi_harbor_bars": {
            "align": "left",
            "images": {
                "1": {"name": "cipi_bars_back", "x": 0, "y": 0, "layer": 0},
                "2": {"name": "cipi_hp_bar", "x": 17, "y": 5, "layer": 1},
                "3": {"name": "cipi_mana_bar", "x": 17, "y": 13, "layer": 1},
                "4": {"name": "cipi_food_bar", "x": 119, "y": 5, "layer": 1},
                "5": {"name": "cipi_xp_bar", "x": 17, "y": 24, "layer": 1},
            },
        },
        "cipi_harbor_numbers": {
            "align": "left",
            "tick": 4,
            "texts": {
                "1": {
                    "name": "text", "pattern": "<#FFF1F2>[health]<#FDA4AF>/[max_health]",
                    "x": 60, "y": 5, "scale": 0.55, "align": "center", "outline": True,
                    "number-format": "0",
                },
                "2": {
                    "name": "text", "pattern": "<#F0F9FF>[number:cipi_mana]<#7DD3FC>/[number:cipi_mana_max]",
                    "x": 60, "y": 13, "scale": 0.55, "align": "center", "outline": True,
                    "number-format": "0",
                },
                "3": {
                    "name": "text", "pattern": "<#FFFBEB>[food]<#FCD34D>/20",
                    "x": 140, "y": 5, "scale": 0.55, "align": "center", "outline": True,
                    "number-format": "0",
                },
                "4": {
                    "name": "text", "pattern": "<#FDE047>PWR [number:cipi_power] <#C4B5FD>AVG [number:cipi_avg]",
                    "x": 158, "y": 13, "scale": 0.50, "align": "center", "outline": True,
                    "number-format": "0",
                },
                "5": {
                    "name": "text", "pattern": "<#A7F3D0>LV [level] <#94A3B8>- <#FDE68A>[string:cipi_skill]",
                    "x": 196, "y": 5, "scale": 0.50, "align": "center", "outline": True,
                    "number-format": "0",
                },
            },
        },
    }
    images = {
        "cipi_captain_card": {"type": "single", "file": "cipi/captain_card.png"},
        "cipi_bars_back": {"type": "single", "file": "cipi/bars_back.png"},
        "cipi_hp_bar": {
            "type": "listener", "file": "cipi/hp_fill.png", "split": BH_SPLIT, "split-type": "left",
            "setting": {"listener": {"class": "health"}},
        },
        "cipi_mana_bar": {
            "type": "listener", "file": "cipi/mana_fill.png", "split": BH_SPLIT, "split-type": "left",
            "setting": {"listener": {"class": "placeholder", "value": "number:cipi_mana", "max": "number:cipi_mana_max"}},
        },
        "cipi_food_bar": {
            "type": "listener", "file": "cipi/food_fill.png", "split": 21, "split-type": "left",
            "setting": {"listener": {"class": "food"}},
        },
        "cipi_xp_bar": {
            "type": "listener", "file": "cipi/xp_fill.png", "split": BH_SPLIT, "split-type": "left",
            "setting": {"listener": {"class": "exp"}},
        },
        "cipi_mini_hp": {
            "type": "listener", "file": "cipi/mini_hp_fill.png", "split": 17, "split-type": "left",
            "setting": {"listener": {"class": "health"}},
        },
        "cipi_mini_mana": {
            "type": "listener", "file": "cipi/mini_mana_fill.png", "split": 17, "split-type": "left",
            "setting": {"listener": {"class": "placeholder", "value": "number:cipi_mana", "max": "number:cipi_mana_max"}},
        },
    }
    # PAPI bridge tasks verified against BukkitBootstrapImpl lines 116-136 + PlaceholderManagerImpl
    # ([string:<variable>] & [number:<variable>] read HudPlayer.variableMap).
    placeholders = {
        "cipi_name": {"variable": "cipi_name", "placeholder": "%player_name%", "update": 20},
        "cipi_rank": {"variable": "cipi_rank", "placeholder": "%luckperms_primary_group_name%", "update": 40},
        "cipi_balance": {"variable": "cipi_balance", "placeholder": "%vault_eco_balance_formatted%", "update": 20},
        "cipi_world": {"variable": "cipi_world", "placeholder": "%player_world%", "update": 20},
        "cipi_xyz": {"variable": "cipi_xyz", "placeholder": "%player_x%, %player_y%, %player_z%", "update": 5},
        "cipi_mana": {"variable": "cipi_mana", "placeholder": "%auraskills_mana%", "update": 2},
        "cipi_mana_max": {"variable": "cipi_mana_max", "placeholder": "%auraskills_mana_max%", "update": 10},
        "cipi_power": {"variable": "cipi_power", "placeholder": "%auraskills_power%", "update": 20},
        "cipi_avg": {"variable": "cipi_avg", "placeholder": "%auraskills_average_stat_int%", "update": 20},
        "cipi_skill": {"variable": "cipi_skill", "placeholder": "%auraskills_farming_xp_progress_1%/%auraskills_farming_xp_required%", "update": 10},
    }
    # Safer XP readout: show current Farming XP progress % + total Aura Power (no division).
    placeholders["cipi_skill"]["placeholder"] = "%auraskills_farming_xp_progress% XP"
    config_snippet = {
        "_CATATAN": [
            "Salin key berikut ke plugins/BetterHud/config.yml (jangan timpa buta bila sudah ada pengaturan lain).",
            "BetterHud otomatis merge ZIP build-nya ke CraftEngine saat CE cache pack (CraftEngineCompatibility),",
            "jadi enable-self-host HARUS false agar tidak ada dua resource-pack server.",
            "default-hud: hapus test_hud bawaan bila hanya ingin HUD CipiSMP tampil.",
            "Jika ingin hotbar vanilla Tier-A tetap terlihat (disarankan), biarkan remove-default-hotbar: false.",
            "Pemain yang ingin menyembunyikan actionbar teks AuraSkills saat memakai bar grafis cukup ketik /abtoggle.",
        ],
        "default-hud": ["cipi_captain", "cipi_bars"],
        "enable-self-host": False,
        "pack-type": "zip",
        "merge-with-external-resources": True,
        "clear-build-folder": True,
        "disable-legacy-offset": True,
        "merge-boss-bar": True,
        "disable-to-bedrock-player": True,
        "remove-default-hotbar": False,
    }
    return {
        "huds/cipi_hud.yml": huds,
        "layouts/cipi_hud.yml": layouts,
        "images/cipi_hud.yml": images,
        "placeholders/cipi_papi.yml": placeholders,
        "config-cipi-snippet.yml": config_snippet,
    }


BETTERHUD_README = """================================================================
 CIPI SMP v4.0 — BETTERHUD ADD-ON (OPSIONAL, TIER B)
 Desain orisinal Nautical-Medieval: Captain Card + Harbor Watch
================================================================
Addon ini OPSIONAL. Tanpa BetterHud pun server sudah punya Tier A:
hotbar/selector/XP/heart/food/armor vanilla ber-reskin + actionbar
AuraSkills (HP | Mana | Power | Saldo).

ISI FOLDER BetterHud/:
  huds/cipi_hud.yml          -> cipi_captain (kiri-atas) & cipi_bars (atas hotbar)
  layouts/cipi_hud.yml       -> posisi head, kartu, 5 bar & angka rapi
  images/cipi_hud.yml        -> single + listener (health / food / exp / placeholder)
  assets/cipi/*.png          -> 7 aset pixel-art orisinal (alpha 0/255)
  placeholders/cipi_papi.yml -> jembatan PAPI resmi BetterHud (variableMap)
  config-cipi-snippet.yml    -> key yang disarankan untuk config.yml BetterHud

KEBUTUHAN PLUGIN:
  - BetterHud (build Bukkit/Paper 1.21.4+ / 26.x)
  - PlaceholderAPI + ekspansi: Player, Vault, LuckPerms
  - AuraSkills (mana, power, average_stat_int, farming_xp_progress)
  - CraftEngine 26.11 (pack utama tetap dihosting CraftEngine!)

CARA PASANG:
  1. Matikan server & backup plugins/BetterHud/.
  2. Salin isi folder BetterHud/ addon ini ke plugins/BetterHud/
     (config-cipi-snippet.yml TIDAK menimpa config.yml otomatis).
  3. Di plugins/BetterHud/config.yml terapkan nilai dari config-cipi-snippet.yml:
       default-hud: [cipi_captain, cipi_bars]
       enable-self-host: false
       pack-type: zip
       merge-with-external-resources: true
       clear-build-folder: true
       disable-legacy-offset: true
       merge-boss-bar: true
       remove-default-hotbar: false
       disable-to-bedrock-player: true
  4. Di konsol setelah server 'Done':
       papi ecloud download Player
       papi ecloud download Vault
       papi ecloud download LuckPerms
       papi reload
       ce reload all
     Saat CraftEngine membangun cache pack, log BetterHud harus menulis:
       'Successfully merged with CraftEngine.'
     Rejoin & Accept resource pack (F3+T bila perlu).

PENYESUAIAN CEPAT:
  - Posisi kartu kapten: huds/cipi_hud.yml -> cipi_captain.layouts.1.pixel (default x:6, y:6).
  - Posisi bar MMORPG: cipi_bars.layouts.*.pixel (default x:-102, y:-60 dari titik tengah-atas hotbar).
  - Ganti skill pada bar XP bawah: placeholders/cipi_papi.yml -> cipi_skill
    (mis. %auraskills_mining_xp_progress% XP).
  - Jika bar grafis sudah aktif dan kamu ingin actionbar teks AuraSkills disembunyikan
    per pemain: /abtoggle (atau set action_bar.idle: false di AuraSkills/config.yml).
  - Pemain Bedrock/HP otomatis tetap memakai Tier A (hotbar vanilla + actionbar).
================================================================
"""


def write_betterhud_addon(bh_root: Path) -> list[Path]:
    bh_root.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for rel, doc in betterhud_configs().items():
        p = bh_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=130), encoding="utf-8")
        written.append(p)
    for name, im in render_betterhud_assets().items():
        p = bh_root / "assets" / "cipi" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p, optimize=True)
        written.append(p)
    readme = bh_root / "CARA-PAKAI-BETTERHUD.txt"
    readme.write_text(BETTERHUD_README, encoding="utf-8")
    written.append(readme)
    return written


def render_hud_preview(hotbar_sprite: Image.Image | None = None) -> Image.Image:
    """In-game style composite: Captain Card top-left + Harbor Watch bars above reskinned hotbar."""
    W, H = 480, 270
    canvas = Image.new("RGBA", (W, H), rgba("#0F172A"))
    d = ImageDraw.Draw(canvas)
    # Simple harbor horizon backdrop (flat bands, crisp pixel art)
    d.rectangle((0, 0, W - 1, 150), fill=rgba("#164E63"))
    d.rectangle((0, 90, W - 1, 150), fill=rgba("#0E7490"))
    d.rectangle((0, 150, W - 1, H - 1), fill=rgba("#155E75"))
    for wx in range(8, W - 8, 24):
        d.line((wx, 168 + (wx % 3) * 12, wx + 10, 168 + (wx % 3) * 12), fill=rgba("#22D3EE"))

    assets = render_betterhud_assets()
    # 1. Captain card at (6,6) with sample values
    ox, oy = 6, 6
    canvas.alpha_composite(assets["captain_card.png"], (ox, oy))
    # Sample 16x16 steve-like sailor face in portrait window (ox+5..ox+20, oy+6..oy+21)
    d.rectangle((ox + 5, oy + 6, ox + 20, oy + 21), fill=rgba("#C68642"))
    d.rectangle((ox + 5, oy + 6, ox + 20, oy + 10), fill=rgba("#3B2416"))
    d.rectangle((ox + 7, oy + 12, ox + 9, oy + 13), fill=WHITE); d.point((ox + 9, oy + 13), fill=rgba("#1D4ED8"))
    d.rectangle((ox + 16, oy + 12, ox + 18, oy + 13), fill=WHITE); d.point((ox + 16, oy + 13), fill=rgba("#1D4ED8"))
    d.line((ox + 11, oy + 17, ox + 14, oy + 17), fill=rgba("#7C2D12"))
    canvas.alpha_composite(assets["mini_hp_fill.png"].crop((0, 0, 17, 3)), (ox + 4, oy + 28))
    canvas.alpha_composite(assets["mini_mana_fill.png"].crop((0, 0, 14, 3)), (ox + 4, oy + 35))
    for (tx, ty, s, col) in (
        (ox + 29, oy + 7, "CIPI_CAPTAIN", WHITE),
        (ox + 29, oy + 15, "RANK NAKHODA", BRASS_HI),
        (ox + 29, oy + 23, "$128,450", rgba("#FDE68A")),
        (ox + 29, oy + 35, "WORLD | 128, 64, -412", ICE),
    ):
        draw_text_5x5(canvas, tx, ty, s, fill=col, shadow=WALNUT_OUTLINE)
    draw_text_5x5(canvas, ox + 126, oy + 24, "42", fill=MINT, shadow=WALNUT_OUTLINE, center=True)

    # 2. Harbor Watch bars above hotbar (center x=240, bottom anchor y=236)
    bx, by = W // 2 - 102, H - 34 - 32
    canvas.alpha_composite(assets["bars_back.png"], (bx, by))
    canvas.alpha_composite(assets["hp_fill.png"].crop((0, 0, 86, BH_BAR_H)), (bx + 17, by + 5))
    canvas.alpha_composite(assets["mana_fill.png"].crop((0, 0, 74, BH_BAR_H)), (bx + 17, by + 13))
    canvas.alpha_composite(assets["food_fill.png"].crop((0, 0, 38, BH_BAR_H)), (bx + 119, by + 5))
    canvas.alpha_composite(assets["xp_fill.png"].crop((0, 0, 129, 3)), (bx + 17, by + 24))
    draw_text_5x5(canvas, bx + 60, by + 5, "20/20", fill=WHITE, shadow=CRIMSON_LO, center=True)
    draw_text_5x5(canvas, bx + 60, by + 13, "86/100", fill=WHITE, shadow=rgba("#0C4A6E"), center=True)
    draw_text_5x5(canvas, bx + 140, by + 5, "18/20", fill=WHITE, shadow=WALNUT_OUTLINE, center=True)
    draw_text_5x5(canvas, bx + 158, by + 13, "PWR 248", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)
    draw_text_5x5(canvas, bx + 195, by + 5, "42", fill=BRASS_HI, shadow=WALNUT_OUTLINE, center=True)

    # 3. Reskinned vanilla hotbar (Tier A) at bottom center
    hb = hotbar_sprite if hotbar_sprite is not None else render_vanilla_hud_sprites()["hotbar.png"]
    hx, hy = W // 2 - 91, H - 24
    canvas.alpha_composite(hb, (hx, hy))
    sel = render_vanilla_hud_sprites()["hotbar_selection.png"]
    canvas.alpha_composite(sel, (hx - 1, hy - 1))
    return canvas
