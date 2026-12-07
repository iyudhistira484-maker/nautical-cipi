#!/usr/bin/env python3
"""Non-destructive CipiSMP Nautical GUI v3.9 patcher for live DeluxeMenus & EconomyShopGUI.

Usage (from anywhere):
    python3 apply_cipi_gui.py --plugins /path/to/plugins --out /path/to/plugins-cipi-patched
    python3 apply_cipi_gui.py --plugins /path/to/plugins --in-place   # creates *.bak-cipi
    python3 apply_cipi_gui.py --plugins /path/to/plugins --out /path/out --install-hub --add-rtp-worlds

What it NEVER touches:
  - open_command / register_command / open_requirement / view_requirement of live menus
  - click_requirement, paid product commands & materials
  - EconomyShopGUI prices, sell/buy multipliers, pages, item slots, stock, permissions
  - Non-chest inventories (hopper/anvil/dropper/crafting) -> skipped & reported
  - All click commands except the approved hub wiring (back -> [openmenu] cipimenu on 8
    submenus & [openmenu] links in /guide); pass --no-hub-nav to keep '[close]' verbatim.

What it DOES:
  - Replaces chest menu titles with matching Nautical GUI titles
    ('&f%shift_raw_-11%%image_raw_cipi_gui:<layout>%' — exact -11 via CraftEngine PAPI).
  - Maps the 11 live CipiSMP DeluxeMenus files to bespoke framed parchment panels
    whose accent wells match their exact live slot positions 1:1.
  - Replaces ALL stained-glass / glass-pane fillers with invisible cipi_gui:filler icons.
  - Swaps navigation & feature buttons to animated CraftEngine icons while keeping every
    original command, requirement & lore; paid product items keep their real material.
    DeluxeMenus 1.14.1 uses vanilla non-AIR 'material:' + native 'item_model: cipi_gui:<id>'
    (ItemMeta#setItemModel — no NMS hook & no dependency on CraftEngine load order).
  - Converts every display_name & lore line to full Unicode small-caps (color codes & PAPI safe).
  - Ensures DeluxeMenus suppress_default_italics: true (live config.yml lacked this key).
  - Patches EconomyShopGUI v7 real file layout: sections/*.yml titles, LanguageFiles/lang-*.yml
    inventory titles, config.yml nav-bars (AIR fillers in nav bars; pure decorative fillers in
    buy/sell/stacks screens are removed, never set to AIR which crashes ESGUI 7 TransactionItem).
  - Maps ESGUI 'gui-rows: N' as N content rows + 1 nav row (live gui-rows: 3 -> 4-row / 36-slot
    layouts) and adds missing per-page 'gui-rows' when omitted rows would drop items (Test.yml).
  - Reports unresolved EconomyShopGUI slot overflows, and warns when a menu button calls the
    menu's own open_command (live vote.yml '[player] vote' loop).
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import yaml

try:
    from tools.small_text import to_small_caps
except ImportError:  # standalone dist/apply-cipi-gui.py executed outside the repo
    _SC_LOWER = {
        "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ꜰ", "g": "ɢ",
        "h": "ʜ", "i": "ɪ", "j": "ᴊ", "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "ɴ",
        "o": "ᴏ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "ѕ", "t": "ᴛ", "u": "ᴜ",
        "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
    }
    _SC_MAP = {**_SC_LOWER, **{k.upper(): v for k, v in _SC_LOWER.items()}, "S": "ꜱ"}
    _SC_RE = re.compile(
        r"(?:%[^%\s]+%|&#[0-9A-Fa-f]{6}|§#[0-9A-Fa-f]{6}|&x(?:&[0-9A-Fa-f]){6}"
        r"|§x(?:§[0-9A-Fa-f]){6}|[&§][0-9A-Fa-fKkLlMmNnOoRrXx]|<#[0-9A-Fa-f]{6}>|</?[A-Za-z0-9_:#\-!.]+>|\{[A-Za-z0-9_]+\})"
    )

    def to_small_caps(text: str) -> str:
        if not text:
            return text
        out: list[str] = []
        pos = 0
        for m in _SC_RE.finditer(text):
            out.append("".join(_SC_MAP.get(ch, ch) for ch in text[pos:m.start()]))
            out.append(m.group(0))
            pos = m.end()
        out.append("".join(_SC_MAP.get(ch, ch) for ch in text[pos:]))
        return "".join(out)


NS = "cipi_gui"
TITLE_PREFIX = "&f%shift_raw_-11%%image_raw_cipi_gui:"
LEGACY_RE = re.compile(r"(?:&|§)(?:#[0-9a-fA-F]{6}|[0-9a-fk-orx])|§x(?:§[0-9a-fA-F]){6}")
MINIMESSAGE_RE = re.compile(r"<[^>]*>")
BAR_LINE_RE = re.compile(r"^(?:(?:&|§)[0-9a-fk-orA-FK-OR])*\s*$|^(?:(?:&|§)[0-9a-fk-orA-FK-OR])*[\s\-_=─━┃│▰▱•·]*$")
COMMAND_KEYS = (
    "click_commands",
    "left_click_commands",
    "right_click_commands",
    "shift_left_click_commands",
    "shift_right_click_commands",
    "middle_click_commands",
)

EXTRA_FILLER_MATERIALS = {"GLASS_PANE", "STAINED_GLASS_PANE", "AIR"}
STAINED_PANE_RE = re.compile(r"^[A-Z_]+_STAINED_GLASS_PANE$")

MODEL_OVERRIDE_KEYS = (
    "custom_model_data",
    "custom-model-data",
    "model_data",
    "model-data",
    "custom_model_data_component",
    "model_data_component",
    "item_model",
    "item-model",
    "base_texture",
    "skull_owner",
    "nbt",
    "nbt_string",
    "nbt_int",
    "nbt_strings",
    "nbt_ints",
)

# Vanilla non-AIR base materials matching ITEM_SPECS in tools/nautical_gui.py (and CE items.yml).
# Kept inline so standalone dist/apply-cipi-gui.py needs ONLY PyYAML (no Pillow). test_19 checks parity.
# DeluxeMenus returns early for Material.AIR before applying item_meta.setItemModel(), so modeled
# icons (including invisible fillers) MUST use a non-AIR vanilla material + 'item_model: cipi_gui:<id>'.
ICON_BASE_MATERIALS: dict[str, str] = {
    "back": "SPECTRAL_ARROW",
    "bed": "LIGHT_BLUE_BED",
    "book": "WRITTEN_BOOK",
    "chat": "WRITABLE_BOOK",
    "clock": "CLOCK",
    "close": "BARRIER",
    "coin": "GOLD_INGOT",
    "compass": "COMPASS",
    "confirm_no": "RED_DYE",
    "confirm_yes": "LIME_DYE",
    "crate": "BARREL",
    "discord": "FEATHER",
    "end_eye": "ENDER_EYE",
    "filler": "GRAY_STAINED_GLASS_PANE",
    "heart": "RED_DYE",
    "key": "TRIPWIRE_HOOK",
    "nether": "MAGMA_CREAM",
    "next": "ARROW",
    "next_off": "ARROW",
    "pearl": "HEART_OF_THE_SEA",
    "prev": "ARROW",
    "prev_off": "ARROW",
    "profile": "GOLDEN_HELMET",
    "rtp": "ENDER_PEARL",
    "settings": "COMPARATOR",
    "shard": "AMETHYST_SHARD",
    "shop": "EMERALD",
    "skull": "SKELETON_SKULL",
    "spawner": "IRON_BARS",
    "sword": "NETHERITE_SWORD",
    "trophy": "BELL",
    "vote": "NETHER_STAR",
    "wave_filler": "BLUE_STAINED_GLASS_PANE",
    "anchor": "LODESTONE",
    "skill": "EXPERIENCE_BOTTLE",
    "mana": "LIGHT_BLUE_DYE",
    "food": "COOKED_COD",
    "map": "FILLED_MAP",
    "sort": "HOPPER",
}

# Exact live CipiSMP menu -> bespoke framed layout (from live-configs upload 3b822b5)
LIVE_DM_LAYOUTS: dict[str, str] = {
    "guide": "menu_guide",
    "rtp": "menu_rtp",
    "rules": "menu_rules",
    "settings": "menu_settings",
    "socials": "menu_socials",
    "stats": "menu_stats",
    "vote": "menu_vote",
    "warps": "menu_warps",
    "shopkey": "menu_shopkey",
    "shopneth": "menu_shopneth",
    "netherite_shop": "menu_shopneth",
    "shopspawner": "menu_shopspawner",
    "smart_spawner_shop": "menu_shopspawner",
    "cipimenu": "menu_main",
    "cipi_nautical_menu": "menu_main",
    "cipicrate": "menu_crate",
    "cipi_nautical_crate": "menu_crate",
}

# Submenus reachable from /cipimenu whose bottom 'back' button returns to the hub
# (paid shops shopkey/shopneth/shopspawner keep their red-X '[close]' untouched).
HUB_SUBMENUS = frozenset({"guide", "warps", "rtp", "rules", "settings", "stats", "vote", "socials"})

# /guide buttons that opened other DeluxeMenus via chat '[player] <cmd>' -> direct '[openmenu] <id>'
GUIDE_DM_LINKS: dict[str, tuple[str, str]] = {
    "warps": ("warps", "warps"),
    "rtp": ("rtp", "rtp"),
    "discord": ("discord", "socials"),
}


def gui_title(layout: str) -> str:
    short = layout.split(":", 1)[-1]
    return f"{TITLE_PREFIX}{short}%"


def _is_filler_material(mat: str) -> bool:
    m = mat.upper()
    return m in EXTRA_FILLER_MATERIALS or bool(STAINED_PANE_RE.match(m))


# Backwards-compatible frozenset for callers/tests importing FILLER_MATERIALS
FILLER_MATERIALS = frozenset(
    list(EXTRA_FILLER_MATERIALS)
    + [
        f"{c}_STAINED_GLASS_PANE"
        for c in (
            "WHITE", "ORANGE", "MAGENTA", "LIGHT_BLUE", "YELLOW", "LIME", "PINK", "GRAY",
            "LIGHT_GRAY", "CYAN", "PURPLE", "BLUE", "BROWN", "GREEN", "RED", "BLACK",
        )
    ]
)


def strip_colors(text: object) -> str:
    if text is None:
        return ""
    s = MINIMESSAGE_RE.sub("", str(text))
    return LEGACY_RE.sub("", s).strip().lower()


def ascii_only(text: object) -> bool:
    try:
        str(text).encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def clean_lore(lines: list, small_caps: bool = True) -> list:
    """Remove decorative strikethrough bar lines ('&8&m     ') & convert to small-caps."""
    out: list = []
    for line in lines:
        if isinstance(line, str):
            if "&m" in line.lower() or "§m" in line.lower():
                if not re.sub(r"(?:&|§)[0-9a-fk-orA-FK-OR]", "", line).strip():
                    continue
            out.append(to_small_caps(line) if small_caps else line)
        else:
            out.append(line)
    return out


@dataclass
class PatchReport:
    changed_files: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    item_swaps: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def bump(self, kind: str) -> None:
        self.item_swaps[kind] = self.item_swaps.get(kind, 0) + 1


def item_commands(entry: dict) -> list[str]:
    out: list[str] = []
    for k in COMMAND_KEYS:
        v = entry.get(k)
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, list):
            out.extend(str(x) for x in v)
    return out


def _entry_is_filler(entry: dict) -> bool:
    if classify_dm_item(entry) == "filler":
        return True
    mat = str(entry.get("material", "")).upper()
    return _is_filler_material(mat) and not item_commands(entry)


def _scene_art_fits(menu: dict, art_rows: int = 5, max_buttons: int = 10) -> bool:
    """True when live buttons won't bury the painted scene cards of menu_main."""
    items = menu.get("items")
    if not isinstance(items, dict):
        return True
    occupied: set[int] = set()
    for entry in items.values():
        if not isinstance(entry, dict) or _entry_is_filler(entry):
            continue
        raw = entry.get("slots", [entry.get("slot", -1)])
        slots = [raw] if isinstance(raw, int) else raw if isinstance(raw, list) else []
        for s in slots:
            if isinstance(s, int) and 0 <= s < art_rows * 9:
                occupied.add(s)
    return len(occupied) <= max_buttons


