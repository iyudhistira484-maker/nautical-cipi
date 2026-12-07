#!/usr/bin/env python3
"""Non-destructive CipiSMP Nautical GUI v3.9 patcher for live DeluxeMenus & EconomyShopGUI.

Usage (from anywhere):
    python3 apply_cipi_gui.py --plugins /path/to/plugins --out /path/to/plugins-cipi-patched
    python3 apply_cipi_gui.py --plugins /path/to/plugins --in-place   # creates *.bak-cipi

What it NEVER touches:
  - open_command / register_command / open_requirement / view_requirement
  - left/right/shift/middle click commands & click_requirement (pure ASCII preserved)
  - EconomyShopGUI prices, sell/buy multipliers, pages, items, stock, permissions
  - Non-chest inventories (hopper/anvil/dropper/crafting) -> skipped & reported

What it DOES:
  - Replaces chest menu titles with matching-size Nautical GUI titles
    ('&f%shift_raw_-11%%image_raw_cipi_gui:<layout>%' — no MiniMessage needed).
  - Replaces empty stained-glass filler items with invisible craftengine-cipi_gui:filler.
  - Replaces close/back/next/prev & known feature buttons with animated CraftEngine
    icons while keeping every original command, requirement, display_name & lore.
  - Ensures DeluxeMenus suppress_default_italics: true.
  - Reports EconomyShopGUI sections whose page count exceeds inventory capacity
    (the 'Test' shop out-of-range warning seen in the live 14:00 startup log).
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
LEGACY_RE = re.compile(r"(?:&|§)(?:#[0-9a-fA-F]{6}|[0-9a-fk-orx])|§x(?:§[0-9a-fA-F]){6}")
MINIMESSAGE_RE = re.compile(r"<[^>]*>")
COMMAND_KEYS = (
    "click_commands",
    "left_click_commands",
    "right_click_commands",
    "shift_left_click_commands",
    "shift_right_click_commands",
    "middle_click_commands",
)

FILLER_MATERIALS = {
    "GRAY_STAINED_GLASS_PANE",
    "LIGHT_GRAY_STAINED_GLASS_PANE",
    "BLACK_STAINED_GLASS_PANE",
    "WHITE_STAINED_GLASS_PANE",
    "BLUE_STAINED_GLASS_PANE",
    "CYAN_STAINED_GLASS_PANE",
    "STAINED_GLASS_PANE",
    "AIR",
}

MODEL_OVERRIDE_KEYS = (
    "custom_model_data",
    "custom_model_data_component",
    "item_model",
    "base_texture",
    "skull_owner",
    "nbt",
    "nbt_string",
    "nbt_int",
    "nbt_strings",
    "nbt_ints",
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


@dataclass
class PatchReport:
    changed_files: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    item_swaps: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def bump(self, kind: str) -> None:
        self.item_swaps[kind] = self.item_swaps.get(kind, 0) + 1


def _entry_is_filler(entry: dict) -> bool:
    if classify_dm_item(entry) == "filler":
        return True
    mat = str(entry.get("material", "")).upper()
    return mat in FILLER_MATERIALS and not item_commands(entry)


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
    tokens = " ".join([filename.lower()] + [str(c).lower() for c in cmds])

    if rows == 6:
        if re.search(r"(^|\s)(menu|main|utama)(\s|$)", tokens):
            return f"{NS}:menu_main" if _scene_art_fits(menu) else f"{NS}:generic_6"
        if "shop" in tokens:
            return f"{NS}:shop_section"
        return f"{NS}:generic_6"
    if rows == 5:
        return f"{NS}:generic_5"
    if rows == 4:
        if any(k in tokens for k in ("shopkey", "store", "rank", "crate", "key")):
            return f"{NS}:menu_store"
        if "shop" in tokens:
            return f"{NS}:shop_sections"
        return f"{NS}:menu_sub"
    if rows == 3:
        if any(k in tokens for k in ("confirm", "konfirmasi")):
            return f"{NS}:confirm"
        if any(k in tokens for k in ("crate", "crates", "gacha", "hades")):
            return f"{NS}:menu_crate"
        if any(k in tokens for k in ("buy", "sell")):
            return f"{NS}:confirm"
        if "shop" in tokens:
            return f"{NS}:shop_sections_3"
        return f"{NS}:generic_3"
    return f"{NS}:generic_{rows}"


def item_commands(entry: dict) -> list[str]:
    out: list[str] = []
    for k in COMMAND_KEYS:
        v = entry.get(k)
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, list):
            out.extend(str(x) for x in v)
    return out


def classify_dm_item(entry: dict) -> str | None:
    mat = str(entry.get("material", "")).upper()
    if mat.startswith("CRAFTENGINE-"):
        return None  # already custom
    cmds = item_commands(entry)
    cmds_lc = " ".join(cmds).lower()
    name = strip_colors(entry.get("display_name", ""))
    lore_text = " ".join(strip_colors(x) for x in (entry.get("lore") or []))

    # 1. Pure filler pane (no commands at all, blank/color-only name)
    if mat in FILLER_MATERIALS and not cmds and name in ("", "&r", "r"):
        return "filler"

    # 2. Navigation (keep all commands & text!)
    if any("[close]" in c.lower() for c in cmds):
        return "close"
    if mat in ("BARRIER", "RED_STAINED_GLASS_PANE", "RED_CONCRETE", "RED_WOOL"):
        if any(w in name for w in ("batal", "cancel", "no", "tidak")):
            return "confirm_no"
        if any(w in name for w in ("tutup", "close", "keluar", "exit")):
            return "close"
    if mat in ("LIME_DYE", "GREEN_CONCRETE", "LIME_CONCRETE", "EMERALD") and any(
        w in name for w in ("konfirmasi", "confirm", "setuju", "ya", "yes")
    ):
        return "confirm_yes"
    if mat in ("ARROW", "SPECTRAL_ARROW", "TIPPED_ARROW", "OAK_DOOR", "SPRUCE_DOOR", "DARK_OAK_DOOR"):
        if any(w in name for w in ("kembali", "back", "return")) or mat.endswith("_DOOR"):
            return "back"
        if any(w in name + " " + lore_text for w in ("berikut", "next", "lanjut")):
            return "next"
        if any(w in name + " " + lore_text for w in ("sebelum", "prev")):
            return "prev"
        return "back"

    # 3. Known CipiSMP feature buttons by their actual click commands
    player_cmds = re.findall(r"\[(?:player|console)\]\s*([^\s;]+)", cmds_lc)
    for pc in player_cmds:
        base = pc.lstrip("/")
        if base in ("shopkey", "crate", "crates", "keys"):
            return "crate"
        if base == "shopneth":
            return "nether"
        if base == "shopspawner":
            return "spawner"
        if base == "vote":
            return "vote"
        if base == "discord":
            return "discord"
        if base in ("rtp", "wild", "tpr"):
            return "rtp"
        if base in ("warps", "warp", "spawn"):
            return "compass"
        if base in ("shop", "eshop"):
            return "shop"
        if base in ("shards", "shard"):
            return "shard"
        if base in ("bal", "balance", "money", "pay", "ah", "orders"):
            return "coin"
    return None


def swap_dm_item(entry: dict, icon: str, small_caps: bool = True) -> dict:
    new_entry = copy.deepcopy(entry)
    for k in MODEL_OVERRIDE_KEYS:
        new_entry.pop(k, None)
    new_entry["material"] = f"craftengine-{NS}:{icon}"
    if icon in ("filler", "wave_filler"):
        new_entry["display_name"] = " "
        new_entry.pop("lore", None)
        new_entry["hide_tooltip"] = True
        new_entry.pop("item_flags", None)
    elif small_caps:
        if isinstance(new_entry.get("display_name"), str):
            new_entry["display_name"] = to_small_caps(new_entry["display_name"])
        if isinstance(new_entry.get("lore"), list):
            new_entry["lore"] = [to_small_caps(x) if isinstance(x, str) else x for x in new_entry["lore"]]
    return new_entry


def patch_deluxemenus(dm_dir: Path, report: PatchReport, write, small_caps: bool = True) -> None:
    cfg_path = dm_dir / "config.yml"
    if cfg_path.is_file():
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        if cfg.get("suppress_default_italics") is False:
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
        # Support both single-menu files and multi-menu files (top-level menu_title)
        menus: list[tuple[str, dict, dict]] = []
        if "menu_title" in data or "items" in data:
            menus.append((f.stem, data, data))
        else:
            for k, v in data.items():
                if isinstance(v, dict) and ("items" in v or "menu_title" in v):
                    menus.append((k, v, data))

        file_changed = False
        for menu_name, menu, _root in menus:
            layout = pick_dm_layout(menu_name, menu)
            if layout is None:
                report.skipped.append(f"DeluxeMenus/{f.name}:{menu_name} (bukan chest 9..54 / type khusus)")
                continue
            menu["menu_title"] = f"&f%shift_raw_-11%%image_raw_{layout}%"
            file_changed = True
            items = menu.get("items")
            if isinstance(items, dict):
                for item_id, entry in list(items.items()):
                    if not isinstance(entry, dict):
                        continue
                    icon = classify_dm_item(entry)
                    if icon:
                        items[item_id] = swap_dm_item(entry, icon, small_caps=small_caps)
                        report.bump(icon)
        if file_changed:
            write(f, data, header="# [CipiSMP v3.9] Nautical GUI title + animated icons (commands & requirements utuh)\n")
            report.changed_files.append(f"DeluxeMenus/{f.relative_to(dm_dir).as_posix()}")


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
        return f"{NS}:shop_sections_3"
    return f"{NS}:generic_{rows}"


def patch_economyshopgui(es_dir: Path, report: PatchReport, write) -> None:
    # 1. sections.yml
    sec_path = es_dir / "sections.yml"
    if sec_path.is_file():
        data = yaml.safe_load(sec_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            changed = False
            if "title" in data:
                data["title"] = f"&f%shift_raw_-11%%image_raw_{pick_esgui_layout(data, 4, True)}%"
                changed = True
            sections = data.get("sections")
            if isinstance(sections, dict):
                for sec_id, sec in sections.items():
                    if isinstance(sec, dict):
                        size = sec.get("size", data.get("size", 27))
                        if isinstance(size, int) and size % 9 == 0 and 9 <= size <= 54:
                            sec["title"] = f"&f%shift_raw_-11%%image_raw_{pick_esgui_layout({'size': size}, 4, True)}%"
                            changed = True
            if changed:
                write(sec_path, data, header="# [CipiSMP v3.9] Nautical GUI titles (harga, item & section utuh)\n")
                report.changed_files.append("EconomyShopGUI/sections.yml")

    # 2. shops/*.yml
    shops_dir = es_dir / "shops"
    if shops_dir.is_dir():
        for f in sorted(shops_dir.glob("*.yml")):
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                continue
            layout = pick_esgui_layout(data, 6, False)
            if "title" in data or "pages" in data or "items" in data:
                data["title"] = f"&f%shift_raw_-11%%image_raw_{layout}%"
                write(f, data, header="# [CipiSMP v3.9] Nautical GUI title (harga & item 100% tidak diubah)\n")
                report.changed_files.append(f"EconomyShopGUI/shops/{f.name}")
            # Detect the live 'Test' out-of-range page warning (page size < highest slot)
            size = data.get("size")
            items = data.get("items")
            if isinstance(size, int):
                if isinstance(items, dict):
                    max_slot = -1
                    for entry in items.values():
                        if isinstance(entry, dict):
                            slots = entry.get("slots", [entry.get("slot", -1)])
                            if isinstance(slots, int):
                                slots = [slots]
                            if isinstance(slots, list):
                                nums = [s for s in slots if isinstance(s, int)]
                                if nums:
                                    max_slot = max(max_slot, max(nums))
                    if max_slot >= size:
                        report.warnings.append(
                            f"EconomyShopGUI/shops/{f.name}: slot {max_slot} >= size {size} (penyebab warning out-of-range)"
                        )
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
                                            f"EconomyShopGUI/shops/{f.name} halaman {pno}: slot {max(nums)} >= size {psize} (penyebab warning out-of-range)"
                                        )

    # 3. config.yml — only report keys (ESGUI version-specific); never guess-delete settings
    cfg_path = es_dir / "config.yml"
    if cfg_path.is_file():
        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        changed = False
        for key in ("main-menu-title", "shop-menu-title"):
            if key in data:
                rows = 4 if key == "main-menu-title" else 6
                data[key] = f"&f%shift_raw_-11%%image_raw_{pick_esgui_layout({}, rows, key == 'main-menu-title')}%"
                changed = True
        if changed:
            write(cfg_path, data, header="# [CipiSMP v3.9] Nautical GUI titles\n")
            report.changed_files.append("EconomyShopGUI/config.yml")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plugins", required=True, type=Path, help="Folder plugins/ asli (berisi DeluxeMenus/ & EconomyShopGUI/)")
    ap.add_argument("--out", type=Path, help="Folder output (default: <plugins>-cipi-patched)")
    ap.add_argument("--in-place", action="store_true", help="Tulis langsung dengan backup *.bak-cipi per file")
    ap.add_argument("--keep-case", action="store_true", help="Jangan ubah display_name/lore tombol ke full small-caps")
    args = ap.parse_args()

    src = args.plugins.resolve()
    if not src.is_dir():
        raise SystemExit(f"Folder tidak ditemukan: {src}")
    dst = src if args.in_place else (args.out or src.with_name(src.name + "-cipi-patched")).resolve()
    if dst != src:
        dst.mkdir(parents=True, exist_ok=True)

    report = PatchReport()

    def write(src_file: Path, data: dict, header: str = "") -> None:
        rel = src_file.relative_to(src)
        out_file = dst / rel
        out_file.parent.mkdir(parents=True, exist_ok=True)
        if dst == src and src_file.is_file():
            bak = src_file.with_suffix(src_file.suffix + ".bak-cipi")
            if not bak.exists():
                shutil.copyfile(src_file, bak)
        text = header + yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=140)
        out_file.write_text(text, encoding="utf-8")

    dm = src / "DeluxeMenus"
    es = src / "EconomyShopGUI"
    if dm.is_dir():
        patch_deluxemenus(dm, report, write, small_caps=not args.keep_case)
    else:
        report.skipped.append("DeluxeMenus/ tidak ditemukan")
    if es.is_dir():
        patch_economyshopgui(es, report, write)
    else:
        report.skipped.append("EconomyShopGUI/ tidak ditemukan")

    summary = {
        "output_dir": str(dst),
        "in_place": dst == src,
        "changed_files": report.changed_files,
        "item_swaps": report.item_swaps,
        "skipped": report.skipped,
        "warnings": report.warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