def pick_dm_layout(filename: str, menu: dict) -> str | None:
    inv_type = str(menu.get("type", "CHEST")).upper()
    if inv_type not in ("CHEST", "GENERIC_9X1", "GENERIC_9X2", "GENERIC_9X3", "GENERIC_9X4", "GENERIC_9X5", "GENERIC_9X6"):
        return None
    size = menu.get("size")
    if not isinstance(size, int) or size < 9 or size > 54 or size % 9 != 0:
        return None
    rows = size // 9
    cmds_raw = menu.get("open_command", menu.get("open_commands", []))
    cmds = [cmds_raw] if isinstance(cmds_raw, str) else list(cmds_raw or [])
    stem = filename.lower().removesuffix(".yml").removesuffix(".yaml")

    # 1. Exact live menu IDs first (validate row count matches bespoke panel)
    for cand in [stem, *[str(c).lower().lstrip("/") for c in cmds]]:
        lay = LIVE_DM_LAYOUTS.get(cand)
        if lay:
            expected_rows = {
                "menu_guide": 4, "menu_stats": 4, "menu_shopkey": 5,
                "menu_shopneth": 6, "menu_shopspawner": 6, "menu_main": 6,
            }.get(lay, 3)
            if rows == expected_rows:
                return f"{NS}:{lay}"

    tokens = " ".join([stem] + [str(c).lower() for c in cmds])
    if rows == 6:
        if re.search(r"(^|\s)(menu|main|utama)(\s|$)", tokens):
            return f"{NS}:menu_main" if _scene_art_fits(menu) else f"{NS}:generic_6"
        if "mission" in tokens or "quest" in tokens:
            return f"{NS}:missions_6"
        if "shop" in tokens:
            return f"{NS}:shop_section"
        return f"{NS}:generic_6"
    if rows == 5:
        return f"{NS}:generic_5"
    if rows == 4:
        if "mission" in tokens or "quest" in tokens:
            return f"{NS}:missions"
        if any(k in tokens for k in ("shopkey", "store", "rank", "crate", "key")):
            return f"{NS}:menu_store"
        if "shop" in tokens:
            return f"{NS}:shop_sections"
        return f"{NS}:menu_sub"
    if rows == 3:
        if any(k in tokens for k in ("confirm", "konfirmasi", "buy", "sell")):
            return f"{NS}:confirm"
        if any(k in tokens for k in ("crate", "crates", "gacha", "hades")):
            return f"{NS}:menu_crate"
        if "shop" in tokens:
            return f"{NS}:shop_sections_3"
        return f"{NS}:generic_3"
    return f"{NS}:generic_{rows}"


def _is_paid_product(cmds_lc: str) -> bool:
    return any(
        tok in cmds_lc
        for tok in ("[takemoney]", "eco take ", "ss give spawner", "[console] give ", "cratekey give ")
    )


def classify_dm_item(entry: dict) -> str | None:
    mat = str(entry.get("material", "")).upper()
    cmds = item_commands(entry)
    cmds_lc = " ".join(cmds).lower()
    if _is_paid_product(cmds_lc):
        return None
    # Idempotent on native item_model output & migrates older v3.9 'craftengine-cipi_gui:*'.
    im = str(entry.get("item_model", entry.get("item-model", ""))).lower()
    if im.startswith(f"{NS}:") and im.split(":", 1)[1] in ICON_BASE_MATERIALS:
        return im.split(":", 1)[1]
    if mat.startswith(f"CRAFTENGINE-{NS}:".upper()):
        old = mat.split(":", 1)[1].lower()
        if old in ICON_BASE_MATERIALS:
            return old
    if mat.startswith("CRAFTENGINE-"):
        return None  # third-party CraftEngine item, leave as-is
    name = strip_colors(entry.get("display_name", ""))
    lore_text = " ".join(strip_colors(x) for x in (entry.get("lore") or []))
    text = f"{name} {lore_text}"

    # 1. Pure filler pane (no commands at all, blank/color-only name)
    if _is_filler_material(mat) and not cmds and name in ("", "&r", "r"):
        return "filler"

    # 2. Paid product items keep their real vanilla material (armor, spawn eggs, candles)
    if _is_paid_product(cmds_lc):
        return None

    # 3. Navigation (keep all commands & text!)
    if "[openmenu] cipimenu" in cmds_lc:
        return "back"
    if mat in ("BARRIER", "RED_STAINED_GLASS_PANE", "RED_CONCRETE", "RED_WOOL"):
        if any(w in name for w in ("batal", "cancel", "no", "tidak")):
            return "confirm_no"
        if any(w in name for w in ("tutup", "close", "keluar", "exit")) or "[close]" in cmds_lc:
            return "close"
    if mat in ("LIME_DYE", "GREEN_CONCRETE", "LIME_CONCRETE", "EMERALD") and any(
        w in name for w in ("konfirmasi", "confirm", "setuju", "ya", "yes")
    ):
        return "confirm_yes"
    if mat in ("ARROW", "SPECTRAL_ARROW", "TIPPED_ARROW", "OAK_DOOR", "SPRUCE_DOOR", "DARK_OAK_DOOR"):
        if any(w in name for w in ("kembali", "back", "return")) or mat.endswith("_DOOR"):
            return "back"
        if any(w in text for w in ("berikut", "next", "lanjut")):
            return "next"
        if any(w in text for w in ("sebelum", "prev")):
            return "prev"
        return "back"

    # 4. Exact command & feature matching (live CipiSMP + generic servers)
    if "betterrtp" in cmds_lc:
        if "nether" in cmds_lc:
            return "nether"
        if "the_end" in cmds_lc or "end" in cmds_lc:
            return "end_eye"
        return "rtp"
    if "warp arena" in cmds_lc or "pvp" in text:
        return "sword"
    if "warp afk" in cmds_lc or "afk" in text:
        return "bed"
    if "leaderboard" in cmds_lc or "leaderboard" in text:
        return "trophy"
    if "warp crates" in cmds_lc:
        return "crate"
    if "crates preview" in cmds_lc or "lihat hadiah" in text:
        return "book"
    if "fastercrystals" in cmds_lc or "crystal" in text:
        return "end_eye"
    if "msgtoggle" in cmds_lc or "aturan chat" in text or "pesan pribadi" in text:
        return "chat"
    if "tpatoggle" in cmds_lc or "permintaan teleport" in text:
        return "rtp"
    if "paytoggle" in cmds_lc or "pembayaran" in text:
        return "coin"
    if "sbtoggle" in cmds_lc or "scoreboard" in text or "pengaturan" in text:
        return "settings"
    if "aturan client" in text:
        return "sword"
    if "kematian" in text:
        return "skull"
    if "waktu main" in text or "playtime" in text:
        return "clock"
    if "hati" in text or "hearts" in text:
        return "heart"
    if re.search(r"\bkill\b", text):
        return "sword"

    targets = re.findall(r"\[(?:player|console|openmenu)\]\s*([^\s;]+)", cmds_lc)
    for pc in targets:
        base = pc.lstrip("/").split()[0]
        if base in ("shopkey", "keyshop", "keys"):
            return "key"
        if base in ("crate", "crates", "cipicrate"):
            return "crate"
        if base in ("skills", "skill", "sk"):
            return "skill"
        if base == "shopneth":
            return "nether"
        if base == "shopspawner":
            return "spawner"
        if base == "vote":
            return "vote"
        if base in ("discord", "socials"):
            return "discord"
        if base == "store":
            return "pearl"
        if base in ("rtp", "wild", "tpr"):
            return "rtp"
        if base in ("warps", "warp", "spawn"):
            return "compass"
        if base in ("shop", "eshop"):
            return "shop"
        if base in ("rules", "guide"):
            return "book"
        if base == "settings":
            return "settings"
        if base == "stats":
            return "profile"
        if base in ("shards", "shard"):
            return "shard"
        if base in ("bal", "balance", "money", "pay", "ah", "orders"):
            return "coin"

    # 5. Fallback by visible Indonesian/English label (headers, stats & info items)
    if "teleport acak" in text or "wilderness" in text:
        return "rtp"
    if "warps" in text:
        return "compass"
    if "peraturan" in text or "aturan umum" in text or "panduan" in text:
        return "book"
    if "rank" in text:
        return "trophy"
    if "koin" in text or "shard" in text:
        return "shard"
    if "uang" in text or "saldo" in text:
        return "coin"
    if "statistik" in text:
        return "profile"
    if "auraskills" in text or "aura skills" in text or mat == "EXPERIENCE_BOTTLE":
        return "skill"
    if "vote" in text:
        return "vote"
    if "discord" in text or "sosial media" in text:
        return "discord"
    if "store" in text:
        return "pearl"
    if "shop server" in text:
        return "shop"
    if "auction" in text:
        return "coin"
    if "[close]" in cmds_lc and not cmds_lc.replace("[close]", "").strip():
        return "close"
    return None


def dm_icon_fields(icon: str) -> dict:
    """DeluxeMenus 1.14.1 native item-model pair (load-order & NMS independent)."""
    return {"material": ICON_BASE_MATERIALS.get(icon, "PAPER"), "item_model": f"{NS}:{icon}"}


def swap_dm_item(entry: dict, icon: str | None, small_caps: bool = True) -> dict:
    new_entry = copy.deepcopy(entry)
    if icon is not None:
        for k in MODEL_OVERRIDE_KEYS:
            new_entry.pop(k, None)
        new_entry.update(dm_icon_fields(icon))
    if icon in ("filler", "wave_filler"):
        new_entry["display_name"] = " "
        new_entry.pop("lore", None)
        new_entry["hide_tooltip"] = True
        new_entry.pop("item_flags", None)
        new_entry.pop("enchantment_glint_override", None)
    else:
        if isinstance(new_entry.get("display_name"), str) and small_caps:
            new_entry["display_name"] = to_small_caps(new_entry["display_name"])
        if isinstance(new_entry.get("lore"), list):
            new_entry["lore"] = clean_lore(new_entry["lore"], small_caps=small_caps)
    return new_entry


def add_rtp_world_buttons(menu: dict, report: PatchReport) -> bool:
    """Add Nether (slot 11) & The End (slot 15) buttons to live 27-slot rtp.yml.

    BetterRTP live config explicitly enables world (NORMAL), world_nether (NETHER),
    world_the_end (NORMAL). Existing 'overworld' at slot 13 stays untouched.
    """
    items = menu.get("items")
    if not isinstance(items, dict) or menu.get("size") != 27 or "overworld" not in items:
        return False
    targets = {11, 15}
    blocked: set[int] = set()
    empty_fillers: list[str] = []
    for key, entry in items.items():
        if not isinstance(entry, dict):
            continue
        if _entry_is_filler(entry):
            if isinstance(entry.get("slots"), list):
                entry["slots"] = [s for s in entry["slots"] if s not in targets]
                if not entry["slots"]:
                    empty_fillers.append(key)
            elif entry.get("slot") in targets:
                empty_fillers.append(key)
            continue
        raw = entry.get("slots", [entry.get("slot", -1)])
        for s in (raw if isinstance(raw, list) else [raw]):
            if isinstance(s, int):
                blocked.add(s)
    for key in empty_fillers:
        del items[key]
    changed = False
    if 11 not in blocked and "nether" not in items:
        items["nether"] = {
            **dm_icon_fields("nether"),
            "slot": 11,
            "priority": 5,
            "display_name": to_small_caps("&#FB7185&lNETHER RTP"),
            "lore": [
                to_small_caps("&7Teleport acak ke dimensi Nether."),
                "",
                to_small_caps("&#FDE047▶ Klik untuk meluncur!"),
            ],
            "left_click_commands": ["[player] betterrtp world world_nether", "[close]"],
        }
        report.bump("nether")
        changed = True
    if 15 not in blocked and "the_end" not in items:
        items["the_end"] = {
            **dm_icon_fields("end_eye"),
            "slot": 15,
            "priority": 5,
            "display_name": to_small_caps("&#C084FC&lTHE END RTP"),
            "lore": [
                to_small_caps("&7Teleport acak ke dimensi The End."),
                "",
                to_small_caps("&#FDE047▶ Klik untuk meluncur!"),
            ],
            "left_click_commands": ["[player] betterrtp world world_the_end", "[close]"],
        }
        report.bump("end_eye")
        changed = True
    return changed


def wire_hub_navigation(menu_name: str, menu: dict, report: PatchReport) -> bool:
    """Connect live submenus to /cipimenu (explicit opt-out via --no-hub-nav).

    - /guide: '[player] warps|rtp|discord' -> '[openmenu] warps|rtp|socials'
    - 8 hub submenus: 'back' whose only action is '[close]' -> '[openmenu] cipimenu' + arrow label
    Never touches paid shops, requirements, or multi-action buttons.
    """
    if menu_name not in HUB_SUBMENUS:
        return False
    items = menu.get("items")
    if not isinstance(items, dict):
        return False
    changed = False

    if menu_name == "guide":
        for iid, (old_cmd, target_id) in GUIDE_DM_LINKS.items():
            entry = items.get(iid)
            if not isinstance(entry, dict):
                continue
            for key in ("left_click_commands", "click_commands"):
                cmds = entry.get(key)
                if not isinstance(cmds, list):
                    continue
                new_cmds = [
                    f"[openmenu] {target_id}"
                    if re.fullmatch(rf"\[player\]\s*/?{re.escape(old_cmd)}", c.strip(), flags=re.IGNORECASE)
                    else c
                    for c in cmds
                ]
                if new_cmds != cmds:
                    entry[key] = new_cmds
                    changed = True

    back = items.get("back")
    if isinstance(back, dict):
        non_sound = [c for c in item_commands(back) if not c.strip().lower().startswith("[sound]")]
        if [c.strip().lower() for c in non_sound] == ["[close]"]:
            back.pop("click_commands", None)
            back.pop("right_click_commands", None)
            back["left_click_commands"] = ["[openmenu] cipimenu", "[sound] UI_BUTTON_CLICK"]
            back["display_name"] = "&#F472B6&lKEMBALI KE MENU"
            back["lore"] = ["&#94A3B8Klik untuk kembali ke /menu"]
            back["material"] = "ARROW"  # ensure classify_dm_item picks the 'back' arrow icon
            changed = True
    return changed


def install_hub_files(dm_dir: Path, report: PatchReport, write, menu_alias: bool = True) -> None:
    """Register /cipimenu (/menu alias) & /cipicrate in DeluxeMenus/config.yml without overwriting existing IDs."""
    try:
        import generate_gui  # type: ignore

        generate_gui.write_deluxemenus_demo()
        generate_gui.write_deluxemenus_crate_demo()
        src_gui = generate_gui.BUILD / "DeluxeMenus" / "gui_menus"
        hub_files = {
            "cipimenu": (src_gui / "cipi_nautical_menu.yml", "cipi_nautical_menu.yml"),
            "cipicrate": (src_gui / "cipi_nautical_crate.yml", "cipi_nautical_crate.yml"),
        }
    except ImportError:
        # Standalone dist/apply-cipi-gui.py: look alongside the script in dist/build output
        here = Path(__file__).resolve().parent
        candidates = [
            here / "DeluxeMenus" / "gui_menus",
            here / "Live-Patched" / "DeluxeMenus" / "gui_menus",
            here.parent / "build" / "cipi-gui-pack" / "DeluxeMenus" / "gui_menus",
        ]
        src_gui = next((c for c in candidates if (c / "cipi_nautical_menu.yml").is_file()), None)
        if src_gui is None:
            report.warnings.append("--install-hub: cipi_nautical_menu.yml tidak ditemukan di sebelah script")
            return
        hub_files = {
            "cipimenu": (src_gui / "cipi_nautical_menu.yml", "cipi_nautical_menu.yml"),
            "cipicrate": (src_gui / "cipi_nautical_crate.yml", "cipi_nautical_crate.yml"),
        }

    gui_dir = dm_dir / "gui_menus"
    for menu_id, (src_file, fname) in hub_files.items():
        if src_file.is_file():
            doc = yaml.safe_load(src_file.read_text(encoding="utf-8"))
            if menu_id == "cipimenu" and not menu_alias:
                oc = doc.get("open_command", [])
                doc["open_command"] = [c for c in (oc if isinstance(oc, list) else [oc]) if c != "menu"]
            write(gui_dir / fname, doc)
            report.changed_files.append(f"DeluxeMenus/gui_menus/{fname}")

    cfg_path = dm_dir / "config.yml"
    if cfg_path.is_file():
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        cfg["suppress_default_italics"] = True
        gm = cfg.setdefault("gui_menus", {})
        for menu_id, fname in (("cipimenu", "cipi_nautical_menu.yml"), ("cipicrate", "cipi_nautical_crate.yml")):
            if menu_id not in gm:
                gm[menu_id] = {"file": fname}
        write(cfg_path, cfg)
        if "DeluxeMenus/config.yml" not in report.changed_files:
            report.changed_files.append("DeluxeMenus/config.yml (daftarkan cipimenu & cipicrate)")


def patch_deluxemenus(
    dm_dir: Path,
    report: PatchReport,
    write,
    small_caps: bool = True,
    install_hub: bool = False,
    add_rtp_worlds: bool = False,
    wire_hub: bool = True,
    menu_alias: bool = True,
) -> None:
    cfg_path = dm_dir / "config.yml"
    if cfg_path.is_file():
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        if cfg.get("suppress_default_italics") is not True:
            cfg["suppress_default_italics"] = True
            write(cfg_path, cfg)
            report.changed_files.append("DeluxeMenus/config.yml (suppress_default_italics: true)")

    gui_dir = dm_dir / "gui_menus"
    files = sorted(gui_dir.glob("*.yml")) if gui_dir.is_dir() else sorted(dm_dir.glob("*.yml"))
    for f in files:
        if f.name == "config.yml" or f.name.startswith("cipi_nautical"):
            continue
        data = yaml.safe_load(f.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        menus: list[tuple[str, dict]] = []
        if "menu_title" in data or "items" in data:
            menus.append((f.stem, data))
        else:
            for k, v in data.items():
                if isinstance(v, dict) and ("items" in v or "menu_title" in v):
                    menus.append((k, v))

        file_changed = False
        for menu_name, menu in menus:
            layout = pick_dm_layout(menu_name, menu)
            if layout is None:
                report.skipped.append(f"DeluxeMenus/{f.name}:{menu_name} (bukan chest 9..54 / type khusus)")
                continue
            if add_rtp_worlds and layout == f"{NS}:menu_rtp":
                if add_rtp_world_buttons(menu, report):
                    file_changed = True
            if wire_hub and wire_hub_navigation(menu_name, menu, report):
                file_changed = True
            menu["menu_title"] = gui_title(layout)
            # Force classic chest inventory for Floodgate/Bedrock players (default DM pocket
            # layout would swap menus to plain Bedrock forms, hiding the CE chest textures).
            menu["pocket-layout"] = "classic"
            file_changed = True

            # Detect self-loop buttons (e.g. live vote.yml '[player] vote' inside /vote menu)
            oc = menu.get("open_command", [])
            oc_list = {str(x).lower().lstrip("/") for x in (oc if isinstance(oc, list) else [oc])}
            items = menu.get("items")
            if isinstance(items, dict):
                for item_id, entry in list(items.items()):
                    if not isinstance(entry, dict):
                        continue
                    for cmd in item_commands(entry):
                        m = re.match(r"^\[player\]\s*/?([^\s;]+)\s*$", cmd.strip().lower())
                        if m and m.group(1) in oc_list and "vote" in oc_list:
                            report.warnings.append(
                                f"DeluxeMenus/{f.name}:{item_id} menjalankan '{cmd}' di dalam menu /{m.group(1)} "
                                f"(command asli dipertahankan; ganti ke command link voting plugin bila perlu)"
                            )
                    icon = classify_dm_item(entry)
                    swapped = swap_dm_item(entry, icon, small_caps=small_caps)
                    if swapped != entry:
                        items[item_id] = swapped
                    if icon:
                        report.bump(icon)
        if file_changed:
            write(f, data, header="# [CipiSMP v3.9] Nautical GUI title + animated icons + full small-caps (commands & requirements utuh)\n")
            report.changed_files.append(f"DeluxeMenus/{f.relative_to(dm_dir).as_posix()}")

    if install_hub:
        install_hub_files(dm_dir, report, write, menu_alias=menu_alias)


def pick_esgui_layout(data: dict, default_rows: int = 6, is_sections: bool = False) -> str:
    size = data.get("size") if isinstance(data, dict) else None
    if not isinstance(size, int) or size % 9 != 0 or not (9 <= size <= 54):
        size = default_rows * 9
    rows = size // 9
    if is_sections:
        if rows == 3:
            return f"{NS}:shop_sections_3"
        if rows == 4:
            return f"{NS}:shop_sections"
        if rows == 6:
            return f"{NS}:shop_section"
    if rows == 6:
        return f"{NS}:shop_section"
    if rows == 3:
        return f"{NS}:shop_category_3"
    if rows == 4:
        return f"{NS}:shop_category_4"
    return f"{NS}:generic_{rows}"


def esgui_total_rows(content_rows: int, nav_enabled: bool = True) -> int:
    """ESGUI v7 'gui-rows' counts CONTENT rows; an enabled nav-bar adds 1 row (max 54 slots).

    Official wiki: 'setting the value to 3 ... creates a GUI of 27 slots to put shop
    category's in and 1 row that is reserved for the navigation bar' -> 4 rows total.
    """
    return max(1, min(6, int(content_rows) + (1 if nav_enabled else 0)))


def esgui_shop_layout(total_rows: int) -> str:
    if total_rows >= 6:
        return f"{NS}:shop_section"
    if total_rows == 4:
        return f"{NS}:shop_category_4"
    if total_rows == 3:
        return f"{NS}:shop_category_3"
    return f"{NS}:generic_{max(1, min(6, total_rows))}"


def esgui_main_layout(total_rows: int) -> str:
    if total_rows == 3:
        return f"{NS}:shop_sections_3"
    if total_rows == 4:
        return f"{NS}:shop_sections"
    if total_rows >= 6:
        return f"{NS}:shop_section"
    return f"{NS}:generic_{max(1, min(6, total_rows))}"


def _esgui_slot_nums(sl: object) -> list[int]:
    """Parse 1-indexed ESGUI shop slot(s): int, list[int], or '1-9,20,24-28'."""
    if isinstance(sl, bool):
        return []
    if isinstance(sl, int):
        return [sl]
    if isinstance(sl, list):
        return [x for x in sl if isinstance(x, int) and not isinstance(x, bool)]
    if isinstance(sl, str):
        out: list[int] = []
        for part in sl.split(","):
            part = part.strip()
            m = re.fullmatch(r"(\d+)-(\d+)", part)
            if m:
                a, b = int(m.group(1)), int(m.group(2))
                if 1 <= a <= b <= 54:
                    out.extend(range(a, b + 1))
            elif part.isdigit():
                out.append(int(part))
        return out
    return []


def _esgui_page_max_slots(page: dict) -> tuple[int, int]:
    """Return (max 1-indexed slot across ALL items, max across non-dummy static items)."""
    max_all = 0
    max_static = 0
    items = page.get("items")
    if not isinstance(items, dict):
        return 0, 0
    for it in items.values():
        if not isinstance(it, dict):
            continue
        nums = _esgui_slot_nums(it.get("slot", it.get("slots")))
        if not nums:
            continue
        hi = max(nums)
        max_all = max(max_all, hi)
        if str(it.get("type", "")).lower() != "dummy":
            max_static = max(max_static, hi)
    return max_all, max_static


def esgui_shop_rows(shop_data: dict | None) -> int | None:
    """Read real ESGUI v7 CONTENT rows from shops/<Category>.yml (without the +1 nav-bar row).

    Explicit pages.*.gui-rows (or root gui-rows) wins (all 6 real live categories use 3).
    When omitted (live Test.yml), infer content rows needed for the highest 1-indexed slot.
    """
    if not isinstance(shop_data, dict) or not isinstance(shop_data.get("pages"), dict):
        return None
    root = shop_data.get("gui-rows")
    pages = shop_data["pages"]
    explicit = [
        p["gui-rows"] for p in pages.values()
        if isinstance(p, dict) and isinstance(p.get("gui-rows"), int) and not isinstance(p.get("gui-rows"), bool)
        and 1 <= p["gui-rows"] <= 6
    ]
    if isinstance(root, int) and not isinstance(root, bool) and 1 <= root <= 6:
        explicit.append(root)
    if explicit:
        return max(explicit)
    max_slot = max(
        (_esgui_page_max_slots(p)[0] for p in pages.values() if isinstance(p, dict)),
        default=0,
    )
    if max_slot <= 0:
        return None
    return max(2, min(5, (max_slot + 8) // 9))


def _esgui_icon_for_nav(entry: dict) -> str | None:
    action = str(entry.get("action", "")).upper()
    mat = str(entry.get("material", "")).upper()
    name = strip_colors(entry.get("name", entry.get("displayname", "")))
    if mat == "SUNFLOWER":
        return "coin"
    if mat == "NAME_TAG":
        return "profile"
    if mat == "BOOK":
        return "book"
    if mat in ("PINK_TULIP", "PINK_SHULKER_BOX"):
        return "shop"
    if mat == "LEVER" and action == "TOGGLE_MODE":
        return "settings"
    if action == "PAGE_BACK":
        return "prev"
    if action == "PAGE_NEXT":
        return "next"
    if action == "BACK":
        return "close" if "tutup" in name else "back"
    if action == "CLOSE":
        return "close"
    if action == "CONFIRM_TRANSACTION":
        return "confirm_yes"
    if action == "SELL_ALL":
        return "coin"
    if action == "OPEN_BUY_STACKS":
        return "crate"
    if "saldo" in name or "balance" in name:
        return "coin"
    if "%player_name%" in str(entry.get("name", "")):
        return "profile"
    if "cara pakai" in name:
        return "book"
    if "ᴄɪᴘɪ" in name or "cipishop" in name or "cipi" in name:
        return "shop"
    return None


def _is_pure_esgui_filler(entry: dict) -> bool:
    """Blank decorative glass/pane with no action & no internal type (safe to omit in tx screens)."""
    if not isinstance(entry, dict) or "action" in entry or "type" in entry:
        return False
    mat = str(entry.get("material", "")).upper()
    raw_name = str(entry.get("name", entry.get("displayname", "")))
    return _is_filler_material(mat) and mat != "AIR" and strip_colors(raw_name) in ("", "&r", "r")


def _fix_esgui_v7_page_rows(f_name: str, data: dict, report: PatchReport) -> bool:
    """Add missing per-page 'gui-rows' in v7 shops/*.yml so no item is dropped as out-of-range.

    Live Test.yml omits gui-rows on all 19 pages: ESGUI 7.3.4 sizes them from non-dummy items
    (slot 11..17 -> 18 slots) and rejects all 8 dummy deco items at slots 20..27 per page.
    Setting gui-rows: 3 (27 content slots + 1 nav row) keeps every slot & price untouched.
    Explicit gui-rows set by the admin is NEVER overwritten; unresolved overflow is reported.
    """
    pages = data.get("pages")
    if not isinstance(pages, dict):
        return False
    root_rows = data.get("gui-rows")
    has_root_rows = isinstance(root_rows, int) and not isinstance(root_rows, bool) and 1 <= root_rows <= 6
    changed = False
    for pno, page in pages.items():
        if not isinstance(page, dict) or not isinstance(page.get("items"), dict):
            continue
        # Legacy 'size'-keyed files are handled by _check_esgui_overflow instead.
        if "size" in page or "size" in data:
            continue
        has_page_rows = (
            isinstance(page.get("gui-rows"), int) and not isinstance(page.get("gui-rows"), bool)
            and 1 <= page["gui-rows"] <= 6
        )
        max_all, max_static = _esgui_page_max_slots(page)
        if max_all <= 0:
            continue
        if has_page_rows or has_root_rows:
            rows = page["gui-rows"] if has_page_rows else root_rows
            capacity = min(45, rows * 9)
        else:
            # ESGUI v7 default when gui-rows is omitted: auto-size from static items, min 2 rows.
            capacity = min(45, max(18, ((max_static + 8) // 9) * 9))
        if max_all > capacity and not (has_page_rows or has_root_rows):
            needed = max(2, min(5, (max_all + 8) // 9))
            page["gui-rows"] = needed
            capacity = min(45, needed * 9)
            changed = True
            report.bump("esgui_gui_rows_added")
        if max_all > capacity:
            report.warnings.append(
                f"EconomyShopGUI/shops/{f_name} halaman {pno}: slot {max_all} melebihi kapasitas konten "
                f"{capacity} (naikkan gui-rows tanpa mengubah slot item)"
            )
    return changed


def _patch_esgui_item(entry: dict, report: PatchReport, small_caps: bool = True) -> bool:
    """Patch one ESGUI item dict in-place: AIR for glass fillers, item-model for nav icons, small-caps text."""
    if not isinstance(entry, dict):
        return False
    before = copy.deepcopy(entry)
    mat = str(entry.get("material", "")).upper()
    raw_name = str(entry.get("name", entry.get("displayname", "")))
    has_action = "action" in entry or "type" in entry
    if _is_filler_material(mat) and strip_colors(raw_name) in ("", "&r", "r") and not has_action:
        entry["material"] = "AIR"
        entry["name"] = " "
        entry.pop("item-model", None)
        report.bump("esgui_air_filler")
    else:
        icon = _esgui_icon_for_nav(entry)
        if icon:
            # Paper ItemMeta#setItemModel reads assets/cipi_gui/items/<icon>.json (generated by CE
            # from item id cipi_gui:<icon>), NOT models/item/gui/<icon>.json!
            entry["item-model"] = f"{NS}:{icon}"
            report.bump(f"esgui_{icon}")
        for nk in ("name", "displayname"):
            if isinstance(entry.get(nk), str) and small_caps and entry[nk].strip():
                entry[nk] = to_small_caps(entry[nk])
        if isinstance(entry.get("lore"), list):
            entry["lore"] = clean_lore(entry["lore"], small_caps=small_caps)
    return entry != before


def _check_esgui_overflow(f_name: str, data: dict, report: PatchReport) -> None:
    size = data.get("size")
    pages = data.get("pages")
    if isinstance(pages, dict):
        for pno, page in pages.items():
            if not isinstance(page, dict):
                continue
            pitems = page.get("items", {})
            psize = page.get("size", size)
            if isinstance(pitems, dict) and isinstance(psize, int):
                for pe in pitems.values():
                    if isinstance(pe, dict):
                        sl = pe.get("slot", pe.get("slots", -1))
                        nums = (
                            [sl]
                            if isinstance(sl, int)
                            else [x for x in sl if isinstance(x, int)]
                            if isinstance(sl, list)
                            else []
                        )
                        if nums and max(nums) >= psize:
                            report.warnings.append(
                                f"EconomyShopGUI/shops/{f_name} halaman {pno}: slot {max(nums)} >= size {psize} (penyebab warning out-of-range)"
                            )
    elif isinstance(size, int) and isinstance(data.get("items"), dict):
        max_slot = -1
        for entry in data["items"].values():
            if isinstance(entry, dict) and isinstance(entry.get("slot"), int):
                max_slot = max(max_slot, entry["slot"])
        if max_slot >= size:
            report.warnings.append(
                f"EconomyShopGUI/shops/{f_name}: slot {max_slot} >= size {size} (penyebab warning out-of-range)"
            )


def patch_economyshopgui(es_dir: Path, report: PatchReport, write, small_caps: bool = True) -> None:
    header = "# [CipiSMP v3.9] Nautical GUI + full small-caps (harga, slot & item 100% tidak diubah)\n"

    # 1. Monolithic sections.yml (older ESGUI) if present
    sec_path = es_dir / "sections.yml"
    if sec_path.is_file():
        data = yaml.safe_load(sec_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            changed = False
            if "title" in data:
                data["title"] = gui_title(pick_esgui_layout(data, 4, True))
                changed = True
            sections = data.get("sections")
            if isinstance(sections, dict):
                for sec in sections.values():
                    if isinstance(sec, dict):
                        size = sec.get("size", data.get("size", 27))
                        if isinstance(size, int) and size % 9 == 0 and 9 <= size <= 54:
                            sec["title"] = gui_title(pick_esgui_layout({"size": size}, 4, True))
                            changed = True
            if changed:
                write(sec_path, data, header=header)
                report.changed_files.append("EconomyShopGUI/sections.yml")

    # 2. Split sections/*.yml (live EconomyShopGUI v7: each section holds its page 'title',
    # while actual row count lives in shops/<Category>.yml -> pages.*.gui-rows!)
    sec_dir = es_dir / "sections"
    shops_dir = es_dir / "shops"
    if sec_dir.is_dir():
        for f in sorted(sec_dir.glob("*.yml")):
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            changed = False
            if "title" in data:
                shop_file = shops_dir / f.name
                shop_data = yaml.safe_load(shop_file.read_text(encoding="utf-8")) if shop_file.is_file() else None
                rows = esgui_shop_rows(shop_data)
                if rows is not None and not (isinstance(data.get("size"), int) and data["size"] % 9 == 0):
                    layout = esgui_shop_layout(esgui_total_rows(rows))
                else:
                    layout = pick_esgui_layout(data, 6, False)
                new_title = gui_title(layout)
                if data["title"] != new_title:
                    data["title"] = new_title
                    changed = True
            if isinstance(data.get("fill-item"), dict):
                if data["fill-item"].get("material") != "AIR":
                    data["fill-item"]["material"] = "AIR"
                    data["fill-item"]["name"] = " "
                    changed = True
                    report.bump("esgui_air_filler")
            if isinstance(data.get("item"), dict):
                if _patch_esgui_item(data["item"], report, small_caps=small_caps):
                    changed = True
            if changed:
                write(f, data, header=header)
                report.changed_files.append(f"EconomyShopGUI/sections/{f.name}")

    # 3. shops/*.yml — prices, slots, gui-rows, materials & pages preserved; item names small-caps.
    # In ESGUI v7 shops/*.yml has NO root 'title' (title lives in sections/*.yml): never inject one!
    if shops_dir.is_dir():
        for f in sorted(shops_dir.glob("*.yml")):
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            _check_esgui_overflow(f.name, data, report)
            changed = _fix_esgui_v7_page_rows(f.name, data, report)
            if "title" in data:
                rows = esgui_shop_rows(data) or 5
                layout = (
                    pick_esgui_layout(data, 6, False)
                    if isinstance(data.get("size"), int)
                    else esgui_shop_layout(esgui_total_rows(rows))
                )
                new_title = gui_title(layout)
                if data.get("title") != new_title:
                    data["title"] = new_title
                    changed = True
            pages = data.get("pages")
            if isinstance(pages, dict):
                for page in pages.values():
                    if isinstance(page, dict) and isinstance(page.get("items"), dict):
                        for entry in page["items"].values():
                            if isinstance(entry, dict):
                                if str(entry.get("type", "")).lower() == "dummy":
                                    entry["material"] = "AIR"
                                    entry["name"] = " "
                                    changed = True
                                else:
                                    for nk in ("name", "displayname"):
                                        if isinstance(entry.get(nk), str) and small_caps:
                                            sc = to_small_caps(entry[nk])
                                            if sc != entry[nk]:
                                                entry[nk] = sc
                                                changed = True
                                    if isinstance(entry.get("lore"), list):
                                        cl = clean_lore(entry["lore"], small_caps=small_caps)
                                        if cl != entry["lore"]:
                                            entry["lore"] = cl
                                            changed = True
            if changed:
                write(f, data, header=header)
                report.changed_files.append(f"EconomyShopGUI/shops/{f.name}")

    # 4. config.yml — real ESGUI v7 keys (main-menu, *-nav-bar, buy/sell screens, language-file)
    cfg_path = es_dir / "config.yml"
    lang_name = "lang-en.yml"
    if cfg_path.is_file():
        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        changed = False
        lang_name = str(data.get("language-file", "lang-en.yml"))

        for key in ("main-menu-title", "shop-menu-title"):
            if key in data:
                rows = 4 if key == "main-menu-title" else 6
                data[key] = gui_title(pick_esgui_layout({}, rows, key == "main-menu-title"))
                changed = True

        main_menu = data.get("main-menu")
        if isinstance(main_menu, dict) and isinstance(main_menu.get("fill-item"), dict):
            fi = main_menu["fill-item"]
            if fi.get("material") != "AIR" or fi.get("enable") is not False:
                fi["material"] = "AIR"
                fi["name"] = " "
                if "enable" in fi:
                    fi["enable"] = False
                changed = True
                report.bump("esgui_air_filler")

        # Nav bars: keep every key (main-menu-nav-bar uses key order 1..9 as slot fallback!).
        # material: AIR is valid in ESGUI nav bars (default shopstands nav bar uses it).
        for bar_key in (
            "main-menu-nav-bar",
            "shops-nav-bar",
            "transaction-screens-nav-bar",
            "sellgui-nav-bar",
        ):
            bar = data.get(bar_key)
            if isinstance(bar, dict) and isinstance(bar.get("items"), dict):
                for entry in bar["items"].values():
                    if _patch_esgui_item(entry, report, small_caps=small_caps):
                        changed = True

        # Transaction screens: ESGUI 7 builds a TransactionItem per entry; material: AIR yields
        # a null ItemStack -> NPE in TransactionItem.getPlaceholders (item.hasItemMeta()).
        # Pure blank glass fillers have explicit 0-indexed slots and zero behavior: omit them so
        # those slots stay naturally empty; keep SELECTED_ITEM, CONFIRM & every action item intact.
        tx_rows: dict[str, int] = {}
        for scr_key in ("buy-screen", "sell-screen", "buy-stacks-screen"):
            scr = data.get(scr_key)
            if isinstance(scr, dict) and isinstance(scr.get("menu-size"), int) and not isinstance(scr.get("menu-size"), bool):
                tx_rows[scr_key] = max(1, min(6, scr["menu-size"]))
            if isinstance(scr, dict) and isinstance(scr.get("items"), dict):
                for ik, entry in list(scr["items"].items()):
                    if not isinstance(entry, dict) or str(entry.get("type", "")).upper() == "SELECTED_ITEM":
                        continue
                    if _is_pure_esgui_filler(entry) or (
                        str(entry.get("material", "")).upper() == "AIR"
                        and "action" not in entry and "type" not in entry
                    ):
                        del scr["items"][ik]
                        changed = True
                        report.bump("esgui_tx_filler_removed")
                        continue
                    if _patch_esgui_item(entry, report, small_caps=small_caps):
                        changed = True

        main_rows = 3
        if isinstance(main_menu, dict) and isinstance(main_menu.get("gui-rows"), int) and not isinstance(main_menu.get("gui-rows"), bool):
            main_rows = main_menu["gui-rows"]
        main_bar = data.get("main-menu-nav-bar")
        main_nav_on = not (isinstance(main_bar, dict) and main_bar.get("enabled") is False)
        main_total = esgui_total_rows(main_rows, main_nav_on)
        sell_rows = 6
        if (
            isinstance(data.get("sellgui-screen"), dict)
            and isinstance(data["sellgui-screen"].get("gui-rows"), int)
            and not isinstance(data["sellgui-screen"].get("gui-rows"), bool)
        ):
            sell_rows = data["sellgui-screen"]["gui-rows"]

        if changed:
            write(cfg_path, data, header="# [CipiSMP v3.9] Nautical GUI nav-bar & full small-caps (harga & ekonomi utuh)\n")
            report.changed_files.append("EconomyShopGUI/config.yml")
    else:
        main_total, sell_rows, tx_rows = 4, 6, {}

    # 5. LanguageFiles/<language-file> — inventory titles live here in ESGUI v7!
    lang_path = es_dir / "LanguageFiles" / lang_name
    if lang_path.is_file():
        lang = yaml.safe_load(lang_path.read_text(encoding="utf-8"))
        if isinstance(lang, dict):
            changed = False

            def _tx_layout(scr_key: str) -> str:
                r = tx_rows.get(scr_key, 3)
                return f"{NS}:confirm" if r == 3 else f"{NS}:generic_{r}"

            title_map = {
                "inventory-main-shop-title": esgui_main_layout(main_total),
                "inventory-sellgui-title": f"{NS}:sellgui" if sell_rows == 6 else f"{NS}:generic_{max(1, min(6, sell_rows))}",
                "inventory-buystacks-title": _tx_layout("buy-stacks-screen"),
                "inventory-howmuchbuy-title": _tx_layout("buy-screen"),
                "inventory-howmuchsell-title": _tx_layout("sell-screen"),
            }
            for k, lay in title_map.items():
                if k in lang:
                    lang[k] = gui_title(lay)
                    changed = True
            if changed:
                write(lang_path, lang, header="# [CipiSMP v3.9] Nautical GUI inventory titles\n")
                report.changed_files.append(f"EconomyShopGUI/LanguageFiles/{lang_name}")


# ---------------------------------------------------------------------------
# AuraSkills v4.0 (Slate menus + config + messages) — non-destructive, PyYAML-only
# ---------------------------------------------------------------------------

AURA_MENU_LAYOUTS: dict[str, str] = {
    "skills": "aura_skills",
    "stats": "aura_stats",
    "level_progression": "aura_progression",
    "abilities": "aura_abilities",
    "sources": "aura_sources",
    "stat_info": "aura_stat_info",
}

# Pure navigation buttons only: (vanilla non-AIR base material, cipi_gui icon).
# player_head / skull_meta items and ALL skill/stat/trait/level-node templates stay untouched so
# skin textures, potion_data, flags, {internal} placeholders & {{message}} keys keep working 1:1.
AURA_COMMON_NAV: dict[str, tuple[str, str]] = {
    "back": ("spectral_arrow", "back"),
    "close": ("barrier", "close"),
    "next_page": ("arrow", "next"),
    "previous_page": ("arrow", "prev"),
}
AURA_MENU_NAV: dict[str, dict[str, tuple[str, str]]] = {
    "level_progression": {
        "rank": ("paper", "trophy"),
        "sources": ("experience_bottle", "map"),
        "abilities": ("light_blue_dye", "mana"),
        "job": ("gold_ingot", "coin"),
    },
    "sources": {
        "sorter": ("hopper", "sort"),
    },
}

AURA_ACTIONBAR_VALUES: dict[str, str] = {
    "hp_display": "<red>HP {hp}/{max_hp}",
    "mana_display": "<aqua>MP {mana}/{max_mana}",
    "idle": (
        "<dark_gray>[ {{action_bar.hp_display}} <dark_gray>| {{action_bar.mana_display}} "
        "<dark_gray>| <gold>PWR %auraskills_power% <dark_gray>| "
        "<yellow>$%vault_eco_balance_formatted% <dark_gray>]"
    ),
}


def _slate_pos_slot(pos: object) -> int | None:
    if isinstance(pos, str) and "," in pos:
        r_s, c_s = pos.split(",", 1)
        try:
            r, c = int(r_s.strip()), int(c_s.strip())
        except ValueError:
            return None
        if 0 <= r < 6 and 0 <= c < 9:
            return r * 9 + c
    return None


def patch_auraskills(
    aura_dir: Path,
    report: PatchReport,
    write,
    hub_command: str = "cipimenu",
) -> None:
    """Patch AuraSkills config, actionbar messages & 6 Slate menus without touching gameplay values.

    - config.yml: disables AuraSkills '/stats' command alias (DeluxeMenus owns /stats; AuraSkills
      stats remain one click away via /skills -> stats button), enables PAPI in actionbar & menus.
    - messages/*.yml: framed CipiSMP actionbar HP | MP | PWR | Balance; original {hp}/{mana}/{{...}}
      message references stay intact, and xp/maxed/boss_bar formats are left untouched.
    - menus/*.yml: CE title via PAPI + options.format_title: false (Slate resolves title replacers &
      PAPI first, then skips MiniMessage round-trip), fill.enabled: false (drops black glass panes so
      the opaque painted panels show), native item_model on pure nav buttons, optional /menu return
      button at slot 36 (4,0) in skills.yml ONLY when that slot is free.
    """
    cfg_path = aura_dir / "config.yml"
    if cfg_path.is_file():
        orig = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        if isinstance(orig, dict):
            cfg = copy.deepcopy(orig)
            cmds = cfg.get("commands")
            if isinstance(cmds, dict) and isinstance(cmds.get("stats"), dict):
                if cmds["stats"].get("enabled") is not False:
                    cmds["stats"]["enabled"] = False
                    report.bump("aura_stats_cmd_disabled")
            ab = cfg.setdefault("action_bar", {})
            if isinstance(ab, dict):
                ab["placeholder_api"] = True
                if isinstance(ab.get("update_period"), (int, float)) and ab["update_period"] > 4:
                    ab["update_period"] = 4
            menus_cfg = cfg.setdefault("menus", {})
            if isinstance(menus_cfg, dict):
                menus_cfg["placeholder_api"] = True
            if cfg.get("enable_roman_numerals") is True:
                cfg["enable_roman_numerals"] = False
            if cfg != orig:
                write(cfg_path, cfg, header="# [CipiSMP v4.0] /stats diserahkan ke DeluxeMenus; PAPI actionbar & menu aktif\n")
                report.changed_files.append("AuraSkills/config.yml")

    msg_dir = aura_dir / "messages"
    if msg_dir.is_dir():
        for mf in sorted(msg_dir.glob("*.yml")):
            orig = yaml.safe_load(mf.read_text(encoding="utf-8"))
            if not isinstance(orig, dict) or not isinstance(orig.get("action_bar"), dict):
                continue
            msg = copy.deepcopy(orig)
            ab = msg["action_bar"]
            changed = False
            for key, val in AURA_ACTIONBAR_VALUES.items():
                if key in ab and ab[key] != val:
                    ab[key] = val
                    changed = True
            if changed:
                write(mf, msg, header="# [CipiSMP v4.0] Actionbar Nautical: HP | MP | PWR | Saldo (placeholder internal utuh)\n")
                report.changed_files.append(f"AuraSkills/messages/{mf.name}")
                report.bump("aura_actionbar")

    menu_dir = aura_dir / "menus"
    if not menu_dir.is_dir():
        return
    for mf in sorted(menu_dir.glob("*.yml")):
        layout = AURA_MENU_LAYOUTS.get(mf.stem)
        if layout is None:
            continue
        orig = yaml.safe_load(mf.read_text(encoding="utf-8"))
        if not isinstance(orig, dict) or not isinstance(orig.get("size"), int):
            continue
        doc = copy.deepcopy(orig)
        doc["title"] = f"{TITLE_PREFIX.removeprefix('&f')}{layout}%"
        opts = doc.setdefault("options", {})
        if not isinstance(opts, dict):
            opts = {}
            doc["options"] = opts
        opts["format_title"] = False
        if isinstance(doc.get("fill"), dict) and doc["fill"].get("enabled") is not False:
            doc["fill"]["enabled"] = False
            report.bump("aura_fill_disabled")

        nav = {**AURA_COMMON_NAV, **AURA_MENU_NAV.get(mf.stem, {})}
        items = doc.get("items")
        if isinstance(items, dict):
            occupied: set[int] = set()
            for iid, entry in items.items():
                if not isinstance(entry, dict):
                    continue
                sl = _slate_pos_slot(entry.get("pos"))
                if sl is not None:
                    occupied.add(sl)
                if iid not in nav:
                    continue
                mat_now = str(entry.get("material", "")).lower()
                if mat_now == "player_head" or "skull_meta" in entry:
                    continue
                fallback_mat, icon = nav[iid]
                for mk in MODEL_OVERRIDE_KEYS:
                    entry.pop(mk, None)
                # Keep the menu's original valid non-AIR material (maximally non-destructive);
                # only fill from the icon base table when material is missing/AIR.
                if not mat_now or mat_now == "air":
                    entry["material"] = ICON_BASE_MATERIALS.get(icon, fallback_mat.upper()).lower()
                entry["item_model"] = f"{NS}:{icon}"
                report.bump(f"aura_{icon}")
            # Optional /menu return on /skills bottom-left (slot 36 = 4,0) only if genuinely free.
            # NOTE: Slate 'size' is expressed in ROWS (5 rows = 45 slots), unlike DM's slot count.
            rows_count = orig["size"] if orig["size"] <= 6 else orig["size"] // 9
            if (
                mf.stem == "skills"
                and hub_command
                and "cipi_hub" not in items
                and 36 not in occupied
                and rows_count >= 5
            ):
                items["cipi_hub"] = {
                    "pos": "4,0",
                    "material": "spectral_arrow",
                    "item_model": f"{NS}:back",
                    "display_name": "<gold>Menu Utama",
                    "lore": ["<gray>Kembali ke /menu CipiSMP"],
                    "on_click": [{"type": "command", "command": hub_command, "executor": "player"}],
                }
                report.bump("aura_hub_back")
        if doc != orig:
            write(mf, doc, header=f"# [CipiSMP v4.0] Panel {layout} (slot, track, template & placeholder internal utuh)\n")
            report.changed_files.append(f"AuraSkills/menus/{mf.name}")
            report.bump("aura_menus_patched")


def patch_plugins(
    src: Path,
    dst: Path,
    small_caps: bool = True,
    install_hub: bool = False,
    add_rtp_worlds: bool = False,
    wire_hub: bool = True,
    menu_alias: bool = True,
    auraskills: bool = True,
) -> PatchReport:
    """Reusable API used by both CLI and generate_gui.py (deterministic Live-Patched build)."""
    src = src.resolve()
    dst = dst.resolve()
    in_place = src == dst
    dst.mkdir(parents=True, exist_ok=True)
    report = PatchReport()

    def write(src_file: Path, data: dict, header: str = "") -> None:
        rel = src_file.relative_to(src)
        out_file = dst / rel
        out_file.parent.mkdir(parents=True, exist_ok=True)
        if in_place and src_file.is_file():
            bak = src_file.with_suffix(src_file.suffix + ".bak-cipi")
            if not bak.exists():
                shutil.copyfile(src_file, bak)
        text = header + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=140)
        out_file.write_text(text, encoding="utf-8")

    dm = src / "DeluxeMenus"
    es = src / "EconomyShopGUI"
    if dm.is_dir():
        patch_deluxemenus(
            dm, report, write,
            small_caps=small_caps, install_hub=install_hub, add_rtp_worlds=add_rtp_worlds,
            wire_hub=wire_hub, menu_alias=menu_alias,
        )
    else:
        report.skipped.append("DeluxeMenus/ tidak ditemukan")
    if es.is_dir():
        patch_economyshopgui(es, report, write, small_caps=small_caps)
    else:
        report.skipped.append("EconomyShopGUI/ tidak ditemukan")
    aura = src / "AuraSkills"
    if auraskills and aura.is_dir():
        patch_auraskills(aura, report, write)
    elif not aura.is_dir():
        report.skipped.append("AuraSkills/ tidak ditemukan (opsional)")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plugins", required=True, type=Path, help="Folder plugins/ asli (berisi DeluxeMenus/ & EconomyShopGUI/)")
    ap.add_argument("--out", type=Path, help="Folder output (default: <plugins>-cipi-patched)")
    ap.add_argument("--in-place", action="store_true", help="Tulis langsung dengan backup *.bak-cipi per file")
    ap.add_argument("--keep-case", action="store_true", help="Jangan ubah display_name/lore ke full small-caps")
    ap.add_argument("--install-hub", action="store_true", help="Pasang & daftarkan /menu (/cipimenu) dan /cipicrate di DeluxeMenus/config.yml")
    ap.add_argument("--add-rtp-worlds", action="store_true", help="Tambahkan tombol Nether & The End di rtp.yml (slot 11 & 15)")
    ap.add_argument("--no-hub-nav", action="store_true", help="Jangan arahkan tombol back submenu ke /cipimenu (tetap [close])")
    ap.add_argument("--no-menu-alias", action="store_true", help="Jangan daftarkan alias /menu (hanya /cipimenu & /menum)")
    ap.add_argument("--no-auraskills", action="store_true", help="Lewati patch AuraSkills (config, actionbar & 6 menu Slate)")
    args = ap.parse_args()

    src = args.plugins.resolve()
    if not src.is_dir():
        raise SystemExit(f"Folder tidak ditemukan: {src}")
    dst = src if args.in_place else (args.out or src.with_name(src.name + "-cipi-patched")).resolve()

    report = patch_plugins(
        src, dst,
        small_caps=not args.keep_case,
        install_hub=args.install_hub,
        add_rtp_worlds=args.add_rtp_worlds,
        wire_hub=not args.no_hub_nav,
        menu_alias=not args.no_menu_alias,
        auraskills=not args.no_auraskills,
    )
    summary = {
        "output_dir": str(dst.resolve()),
        "in_place": dst.resolve() == src,
        "changed_files": sorted(dict.fromkeys(report.changed_files)),
        "item_swaps": dict(sorted(report.item_swaps.items())),
        "skipped": report.skipped,
        "warnings": report.warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
